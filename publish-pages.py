#!/usr/bin/env python3
"""Publish the handout at https://llorracc.github.io/TractableBufferStock/: its MyST pages, the three PDFs, and pages
that forward the old site's addresses to the new pages.

Ported from llorracc/PerfForesightCRRA's publish-pages.py (2026-11-25). Pages serves the branch gh-pages, folder /,
since 2026-12-10, when Chris had the site made MyST's. Until then it served main's docs/, the make4ht pages, which
stay in docs/ as they were served, for the forwarding pages (below).

This script builds the MyST site for that address (BASE_URL=/TractableBufferStock): the pages of the handout, its
appendix and its macroeconomic note. It adds the three PDFs at the top (TractableBufferStock.pdf, -Appendix.pdf and
-Macro.pdf, the addresses they have always had), the forwarding pages and a 404 page, stages the whole site in
_build/pages, where ./check-web.py checks it, and makes one ordinary commit of it on top of origin/gh-pages, never a
force-push; with no gh-pages yet, the first commit has no parent.

The forwarding pages: each page of the old site in docs/, but index.html, whose address is the new front page, gets
a page at its address that sends the reader on to the same place in the MyST site. The handout's, the appendix's and
the note's pages go to their new pages, and each footnote's page to the section where its note is. A #fragment in
the old address is carried over: a heading's anchor goes to the same heading, the anchor of a labeled equation,
figure or section to the object with that label, and any other anchor to the section it was in (forwarding_pages).
They are read from docs/, so leave docs/ as it was served. The 404 page sends any other address of the old site's
kind (a page of an older make4ht build, say) to the top of its document's page.

Before it builds, it checks that the three pages' .md are current with their .tex (./tex2myst.py --check). Any MyST
warning or error stops it (build_site), a math error among them; a math error recorded in a page's JSON stops it
too (math_errors). MyST may write this machine's absolute path to the bibliography into the site's config; that path
is removed. A .nojekyll file keeps Pages from hiding the theme's _assets folder.

Usage: ./publish-pages.py [--push] [--trailer LINE] [--no-commit]
  Without --push it makes the commit and prints it; with --push it also pushes it to gh-pages.
  --no-commit stops once the site is staged in _build/pages, to look at it or check it first.
  --trailer adds a last line to the commit message, such as a Claude-Session link.
  The repo is public: pushing needs Chris's word, typed in this repo's session.
"""

import argparse
import html
import html.parser
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE_URL = "/TractableBufferStock"
SITE_URL = "https://llorracc.github.io" + BASE_URL + "/"
DOCUMENTS = ("TractableBufferStock", "TractableBufferStock-Appendix", "TractableBufferStock-Macro")
PDFS = tuple(f"{d}.pdf" for d in DOCUMENTS)
STAGE = ROOT / "_build" / "pages"
OLD_SITE = ROOT / "docs"  # the make4ht pages, which Pages served until 2026-12-10
OLD_PAGE = re.compile(r"(TractableBufferStock(?:-Appendix|-Macro)?)(\d*)\.html")  # a document's page, or a note's
TEX4HT_ID = re.compile(r"x\d+-\w+|fn\d+x\d+(?:-bk)?")  # an anchor tex4ht numbered itself, not a label
HEADING = re.compile(r"h[2-6]")
TEXT_SUFFIXES = {".html", ".json", ".xml", ".txt", ".js", ".css"}


def run(*cmd, env=None, capture=True, check=True):
    r = subprocess.run(cmd, cwd=ROOT, env=env, text=True, capture_output=capture)
    if check and r.returncode != 0:
        sys.exit(f"publish-pages: {' '.join(cmd)} failed:\n{(r.stdout or '')[-2000:]}{(r.stderr or '')[-2000:]}")
    return (r.stdout or "").strip()


def build_site(root=ROOT):
    """Build the site for Pages, stopping on any MyST warning or error.

    mystmd 1.10.1 prints both on stderr, not stdout: a warning marked ⚠️, an error ⛔️ (a math error, such as an
    undefined macro, is one). It exits 0 either way; with --strict it exits 1 on an error, but still 0 on a warning
    alone, so both streams are read as well. Tested 2026-12-06 on a copy of the site with an undefined macro and a
    link to a missing label; cc_course-choice pointed out the ⛔️ lines."""
    shutil.rmtree(root / "_build" / "html", ignore_errors=True)
    shutil.rmtree(root / "_build" / "site", ignore_errors=True)
    r = subprocess.run(["myst", "build", "--html", "--strict"], cwd=root, text=True, capture_output=True,
                       env={**os.environ, "BASE_URL": BASE_URL})
    log = (r.stdout or "") + (r.stderr or "")
    flagged = [ln.strip() for ln in log.splitlines() if any(mark in ln for mark in ("⚠", "⛔", "❌"))]
    if r.returncode != 0 or flagged:
        sys.exit(f"publish-pages: the MyST build {'failed' if r.returncode else 'warned'}:\n"
                 + "\n".join(flagged or log.strip().splitlines()[-20:]))


