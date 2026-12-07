#!/usr/bin/env python3
"""Publish the handout at https://llorracc.github.io/TractableBufferStock/: its MyST pages and the three PDFs.

Ported from llorracc/PerfForesightCRRA's publish-pages.py (2026-11-25). NOT YET IN USE: as of 2026-12-06 Pages
serves this repo's main branch, folder /docs (the make4ht pages). Publishing from the branch gh-pages needs the
repository's Pages source switched to gh-pages, which is Chris's to decide, as is what becomes of docs/ and the old
page addresses.

This script builds the MyST site for that address (BASE_URL=/TractableBufferStock): the pages of the handout, its
appendix and its macroeconomic note. It adds the three PDFs at the top (TractableBufferStock.pdf, -Appendix.pdf and
-Macro.pdf, the addresses they have on Pages now), and makes one ordinary commit on top of origin/gh-pages, never a
force-push; with no gh-pages yet, the first commit has no parent.

Before it builds, it checks that the three pages' .md are current with their .tex (./tex2myst.py --check). Any MyST
warning or error stops it (build_site), a math error among them; a math error recorded in a page's JSON stops it
too (math_errors). MyST may write this machine's absolute path to the bibliography into the site's config; that path
is removed. A .nojekyll file keeps Pages from hiding the theme's _assets folder.

Usage: ./publish-pages.py [--push] [--trailer LINE]
  Without --push it makes the commit and prints it; with --push it also pushes it to gh-pages.
  --trailer adds a last line to the commit message, such as a Claude-Session link.
  The repo is public: pushing needs Chris's word, typed in this repo's session.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE_URL = "/TractableBufferStock"
DOCUMENTS = ("TractableBufferStock", "TractableBufferStock-Appendix", "TractableBufferStock-Macro")
PDFS = tuple(f"{d}.pdf" for d in DOCUMENTS)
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--push", action="store_true", help="push the commit to gh-pages")
    ap.add_argument("--trailer", default="", help="a last line for the commit message")
    args = ap.parse_args()

    run(sys.executable, "tex2myst.py", "--check")
    for pdf in PDFS:
        if not (ROOT / pdf).exists():
            sys.exit(f"publish-pages: {pdf} is missing; run ./reproduce.sh")

    build_site()
    errors = math_errors()
    if errors:
        sys.exit("publish-pages: math errors:\n" + "\n".join(errors))

    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "site"
        shutil.copytree(ROOT / "_build" / "html", stage)
        local = str(ROOT) + "/"
        for f in stage.rglob("*"):
            if f.is_file() and f.suffix in TEXT_SUFFIXES:
                text = f.read_text(errors="surrogateescape")
                if local in text:
                    f.write_text(text.replace(local, ""), errors="surrogateescape")
        leftover = [str(f.relative_to(stage)) for f in stage.rglob("*")
                    if f.is_file() and f.suffix in TEXT_SUFFIXES and str(ROOT) in f.read_text(errors="ignore")]
        if leftover:
            sys.exit(f"publish-pages: a local path is still in {leftover}")
        for pdf in PDFS:
            shutil.copy2(ROOT / pdf, stage / pdf)
        (stage / ".nojekyll").write_text("")

        has_branch = bool(run("git", "ls-remote", "--heads", "origin", "gh-pages"))
        parent = None
        if has_branch:
            run("git", "fetch", "-q", "origin", "gh-pages")
            parent = run("git", "rev-parse", "origin/gh-pages")
        index = Path(tmp) / "index"
        env = {**os.environ, "GIT_INDEX_FILE": str(index)}
        run("git", "-C", str(stage), f"--git-dir={ROOT / '.git'}", f"--work-tree={stage}", "add", "-A", "-f", ".",
            env=env)
        tree = run("git", "write-tree", env=env)
        if parent and tree == run("git", "rev-parse", "origin/gh-pages^{tree}"):
            print("publish-pages: gh-pages already holds this site; nothing to publish")
            return 0
        head = run("git", "rev-parse", "--short", "HEAD")
        dirty = run("git", "status", "--porcelain", "--", *(f"{d}.{x}" for d in DOCUMENTS for x in ("tex", "md")),
                    "myst.yml", "myst-page-style.css", "Figures", *PDFS)
        source = f"main at {head}" + (", with uncommitted changes to its sources" if dirty else "")
        message = (f"Pages: the MyST pages and the three PDFs, built from {source}\n\n"
                   f"Built by ./publish-pages.py with BASE_URL={BASE_URL}.\n"
                   + (f"\n{args.trailer}\n" if args.trailer else ""))
        commit = run("git", "commit-tree", tree, *(["-p", parent] if parent else []), "-m", message)
    print(f"publish-pages: commit {commit[:7]}" + (f" on top of gh-pages {parent[:7]}" if parent else ", the first on gh-pages"))
    if args.push:
        run("git", "push", "origin", f"{commit}:refs/heads/gh-pages", capture=False)
        print("publish-pages: pushed; Pages updates in a minute or so, if it serves gh-pages")
    else:
        print(f"publish-pages: not pushed; to push: git push origin {commit[:7]}:refs/heads/gh-pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
