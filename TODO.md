# To do when this handout is next taken up

Written 2026-12-10, when the Choice course (JHU 180.603) wound down for the year. This repository is
public for now. It is to become a private repository whose web version is public, in this order:

1. **The MyST web version is done:** <https://llorracc.github.io/TractableBufferStock/>, from the `gh-pages` branch
   (2026-12-10). Check that it still builds and serves before step 2.

2. **Only then, make this repository private.** Check first that the site serves. On this account's plan the
   site stays public after the repository goes private. Never privatize before the site is up.
   Its two public forks stay public, as copies of the history up to when they were made.

3. **At the next compile, update `@resources` first,** to econ-ark-tools master 5c9a6b67 or later: turn on
   `\usepackage[handoutheadings]{llorracc-handouts}`, rebuild, run every check, and see that every heading
   fits on one line (myst-kit's `check-heading-lines.py`); and title the appendix "Appendix: Tractable Buffer Stock Saving", as the book does. The steps and cautions are in the course
   workspace's memory `handouts-update-resources-at-next-compile`.
