#!/usr/bin/env python3
"""Check the handout's web site: that every link and image on it resolves, and that Pages serves what was published.

    ./check-web.py                 all three checks
    ./check-web.py --no-external   skip the links to other sites
    ./check-web.py --no-live       skip what Pages serves

- Local: the site as ./publish-pages.py stages it in _build/pages (run that first; with --no-commit it only builds).
  Every link and image on its pages that names a file must name one there, and a #fragment must match an id on the
  page it points to; an address under /TractableBufferStock/, or under https://llorracc.github.io/TractableBufferStock/,
  names a file of the site. Each of the old site's
  addresses (the pages in docs/) must have a page there, which forwards it.
- External: every link to another site must answer with a status below 400. A site that answers 401, 403 or 429
  is refusing scripts, so its links are listed as unchecked rather than broken.
- Live: Pages must serve the three PDFs byte for byte as committed at HEAD, and the site's pages (the three
  documents', the forwarding pages and the 404 page) byte for byte as origin/gh-pages holds them.

Exits 0 when nothing it checked is broken. Needs only Python 3.
"""
import argparse
import concurrent.futures
import hashlib
import html.parser
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(ROOT, '_build', 'pages')
DOCS = os.path.join(ROOT, 'docs')
BASE = '/TractableBufferStock'
SITE = 'https://llorracc.github.io' + BASE + '/'
PDFS = ('TractableBufferStock.pdf', 'TractableBufferStock-Appendix.pdf', 'TractableBufferStock-Macro.pdf')
AGENT = 'Mozilla/5.0 (compatible; link-check)'
REFUSES = {401, 403, 429}
LINKS = {'a': 'href', 'area': 'href', 'link': 'href', 'img': 'src', 'script': 'src', 'iframe': 'src',
         'embed': 'src', 'source': 'src', 'object': 'data'}


