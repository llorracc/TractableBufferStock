# TractableBufferStock

The source of *A Tractable Model of Buffer Stock Saving*, lecture notes by Christopher D. Carroll, kept in step
with the [chapter of the same name](https://intertemporal-choice.github.io/content/consumption/tractablebufferstock)
in the book *Intertemporal Choice*. The chapter is the source: changes are made there first.

The handout's appendix is a document of its own, `TractableBufferStock-Appendix.tex`, beside the handout, which states its
results without proof in its section "Results in the Appendix"; the two link to each other. In the book, the appendix
is a page in the part "Chapter Appendices".

The macroeconomic interpretation of the model is a note of its own too, `TractableBufferStock-Macro.tex`, *A
Macroeconomic Interpretation of the Tractable Buffer Stock Model*, which the handout's section "A Macroeconomic
Interpretation" summarizes. In the book, it is a Supplemental Note, on the site only.

- **Read it** as a [web page](https://llorracc.github.io/TractableBufferStock/) or a [PDF](TractableBufferStock.pdf), and its
  appendix as a [web page](https://llorracc.github.io/TractableBufferStock/tractablebufferstock-appendix/) or a
  [PDF](TractableBufferStock-Appendix.pdf), and its note as a
  [web page](https://llorracc.github.io/TractableBufferStock/tractablebufferstock-macro/) or a
  [PDF](TractableBufferStock-Macro.pdf).
- **The figures** are drawn by [`TractableBufferStock.ipynb`](TractableBufferStock.ipynb), a copy of the chapter's
  notebook, which solves the model itself; its results have been checked against those of HARK's
  [`TractableConsumerType`](https://github.com/econ-ark/HARK/blob/main/examples/TractableBufferStockModel/TractableConsumerType.ipynb).
  Run it in your browser, with nothing to install, in
  [JupyterLite](https://intertemporal-choice.github.io/lite/notebooks/index.html?path=TractableBufferStock.ipynb),
  or open it in [Colab](https://colab.research.google.com/github/llorracc/TractableBufferStock/blob/main/TractableBufferStock.ipynb)
  or [Binder](https://mybinder.org/v2/gh/llorracc/TractableBufferStock/main?labpath=TractableBufferStock.ipynb).
- **The default, reference version of the model's code** is that notebook, in this repository's copy. It solves the
  model itself, draws all eleven figures, and computes the targets that the handout quotes. To cite it, name this
  repository and the commit you used: for example, `llorracc/TractableBufferStock` at `c0f541f`.

## Building and checking

| What | How | Needs |
|---|---|---|
| The three PDFs: the handout's, its appendix's and its note's | `./reproduce.sh`, which runs `latexmk` until a pass rebuilds nothing, since the documents link to each other | TeX Live, with `latexmk` |
| The web site: a MyST page for each of the three, with the PDFs, on the branch `gh-pages`, which Pages serves | `./tex2myst.py`, which writes each page's `.md` from its `.tex`; then `./publish-pages.py`, which builds the site into `_build/pages` and commits it to `gh-pages`, or with `--push` also pushes it, or with `--no-commit` only builds it | Python 3, and `mystmd` 1.10.1 |
| The computed results: the notebook's checks and figures | `reproduce/computed.sh`, or in a container, `docker build --load -f reproduce/Dockerfile -t tractable-buffer-stock . && docker run --rm tractable-buffer-stock` | Python 3.12, `uv` or Docker |
| Where the handout, its appendix and its note differ from the chapter, its appendix and its Supplemental Note | `./check-book-sync.py` | Python 3 |
| Objects written with their notation macros, in all three documents | `./check-object-macros.py` | Python 3 |
| Every link and image on the site, and what Pages serves | `./check-web.py`, after `./publish-pages.py`, or with `--no-external` or `--no-live` to skip the links to other sites or what Pages serves | Python 3 |

`docs/` holds the make4ht pages that Pages served until 2026-12-10, with the copies of this repository's other files
that their build used. Leave it as it is: `./publish-pages.py` reads the old pages' addresses and anchors to write the
pages that send each old address to the same place on the MyST site.