def math_errors(root=ROOT):
    """KaTeX's errors, which mystmd also records in each page's JSON: a second check, after build_site's."""
    bad = []

    def walk(n):
        if isinstance(n, dict):
            if n.get("type") in ("math", "inlineMath") and (n.get("error") or n.get("message")):
                bad.append(f"{n.get('type')} {n.get('enumerator') or ''}: {str(n.get('message'))[:120]}")
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    pages = sorted((root / "_build" / "site" / "content").glob("*.json"))
    if len(pages) != len(DOCUMENTS):  # else a change in where mystmd writes them would pass by reading nothing
        bad.append(f"_build/site/content has {len(pages)} pages' JSON, not {len(DOCUMENTS)}")
    for f in pages:
        walk(json.loads(f.read_text()))
    return bad


def new_page(document):
    """The folder of a document's MyST page in the site: the first document's is the front page."""
    return "" if document == DOCUMENTS[0] else document.lower() + "/"


def words(text):
    return set(re.findall(r"[a-z]{2,}", text.lower()))


def slug(label):
    """The id MyST gives the object with this label: eq:TBS-RIC is eq-tbs-ric."""
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


class OldPage(html.parser.HTMLParser):
    """A make4ht page: its anchors in order, each with the heading it is in or under (an index into headings, -1
    before the first) and whether it is in it; each heading's words, without the number make4ht puts before them;
    its links, each with the heading it is under; and the labels its references name, from the comment tex4ht writes
    inside a reference's link (<!-- tex4ht:ref: eq:TBS-RIC -->)."""

    def __init__(self, name):
        super().__init__(convert_charrefs=True)
        self.name = name
        self.anchors, self.headings, self.links, self.labels = [], [], [], {}
        self._heading, self._number, self._href = None, 0, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if HEADING.fullmatch(tag):
            self._heading = tag
            self.headings.append("")
        elif self._number or (self._heading and tag == "span" and a.get("class") == "titlemark"):
            self._number += 1
        if a.get("id"):
            self.anchors.append((a["id"], len(self.headings) - 1, self._heading is not None))
        if tag == "a" and a.get("href"):
            self._href = a["href"]
            self.links.append((a["href"], len(self.headings) - 1))

    def handle_endtag(self, tag):
        if tag == self._heading:
            self._heading = None
        elif self._number:
            self._number -= 1
        if tag == "a":
            self._href = None

    def handle_data(self, data):
        if self._heading and not self._number:
            self.headings[-1] += data

    def handle_comment(self, data):
        m = re.match(r"\s*tex4ht:ref:\s*(\S+)", data)
        if m and self._href:
            page, _, anchor = self._href.partition("#")
            self.labels[(page or self.name, anchor)] = m.group(1)


