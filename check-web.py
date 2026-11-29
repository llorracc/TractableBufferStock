#!/usr/bin/env python3
"""Check the handout's web pages: that every link and image in docs/ resolves, and that Pages serves the
committed PDFs.

    ./check-web.py                 all three checks
    ./check-web.py --no-external   skip the links to other sites
    ./check-web.py --no-live       skip what Pages serves

- Local: every link and image on the pages in docs/ that names a file must name one that exists in docs/, and a
  #fragment must match an id on the page it points to.
- External: every link to another site must answer with a status below 400. A site that answers 401, 403 or 429
  is refusing scripts, so its links are listed as unchecked rather than broken.
- Live: each of the PDFs in docs/ must be served by Pages byte for byte as committed at HEAD.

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
DOCS = os.path.join(ROOT, 'docs')
SITE = 'https://llorracc.github.io/TractableBufferStock/'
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
        return e.code, b'', ''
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


def check_local(pages):
    """Every link and image that names a file in docs/: (how many, the broken ones, the links to other sites)."""
    count, broken, external = 0, [], {}
    for name, page in sorted(pages.items()):
        for ref in page.refs:
            u = urllib.parse.urlsplit(ref)
            if u.scheme in ('http', 'https'):
                external.setdefault(urllib.parse.urldefrag(ref)[0], set()).add(name)
                continue
            if u.scheme or u.netloc:  # mailto:, data:, javascript:, or a protocol-relative address
                continue
            count += 1
            target = os.path.normpath(os.path.join(DOCS, urllib.parse.unquote(u.path) or name))
            if not target.startswith(DOCS + os.sep):
                broken.append((name, ref, 'points outside docs/'))
                continue
            if os.path.isdir(target):
                target = os.path.join(target, 'index.html')
            if not os.path.isfile(target):
                broken.append((name, ref, 'no such file'))
                continue
            fragment = urllib.parse.unquote(u.fragment)
            if fragment and target.endswith('.html'):
                key = os.path.relpath(target, DOCS)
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
    """(the PDFs Pages serves as committed at HEAD, the ones it doesn't, with why)."""
    head = git('rev-parse', 'HEAD').decode().strip()
    try:
        pushed = git('rev-parse', '--verify', '--quiet', 'origin/main').decode().strip()
    except subprocess.CalledProcessError:
        pushed = ''
    same, differ = [], []
    for path in git('ls-files', ':(glob)docs/*.pdf').decode().split():
        committed = hashlib.sha256(git('show', 'HEAD:' + path)).hexdigest()
        url = SITE + urllib.parse.quote(path[len('docs/'):]) + '?commit=' + head[:12]
        status, body, error = fetch(url)
        name = os.path.basename(path)
        if status != 200:
            differ.append((name, 'Pages answered %s %s' % (status, error)))
        elif hashlib.sha256(body).hexdigest() == committed:
            same.append(name)
        elif pushed and pushed != head and \
                hashlib.sha256(git('show', pushed + ':' + path)).hexdigest() == hashlib.sha256(body).hexdigest():
            differ.append((name, 'Pages serves origin/main (%s); HEAD (%s) is not pushed' % (pushed[:7], head[:7])))
        else:
            differ.append((name, 'Pages serves something else; a Pages build may still be running'))
    return head, same, differ


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--no-external', action='store_true', help='skip the links to other sites')
    ap.add_argument('--no-live', action='store_true', help='skip what Pages serves')
    opts = ap.parse_args()
    failed = False

    pages = {f: parse(os.path.join(DOCS, f)) for f in os.listdir(DOCS) if f.endswith('.html')}
    count, broken, external = check_local(pages)
    print('Local: %d pages, %d links and images to files in docs/, %s.'
          % (len([p for p in pages if '/' not in p]), count, '%d broken' % len(broken) if broken else 'none broken'))
    for name, ref, why in broken:
        print('  BROKEN %s -> %s: %s' % (name, ref, why))
    failed |= bool(broken)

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
        head, same, differ = check_live()
        if same:
            print('Live: Pages serves %s as committed at HEAD (%s).' % (', '.join(same), head[:7]))
        for name, why in differ:
            print('  DIFFERS %s: %s' % (name, why))
        failed |= bool(differ)

    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