class Page(html.parser.HTMLParser):
    """A page's links and images, and the ids (and anchor names) its fragments can point to."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'a' and a.get('name'):
            self.ids.add(a['name'])
        attr = LINKS.get(tag)
        if attr and a.get(attr):
            self.refs.append(a[attr].strip())

    handle_startendtag = handle_starttag


def parse(path):
    page = Page()
    with open(path, encoding='utf-8', errors='replace') as f:
        page.feed(f.read())
    return page


def fetch_once(url, size):
    request = urllib.request.Request(url, headers={'User-Agent': AGENT})
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            return r.status, r.read() if size is None else r.read(size), ''
    except urllib.error.HTTPError as e:
        return e.code, e.read() if size is None else e.read(size), ''
    except Exception as e:  # noqa: BLE001 -- any failure to answer is reported, not raised
        return None, b'', '%s: %s' % (type(e).__name__, str(e)[:100])


def fetch(url, size=None, tries=3):
    """(status, body or its first `size` bytes, error): status None when the site didn't answer. A server error or
    no answer is often momentary (GitHub's notebook pages answer 503 now and then), so ask again after a pause."""
    for attempt in range(tries):
        status, body, error = fetch_once(url, size)
        if status is not None and status < 500:
            break
        if attempt < tries - 1:
            time.sleep(5)
    return status, body, error


def git(*args):
    return subprocess.run(('git',) + args, cwd=ROOT, capture_output=True, check=True).stdout


def target_of(name, path):
    """The file in the stage that a link's path names on page `name`, or None when it is outside the site."""
    if path.startswith('/'):
        if path != BASE and not path.startswith(BASE + '/'):
            return None
        target = os.path.join(STAGE, path[len(BASE):].lstrip('/'))
    else:
        target = os.path.join(os.path.dirname(os.path.join(STAGE, name)), path or os.path.basename(name))
    target = os.path.normpath(target)
    if target != STAGE and not target.startswith(STAGE + os.sep):
        return None
    if os.path.isdir(target):
        return os.path.join(target, 'index.html')
    if not os.path.exists(target) and os.path.isfile(target + '.html'):
        return target + '.html'
    return target


def check_local(pages):
    """Every link and image that names a file of the site: (how many, the broken ones, the links to other sites)."""
    count, broken, external = 0, [], {}
    for name, page in sorted(pages.items()):
        for ref in page.refs:
            u = urllib.parse.urlsplit(ref)
            if (ref + '/').startswith(SITE):  # an address of this site, such as a forwarding page's canonical link
                u = u._replace(scheme='', netloc='')
            if u.scheme in ('http', 'https'):
                external.setdefault(urllib.parse.urldefrag(ref)[0], set()).add(name)
                continue
            if u.scheme or u.netloc:  # mailto:, data:, javascript:, or a protocol-relative address
                continue
            count += 1
            target = target_of(name, urllib.parse.unquote(u.path))
            if target is None:
                broken.append((name, ref, 'points outside the site'))
                continue
            if not os.path.isfile(target):
                broken.append((name, ref, 'no such file'))
                continue
            fragment = urllib.parse.unquote(u.fragment)
            if fragment and target.endswith('.html'):
                key = os.path.relpath(target, STAGE)
                if key not in pages:
                    pages[key] = parse(target)
                if fragment not in pages[key].ids:
                    broken.append((name, ref, 'no such id on that page'))
    return count, broken, external


def check_external(external):
    """(the broken links, the unchecked ones): each a list of (url, why, the pages that link it)."""
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        answers = dict(zip(external, pool.map(lambda url: fetch(url, 1), external)))
    broken, unchecked = [], []
    for url, (status, _, error) in sorted(answers.items()):
        where = ', '.join(sorted(external[url]))
        if status is None:
            broken.append((url, 'no answer (%s)' % error, where))
        elif status in REFUSES:
            unchecked.append((url, 'answered %d' % status, where))
        elif status >= 400:
            broken.append((url, 'answered %d' % status, where))
    return broken, unchecked


def check_live():
    """(HEAD, gh-pages, what Pages serves as published, what it doesn't, with why). The PDFs are compared with HEAD's,
    the pages with origin/gh-pages's, after fetching it."""
    head = git('rev-parse', 'HEAD').decode().strip()
    git('fetch', '-q', 'origin', 'gh-pages')
    published = git('rev-parse', 'origin/gh-pages').decode().strip()
    files = git('ls-tree', '-r', '--name-only', published).decode().split('\n')
    pages = [f for f in files if f.endswith('.html') and f != '404.html'
             and ('/' not in f or f.count('/') == 1 and f.endswith('/index.html'))]
    wanted = [(pdf, head, pdf) for pdf in PDFS] + [(p, published, p) for p in pages]
    wanted.append(('check-web-finds-no-page-here.html', published, '404.html'))

    def one(item):
        address, commit, path = item
        status, body, error = fetch(SITE + urllib.parse.quote(address) + '?commit=' + commit[:12])
        expected = 404 if path == '404.html' else 200
        if status != expected:
            return address, 'Pages answered %s %s' % (status, error)
        if hashlib.sha256(body).hexdigest() != hashlib.sha256(git('show', commit + ':' + path)).hexdigest():
            return address, 'Pages serves something else than %s; a Pages build may still be running' % commit[:7]
        return address, ''
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        results = list(pool.map(one, wanted))
    same = [a for a, why in results if not why]
    differ = [(a, why) for a, why in results if why]
    return head, published, same, differ


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--no-external', action='store_true', help='skip the links to other sites')
    ap.add_argument('--no-live', action='store_true', help='skip what Pages serves')
    opts = ap.parse_args()
    failed = False

    if not os.path.isfile(os.path.join(STAGE, 'index.html')):
        print('Local: no site in _build/pages; run ./publish-pages.py --no-commit first.')
        return 1
    pages = {}
    for d, _, files in os.walk(STAGE):
        for f in files:
            if f.endswith('.html'):
                path = os.path.join(d, f)
                pages[os.path.relpath(path, STAGE)] = parse(path)
    count, broken, external = check_local(pages)
    print('Local: %d pages, %d links and images to files of the site, %s.'
          % (len(pages), count, '%d broken' % len(broken) if broken else 'none broken'))
    for name, ref, why in broken:
        print('  BROKEN %s -> %s: %s' % (name, ref, why))
    failed |= bool(broken)
    old = sorted(f for f in os.listdir(DOCS) if f.endswith('.html'))
    unforwarded = [f for f in old if not os.path.isfile(os.path.join(STAGE, f))]
    print('Old addresses: %d of the old site\'s %d pages have a page at their address%s.'
          % (len(old) - len(unforwarded), len(old), '' if not unforwarded else '; NOT ' + ', '.join(unforwarded)))
    failed |= bool(unforwarded)

    if not opts.no_external:
        bad, unchecked = check_external(external)
        print('External: %d links to other sites, %s.'
              % (len(external), '%d broken' % len(bad) if bad else 'none broken'))
        for url, why, where in bad:
            print('  BROKEN %s: %s (on %s)' % (url, why, where))
        for url, why, where in unchecked:
            print('  unchecked, the site refuses scripts: %s, %s (on %s)' % (url, why, where))
        failed |= bool(bad)

    if not opts.no_live:
        head, published, same, differ = check_live()
        print('Live: Pages serves %d of %d files as published: the PDFs as committed at HEAD (%s), the pages as '
              'gh-pages holds them (%s).' % (len(same), len(same) + len(differ), head[:7], published[:7]))
        for name, why in differ:
            print('  DIFFERS %s: %s' % (name, why))
        failed |= bool(differ)

    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