class NewPage(html.parser.HTMLParser):
    """A MyST page: its title, its ids, and its headings' ids and words, in order."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.ids, self.headings = "", set(), []
        self._heading, self._title = None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
            if HEADING.fullmatch(tag):
                self._heading = tag
                self.headings.append((a["id"], []))
        if tag == "title" and not self.title:
            self._title = True

    def handle_endtag(self, tag):
        if tag == self._heading:
            self._heading = None
        if tag == "title":
            self._title = False

    def handle_data(self, data):
        if self._heading:
            self.headings[-1][1].append(data)
        if self._title:
            self.title += data


def parse(parser, path):
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    return parser


# Headings renamed since the old site was frozen in docs/: the old page's words (make4ht leaves out a heading's math),
# then the words the new heading has instead. Each is the same heading in the same place, so its anchors go to it.
RENAMED_HEADINGS = {
    # Chris, 2026-12-17 19:21:19 EST: "use the shorter cut: Consumption Growth Is Downward Sloping" (one line)
    "Consumption Growth for a Consumer Who Stays Employed Is Downward Sloping in": "Consumption Growth Is Downward Sloping in",
}


def pair_headings(old, new):
    """The new page's id for each of the old page's headings: the two pages have the same headings in the same order,
    but for the old page's last, "References", which goes to MyST's bibliography. Stops if they don't pair up. A
    heading renamed since (RENAMED_HEADINGS) is compared by its new words."""
    olds = list(old.headings)
    tail = []
    if len(olds) == len(new.headings) + 1 and olds[-1].strip() == "References" and "references" in new.ids:
        olds, tail = olds[:-1], ["references"]
    if len(olds) != len(new.headings):
        sys.exit(f"publish-pages: docs/{old.name} has {len(old.headings)} headings, its MyST page "
                 f"{len(new.headings)}, so its anchors can't be forwarded")
    for o, (nid, ntext) in zip(olds, new.headings):
        if not words(RENAMED_HEADINGS.get(" ".join(o.split()), o)) <= words(" ".join(ntext)):
            sys.exit(f"publish-pages: docs/{old.name}'s heading {o.strip()!r} doesn't match its MyST page's "
                     f"{' '.join(' '.join(ntext).split())!r}, so its anchors can't be forwarded")
    return [nid for nid, _ in new.headings] + tail


def forwarding_page(to, at, ids, title):
    """The page at an old address. Its script goes to the new page `to`: to the new id of a known #fragment, to `at`
    when there is none, and to the top for any other; without scripts, the refresh goes to `at`."""
    href = to or "./"
    target = html.escape(href + (f"#{at}" if at else ""), quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<link rel="canonical" href="{html.escape(SITE_URL + to, quote=True)}">
<script>
(function () {{
  var ids = {json.dumps(ids, sort_keys=True, separators=(",", ":"))};
  var h = location.hash.slice(1);
  try {{ h = decodeURIComponent(h); }} catch (e) {{}}
  var f = h ? (Object.prototype.hasOwnProperty.call(ids, h) ? ids[h] : "") : {json.dumps(at)};
  location.replace({json.dumps(href)} + (f ? "#" + f : ""));
}})();
</script>
<meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
<p>This page has moved to <a href="{target}">{html.escape(title)}</a>.</p>
</body>
</html>
"""


def not_found_page(titles):
    """Pages' 404 page. Its script sends an address of the old site's kind to the top of its document's page."""
    to = {d: f"{BASE_URL}/{new_page(d)}" for d in DOCUMENTS}
    items = "\n".join(f'<li><a href="{html.escape(to[d], quote=True)}">{html.escape(titles[d])}</a></li>'
                      for d in DOCUMENTS)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Page not found - TractableBufferStock</title>
<script>
(function () {{
  var to = {json.dumps(to, separators=(",", ":"))};
  var m = location.pathname.match(/\\/(TractableBufferStock(?:-Appendix|-Macro)?)\\d*\\.html$/);
  if (m && to[m[1]]) location.replace(to[m[1]]);
}})();
</script>
<style>
:root {{ color-scheme: light dark; }}
body {{ font-family: system-ui, sans-serif; line-height: 1.5; max-width: 40rem; margin: 3rem auto; padding: 0 16px; }}
</style>
</head>
<body>
<h1>Page not found</h1>
<p>There is no page at this address. The handout and its companions are here:</p>
<ul>
{items}
</ul>
</body>
</html>
"""


def forwarding_pages(stage):
    """({each old address in docs/ but index.html: its forwarding page}, {each document: its title}).
    Stops if any old page can't be forwarded."""
    names = sorted(p.name for p in OLD_SITE.glob("*.html") if p.name != "index.html")
    olds = {n: parse(OldPage(n), OLD_SITE / n) for n in names}
    labels = {}
    for page in olds.values():
        labels.update(page.labels)
    news = {d: parse(NewPage(), stage / new_page(d) / "index.html") for d in DOCUMENTS}
    titles = {d: re.sub(r"\s+-\s+TractableBufferStock$", "", " ".join(p.title.split())) for d, p in news.items()}
    missing = [f"{d}.html" for d in DOCUMENTS if f"{d}.html" not in olds]
    if missing:
        sys.exit(f"publish-pages: docs/ has no {', '.join(missing)}, so the old site's anchors can't be forwarded")
    sections = {d: pair_headings(olds[f"{d}.html"], news[d]) for d in DOCUMENTS}
    pages = {}
    for name in names:
        m = OLD_PAGE.fullmatch(name)
        if not m:
            sys.exit(f"publish-pages: docs/{name} is no document's page or note's, so it can't be forwarded")
        document, note = m.groups()
        new = news[document]

        def section(k):  # the new id of the section under the old page's heading k; the top, before the first
            return sections[document][k] if k >= 0 else ""
        if note:  # a footnote's page: it goes where the note's mark is, on its document's page
            marks = [k for href, k in olds[f"{document}.html"].links if href.partition("#")[0] == name]
            if not marks:
                sys.exit(f"publish-pages: no link on docs/{document}.html to docs/{name}, so it can't be forwarded")
            at = section(marks[0])
        else:
            at = ""
        ids = {}
        for anchor, k, in_heading in olds[name].anchors:
            label = labels.get((name, anchor)) or (None if TEX4HT_ID.fullmatch(anchor) else anchor)
            if in_heading and not note:
                ids[anchor] = section(k)
            elif label and slug(label) in new.ids:
                ids[anchor] = slug(label)
            else:
                ids[anchor] = at if note else section(k)
        pages[name] = forwarding_page(new_page(document), at, ids, titles[document])
    return pages, titles


def stage_site():
    """Stage the site as it will be published, in STAGE: MyST's pages without this machine's path, the PDFs,
    .nojekyll, the forwarding pages and the 404 page. Returns how many forwarding pages there are."""
    shutil.rmtree(STAGE, ignore_errors=True)
    shutil.copytree(ROOT / "_build" / "html", STAGE)
    local = str(ROOT) + "/"
    for f in STAGE.rglob("*"):
        if f.is_file() and f.suffix in TEXT_SUFFIXES:
            text = f.read_text(errors="surrogateescape")
            if local in text:
                f.write_text(text.replace(local, ""), errors="surrogateescape")
    leftover = [str(f.relative_to(STAGE)) for f in STAGE.rglob("*")
                if f.is_file() and f.suffix in TEXT_SUFFIXES and str(ROOT) in f.read_text(errors="ignore")]
    if leftover:
        sys.exit(f"publish-pages: a local path is still in {leftover}")
    for pdf in PDFS:
        shutil.copy2(ROOT / pdf, STAGE / pdf)
    (STAGE / ".nojekyll").write_text("")
    pages, titles = forwarding_pages(STAGE)
    clash = sorted(n for n in [*pages, "404.html"] if (STAGE / n).exists())
    if clash:
        sys.exit(f"publish-pages: the MyST site already has {clash}, the old site's addresses")
    for name, text in pages.items():
        (STAGE / name).write_text(text, encoding="utf-8")
    (STAGE / "404.html").write_text(not_found_page(titles), encoding="utf-8")
    return len(pages)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--push", action="store_true", help="push the commit to gh-pages")
    ap.add_argument("--trailer", default="", help="a last line for the commit message")
    ap.add_argument("--no-commit", action="store_true", help="stop once the site is staged in _build/pages")
    args = ap.parse_args()

    run(sys.executable, "tex2myst.py", "--check")
    for pdf in PDFS:
        if not (ROOT / pdf).exists():
            sys.exit(f"publish-pages: {pdf} is missing; run ./reproduce.sh")

    build_site()
    errors = math_errors()
    if errors:
        sys.exit("publish-pages: math errors:\n" + "\n".join(errors))
    forwarded = stage_site()
    print(f"publish-pages: the site is staged in {STAGE.relative_to(ROOT)}, with forwarding pages at the old site's "
          f"{forwarded} addresses")
    if args.no_commit:
        return 0

    has_branch = bool(run("git", "ls-remote", "--heads", "origin", "gh-pages"))
    parent = None
    if has_branch:
        run("git", "fetch", "-q", "origin", "gh-pages")
        parent = run("git", "rev-parse", "origin/gh-pages")
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        run("git", "-C", str(STAGE), f"--git-dir={ROOT / '.git'}", f"--work-tree={STAGE}", "add", "-A", "-f", ".",
            env=env)
        tree = run("git", "write-tree", env=env)
    if parent and tree == run("git", "rev-parse", "origin/gh-pages^{tree}"):
        print("publish-pages: gh-pages already holds this site; nothing to publish")
        return 0
    head = run("git", "rev-parse", "--short", "HEAD")
    dirty = run("git", "status", "--porcelain", "--", *(f"{d}.{x}" for d in DOCUMENTS for x in ("tex", "md")),
                "myst.yml", "myst-page-style.css", "Figures", "docs", *PDFS)
    source = f"main at {head}" + (", with uncommitted changes to its sources" if dirty else "")
    message = (f"Pages: the MyST pages, the three PDFs and the old addresses' forwarding pages, built from {source}\n\n"
               f"Built by ./publish-pages.py with BASE_URL={BASE_URL}.\n"
               + (f"\n{args.trailer}\n" if args.trailer else ""))
    commit = run("git", "commit-tree", tree, *(["-p", parent] if parent else []), "-m", message)
    print(f"publish-pages: commit {commit[:7]}" + (f" on top of gh-pages {parent[:7]}" if parent else ", the first on gh-pages"))
    if args.push:
        run("git", "push", "origin", f"{commit}:refs/heads/gh-pages", capture=False)
        print("publish-pages: pushed; Pages updates in a minute or so")
    else:
        print(f"publish-pages: not pushed; to push: git push origin {commit[:7]}:refs/heads/gh-pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
