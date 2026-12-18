#!/usr/bin/env python3
"""Write the MyST version of the handout and its two companions, one page each: TractableBufferStock.md,
TractableBufferStock-Appendix.md and TractableBufferStock-Macro.md, from their .tex.

Ported from llorracc/PerfForesightCRRA's tex2myst.py (2026-11-25), and extended for what these documents have
and that one lacks: subsubsections, twelve figures, two tables, references to figures, the instructor notes,
margin notes, old-style {\\it ...}, math macros of the handout's own, and three pages that link to each other.

The math keeps its macros, exactly as the .tex writes them (\\cNrm, \\GIChFix, ...). MyST gets the shared
ones from the registry vendored in @resources: myst.yml extends @resources/notation/econark-math.yml. The
few the handout defines itself, in @local/TractableBufferStock.sty, are read from there at run time into
the page's frontmatter, as the book's chapter carries the same ones in its own frontmatter. Nothing spells
a macro out in the text (Chris, 2026-11-25, for PerfForesightCRRA).

MyST has no macros for text, so the handout's text macros (\\handoutC, ...) become Markdown links. Their
addresses are read at run time from their definitions in
@resources/texlive/texmf-local/tex/latex/llorracc-handouts.sty, and the figures' folder and the companion
PDFs' names from @local/dir-paths.tex. This is a web page, so it takes the definitions a web build of the
.sty takes: the first branch of each \\ifdvi ... \\else ... \\fi, which links to the web versions of the other
handouts, not the second, which links to their PDFs. As in LaTeX, the last definition of a macro wins. Since
econ-ark-tools #95 [handout-pages], \\handoutC{Name} and its kin call \\llorracc@handout, which links to Name's own
GitHub Pages when the .sty lists Name with \\handoutHome, and to its econ2 page otherwise; this script makes the
same choice for each name.

The three pages make one site, as the three PDFs make one handout; the site's download menu has the PDFs
(myst.yml). A link to a companion, \\href{\\HandoutPDF}, \\href{\\AppendixPDF} or \\href{\\MacroPDF}, goes to the
page of the PDF that @local/dir-paths.tex names. A reference to a label in another of the three (the PDFs reach
those with xr-hyper) is written as it is: MyST finds a label on any page of the site, so each label must be
unique across the three, which this script checks.

The .tex follows the book, and the .md follows the .tex: edit the book's page, carry the change to the .tex,
then run this script. Don't edit the .md by hand.

- "Figure~\\ref{fig:X}" becomes {numref}`fig:X`, which prints "Figure" and its number, as the chapter writes it.
- The notes are written as the book writes them: a \\marginFootnote is a margin note, a {margin} block after the
  paragraph that holds its mark, as the book places it; a \\footnote is a footnote, named from its first words
  (names, not numbers). The PDFs print both as footnotes. Chris: margin notes in the book, 2026-11-15 15:42:05;
  the handout's markup says which, 2026-11-16 10:45:02; and, on seeing footnotes on this site's preview,
  "You do not seem to have converted footnotes to margin notes here; do you do that only in the online
  chapter?" (2026-12-06 21:16:35 EST). A \\marginFootnoteAfterDisplay is a margin note that the book hangs right
  after a display, ahead of the words that finish the paragraph, which hold its mark (book #211 [margin-overlaps],
  2026-12-08). A margin note's paragraphs stay paragraphs.
- The instructor notes, \\opt{MarginNotes}{...}, are left out, as the PDF leaves them out.
- A figure shows the notebook's PNG of the same name in the figures' folder, the image the chapter shows; the
  PDF shows the notebook's PDF. Its \\FigNote becomes the book's note under the figure.
- A LaTeX command the script does not know stops it with an error, so nothing is dropped silently.

Usage: ./tex2myst.py [--check]
  --check  write nothing; exit 1 if a .md is not what this script would write.
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# The handout and its two companions, each a page of the site: NAME.tex makes NAME.md.
DOCUMENTS = ("TractableBufferStock", "TractableBufferStock-Appendix", "TractableBufferStock-Macro")
# The macros of @local/dir-paths.tex that name the three PDFs.
COMPANIONS = ("HandoutPDF", "AppendixPDF", "MacroPDF")
HANDOUTS_STY = ROOT / "@resources/texlive/texmf-local/tex/latex/llorracc-handouts.sty"
LOCAL_STY = ROOT / "@local/TractableBufferStock.sty"
DIR_PATHS = ROOT / "@local/dir-paths.tex"

TEXT_MACROS = ("handoutC", "handoutM", "FinSum", "InfSum", "MathFactsList", "TaylorOne", "TaylorTwo")
# Layout only: the frontmatter has the title, and the page sets its own spacing and breaks.
DROPPED = {"handoutHeader", "handoutNameMake", "centering", "pagebreak", "indent", "medskip", "raggedright",
           "strut", "noindent", "small"}
# What KaTeX writes for a local definition it can't read. Each prints nothing in the PDF either: \null is an
# empty box (\tSS, a placeholder subscript), \makebox[0pt]{} an empty box of no width (\hideSup). An empty group,
# not an empty string: MyST drops a macro whose definition is empty, and KaTeX then stops at it.
KATEX_FORMS = {r"\null": "{}", r"\makebox[0pt]{}": "{}"}
# Control symbols in text, as Markdown writes them: \@ only adjusts TeX's spacing after a period.
SYMBOLS = {" ": " ", "%": "%", "&": "&", "#": "#", "_": "_", ",": " ", "\n": " ", "$": "\\$", "@": ""}


class ConversionError(Exception):
    pass


def read_group(s, i):
    """Return (content, index after) for the brace group that opens at s[i]."""
    if i >= len(s) or s[i] != "{":
        raise ConversionError(f"expected '{{' at: {s[i:i + 60]!r}")
    depth, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ConversionError(f"unbalanced braces from: {s[i:i + 60]!r}")


def read_optional(s, i):
    """Return (content, index after) for an optional [argument] at s[i], or (None, i)."""
    if i < len(s) and s[i] == "[":
        j = s.index("]", i)
        return s[i + 1:j], j + 1
    return None, i


def skip_spaces(s, i):
    while i < len(s) and s[i] in " \t":
        i += 1
    return i


def strip_comments(s):
    """Drop LaTeX comments: an unescaped % to the end of its line, with the line's end."""
    return re.sub(r"(?<!\\)%[^\n]*\n?", "", s)


def without_hcode_branches(text):
    """Drop the tex4ht branch of each \\ifdefined\\HCode ... \\else ... \\fi, keeping the PDF's."""
    return re.sub(r"\\ifdefined\\HCode\b.*?\\else\b(.*?)\\fi\b", r"\1", text, flags=re.S)


# A TeX conditional's words: any \\if... opens one (\\ifdvi, \\ifcsname, \\ifdefined, \\ifx, ...), \\fi closes it.
CONDITIONAL = re.compile(r"\\(if[A-Za-z@]*|else|fi)(?![A-Za-z@])")


def web_branches(text):
    """`text` with each \\ifdvi ... \\else ... \\fi (or \\ifdvi ... \\fi) replaced by its first branch, the one a web
    build (tex4ht) takes. Conditionals nested inside are kept, and their \\else and \\fi are not the block's."""
    out, i = [], 0
    while (m := re.search(r"\\ifdvi(?![A-Za-z@])", text[i:])) is not None:
        start = i + m.start()
        out.append(text[i:start])
        depth, else_at, fi = 0, None, None
        for t in CONDITIONAL.finditer(text, i + m.end()):
            word = t.group(1)
            if word.startswith("if"):
                depth += 1
            elif word == "else" and depth == 0 and else_at is None:
                else_at = t.start()
            elif word == "fi":
                if depth == 0:
                    fi = t
                    break
                depth -= 1
        if fi is None:
            raise ConversionError("an \\ifdvi without its \\fi")
        out.append(text[i + m.end():else_at if else_at is not None else fi.start()])
        i = fi.end()
    out.append(text[i:])
    return "".join(out)


def handout_links(path):
    """What \\llorracc@handout needs, from the .sty's web build: its body (three arguments) and the names that
    \\handoutHome lists, whose handouts have GitHub Pages. (None, set()) if the .sty has no \\llorracc@handout."""
    text = web_branches(strip_comments(path.read_text()))
    homes = set(re.findall(r"\\handoutHome\{([^{}]+)\}", text))
    m = re.search(r"\\newcommand\{\\llorracc@handout\}\[3\]", text)
    if m is None:
        return None, homes
    body, _ = read_group(text, m.end())
    return body, homes


def resolve_handout_link(body, defn, homes):
    """`body` with each \\llorracc@handout{a}{b}{Name} written out: its definition `defn` with the arguments put in,
    and its \\ifcsname llorracc@handout@home@Name\\endcsname ... \\else ... \\fi decided as LaTeX decides it."""
    def one(m):
        if defn is None:
            raise ConversionError("\\llorracc@handout is used but the .sty does not define it")
        out = defn
        for k, arg in enumerate(m.groups(), 1):
            out = out.replace(f"#{k}", arg)
        c = re.fullmatch(r"\s*\\ifcsname\s*llorracc@handout@home@([^\\\s]+)\\endcsname(.*?)\\else(.*?)\\fi\s*", out, re.S)
        if c is None:
            raise ConversionError(f"\\llorracc@handout's definition, {defn!r}, is not the form this script reads")
        return (c.group(2) if c.group(1) in homes else c.group(3)).strip()
    return re.sub(r"\\llorracc@handout\{([^{}]*)\}\{([^{}]*)\}\{([^{}]*)\}", one, body)


def macro_definitions(path, names, text=None):
    """Read \\newcommand / \\providecommand definitions of the given names: {name: (nargs, body)}.
    A web page takes a web build's definitions: those in the first branch of each \\ifdvi (web_branches)."""
    text = web_branches(strip_comments(path.read_text()) if text is None else text)
    found = {}
    for m in re.finditer(r"\\(?:newcommand|providecommand|renewcommand)\{\\([A-Za-z]+)\}(\[(\d)\])?", text):
        name = m.group(1)
        if name not in names:
            continue
        body, _ = read_group(text, m.end())
        found[name] = (int(m.group(3) or 0), body)  # a later definition (\renewcommand) wins
    missing = [n for n in names if n not in found]
    if missing:
        raise ConversionError(f"{path.name} does not define: {', '.join(missing)}")
    return found


def local_math_macros(used):
    """The handout's own math macros that `used` (a set of names) needs, for the page's frontmatter.

    Read from @local/TractableBufferStock.sty: its \\ensuremath wrappers go, since KaTeX is always in math, and a
    body KaTeX can't read is written the way KATEX_FORMS says."""
    text = strip_comments(LOCAL_STY.read_text())
    defined = set(re.findall(r"\\(?:newcommand|providecommand|renewcommand)\{\\([A-Za-z]+)\}", text))
    names = sorted(defined & used)
    out = {}
    for name, (nargs, body) in macro_definitions(LOCAL_STY, names, text).items():
        if nargs:
            raise ConversionError(f"\\{name} takes arguments; write its frontmatter form by hand")
        m = re.fullmatch(r"\s*\\ensuremath\{(.*)\}\s*", body, flags=re.S)
        body = m.group(1) if m else body.strip()
        body = KATEX_FORMS.get(body, body)
        if re.search(r"\\(makebox|null|ensuremath|hbox|mbox)\b", body):
            raise ConversionError(f"\\{name}'s definition, {body!r}, needs a KaTeX form (KATEX_FORMS)")
        out[name] = body
    return out


def all_targets():
    """Every name a link can land on, in any of the three documents: {name: document}. MyST resolves a label on any
    page of the site, so each must be unique across the three."""
    names = {}
    for doc in DOCUMENTS:
        text = strip_comments((ROOT / f"{doc}.tex").read_text())
        for name in re.findall(r"\\(?:label|hypertarget|footnoteLabel)\{([^}]+)\}", text):
            if name in names:
                raise ConversionError(f"the target {name} is in {names[name]}.tex and again in {doc}.tex")
            names[name] = doc
    return names


def split_blocks(md):
    """Split Markdown at its blank lines into blocks, keeping a fenced block (a figure, a display) whole."""
    blocks, cur, fenced = [], [], False
    for ln in md.split("\n"):
        s = ln.strip()
        if not s and not fenced:
            if cur:
                blocks.append("\n".join(cur))
                cur = []
            continue
        cur.append(ln)
        if s.startswith("```"):
            fenced = not fenced if s == "```" or not fenced else fenced
    if cur:
        blocks.append("\n".join(cur))
    return blocks


def yaml_text(text):
    """A title as a YAML string: plain where YAML allows it, else in single quotes."""
    if re.fullmatch(r"[A-Za-z0-9][^:#'\"\n]*", text):
        return text
    return "'" + text.replace("'", "''") + "'"


class Converter:
    def __init__(self, name, targets):
        self.name = name  # the document: NAME.tex makes NAME.md
        self.targets = targets  # every target in the three documents (all_targets)
        self.text_macros = macro_definitions(HANDOUTS_STY, TEXT_MACROS)
        self.handout_link, self.handout_homes = handout_links(HANDOUTS_STY)
        dir_paths = without_hcode_branches(strip_comments(DIR_PATHS.read_text()))
        paths = macro_definitions(DIR_PATHS, ("FigDir",) + COMPANIONS, dir_paths)
        self.paths = {k: v[1].replace("\\econtexRoot/", "") for k, v in paths.items()}
        for k in COMPANIONS:  # each names one of the three PDFs; on the site, a link to it goes to its page
            pdf = Path(self.paths[k])
            if pdf.suffix != ".pdf" or pdf.stem not in DOCUMENTS:
                raise ConversionError(f"\\{k} names {pdf}, which is not the PDF of one of {', '.join(DOCUMENTS)}")
            self.paths[k] = pdf.with_suffix(".md").name
        self.footnotes = []  # (name, text)
        self.margin_notes = []  # their text, in order; the paragraph that held each mark holds \x01index\x01
        self.after_display = []  # for each margin note, whether it is a \marginFootnoteAfterDisplay
        self.math_text = []  # every piece of math, to find the local macros it uses

    # ---- math ----------------------------------------------------------------------------------
    @staticmethod
    def top_level(inner):
        """Positions of the row breaks (\\\\) and alignment marks (&) in `inner` that belong to it, not to a group
        or a nested environment: ([row breaks], [marks])."""
        rows, marks, depth, envs, i = [], [], 0, 0, 0
        while i < len(inner):
            if inner.startswith("\\\\", i):
                if depth == 0 and envs == 0:
                    rows.append(i)
                i += 2
                continue
            if inner.startswith("\\begin{", i):
                envs += 1
            elif inner.startswith("\\end{", i):
                envs -= 1
            c = inner[i]
            if c == "\\":
                i += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == "&" and depth == 0 and envs == 0:
                marks.append(i)
            i += 1
        return rows, marks

    def book_form(self, content):
        """The display as the chapter writes it. The .tex wraps every display in gathered and aligned; the chapter
        writes a one-row display bare and a multi-row one in aligned alone. Only the form changes."""
        m = re.fullmatch(r"\s*\\begin\{gathered\}\s*\\begin\{aligned\}(.*)\\end\{aligned\}\s*\\end\{gathered\}\s*",
                         content, flags=re.S)
        if not m:
            return content
        inner = m.group(1)
        rows, marks = self.top_level(inner)
        if rows:
            return "\\begin{aligned}" + inner + "\\end{aligned}"
        for i in reversed(marks):  # one row: its alignment mark aligns nothing
            inner = inner[:i] + inner[i + 1:]
        return inner

    def math_block(self, content, numbered):
        content = strip_comments(content)
        labels = re.findall(r"\\label\{([^}]+)\}", content)
        if len(labels) > 1:
            raise ConversionError(f"one display with several labels: {labels}")
        content = re.sub(r"\\label\{[^}]+\}", "", content)
        # In LaTeX, \notag (or \nonumber) anywhere in an equation removes its one number.
        if re.search(r"\\(notag|nonumber)\b", content):
            numbered = False
        content = re.sub(r"\\(notag|nonumber)\b", "", content)
        self.math_text.append(content)
        content = self.book_form(content)
        lines = [" ".join(ln.split()) for ln in content.strip().splitlines()]
        lines = [ln for ln in lines if ln]
        head = ["```{math}"]
        if labels:
            head.append(f":label: {labels[0]}")
        if not numbered:
            head.append(":enumerated: false")
        return "\n\n" + "\n".join(head + lines + ["```"]) + "\n\n"

    # ---- text ----------------------------------------------------------------------------------
    def link_target(self, label):
        """A label on this page or on another of the site's: MyST finds it on any of them."""
        if label not in self.targets:
            raise ConversionError(f"no \\label, \\hypertarget or \\footnoteLabel {label} in the three documents")
        return f"#{label}"

    def url(self, raw):
        raw = raw.strip()
        if raw.startswith("\\"):
            name = raw[1:]
            if name not in self.paths:
                raise ConversionError(f"unknown address macro \\{name}")
            return self.paths[name]
        return raw.replace("\\#", "#").replace("\\%", "%")

    def footnote_name(self, text):
        plain = re.sub(r"\x00[^\x00]+\x00", "", text)  # a target is not words
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", plain)  # link text only
        plain = re.sub(r"\$[^$]*\$", " ", plain)
        plain = re.sub(r"\{[a-z:]+\}`[^`]*`", " ", plain)  # roles: citations, references
        words = re.findall(r"[a-z0-9]+", plain.lower().replace("'", "").replace("’", ""))
        taken = {n for n, _ in self.footnotes}
        for k in range(3, len(words) + 1):
            name = "-".join(words[:k])
            if name not in taken:
                return name
        raise ConversionError(f"cannot name footnote: {text[:60]!r}")

    def convert(self, s):
        """Convert text-mode LaTeX to MyST Markdown, passing math through unchanged."""
        # "Figure~\ref{fig:X}" is the chapter's {numref}`fig:X`, which prints the word and the number.
        s = re.sub(r"Figure~\\ref\{([^}]+)\}", r"\\FigureRef{\1}", s)
        out = []
        i = 0
        n = len(s)
        while i < n:
            c = s[i]
            if c == "%":
                j = s.find("\n", i)
                i = n if j < 0 else j + 1
            elif c == "$":
                j = i + 1
                while j < n and not (s[j] == "$" and s[j - 1] != "\\"):
                    j += 1
                if j >= n:
                    raise ConversionError(f"unclosed $ at: {s[i:i + 60]!r}")
                self.math_text.append(s[i + 1:j])
                out.append("$" + " ".join(s[i + 1:j].split()) + "$")
                i = j + 1
            elif c == "{":
                i = self.group(s, i, out)
            elif s.startswith("``", i):
                out.append("“")
                i += 2
            elif s.startswith("''", i):
                out.append("”")
                i += 2
            elif c == "`":
                out.append("‘")
                i += 1
            elif s.startswith("---", i):
                out.append("—")
                i += 3
            elif s.startswith("--", i):
                out.append("–")
                i += 2
            elif c == "~":
                out.append(" ")
                i += 1
            elif c == "\\":
                i = self.command(s, i, out)
            else:
                out.append(c)
                i += 1
        return "".join(out)

    def group(self, s, i, out):
        """A brace group in text: {\\it ...}, {\\em ...} and {\\bf ...} are the old font switches; any other
        group is TeX's grouping, which prints its content."""
        body, k = read_group(s, i)
        m = re.match(r"\\(it|em|sl|bf)\b\s*", body)
        if m:
            inner = self.convert(body[m.end():]).strip()
            mark = "**" if m.group(1) == "bf" else "*"
            out.append(f"{mark}{inner}{mark}")
        else:
            out.append(self.convert(body))
        return k

    def command(self, s, i, out):
        m = re.match(r"\\([A-Za-z]+\*?)", s[i:])
        if not m:  # a control symbol: \  \% \& \# \_ \, \$ \@
            sym = s[i + 1:i + 2]
            if sym not in SYMBOLS:
                self.fail(s, i)
            out.append(SYMBOLS[sym])
            return i + 2
        name = m.group(1)
        j = i + 1 + len(name)

        if name in ("begin",):
            env, k = read_group(s, j)
            end = f"\\end{{{env}}}"
            e = s.find(end, k)
            if e < 0:
                raise ConversionError(f"no {end}")
            body, after = s[k:e], e + len(end)
            if env in ("equation", "equation*"):
                out.append(self.math_block(body, numbered=(env == "equation")))
            elif env == "figure":
                out.append(self.figure(body))
            elif env == "table":
                out.append(self.table(body))
            elif env == "tabular":
                out.append(self.tabular(body))
            elif env == "center":  # the page centers nothing; what is inside stays
                out.append("\n\n" + self.convert(body) + "\n\n")
            elif env == "itemize":
                out.append(self.itemize(body))
            elif env == "verbatimwrite":
                pass  # the title, which the frontmatter carries
            else:
                raise ConversionError(f"unknown environment {env}")
            return after
        if name in ("section", "subsection", "subsubsection"):
            title, k = read_group(s, j)
            k2 = skip_spaces(s, k)
            label = None
            if s.startswith("\\label", k2):
                label, k = read_group(s, k2 + len("\\label"))
            hashes = {"section": "##", "subsection": "###", "subsubsection": "####"}[name]
            target = f"({label})=\n" if label else ""
            out.append(f"\n\n{target}{hashes} {self.convert(title).strip()}\n\n")
            return k
        if name == "footnote":
            body, k = read_group(s, j)
            text = " ".join(self.convert(body).split())
            fn = self.footnote_name(text)
            self.footnotes.append((fn, text))
            out.append(f"[^{fn}]")
            return k
        # A margin note in the book: document() puts it after the paragraph that holds this mark; a
        # \marginFootnoteAfterDisplay, between the display and the words after it that hold the mark. Its paragraphs
        # stay paragraphs.
        if name in ("marginFootnote", "marginFootnoteAfterDisplay"):
            body, k = read_group(s, j)
            paras = (" ".join(p.split()) for p in re.split(r"\n[ \t]*\n", self.convert(body)))
            self.margin_notes.append("\n\n".join(p for p in paras if p))
            self.after_display.append(name == "marginFootnoteAfterDisplay")
            out.append(f"\x01{len(self.margin_notes) - 1}\x01")
            return k
        # The instructor notes, \opt{MarginNotes}{\marginpar{...}}, which the PDF leaves out too.
        if name == "opt":
            which, k = read_group(s, j)
            if which != "MarginNotes":
                raise ConversionError(f"\\opt{{{which}}}: only the MarginNotes are known")
            _, k = read_group(s, k)
            return k
        if name == "href":
            url, k = read_group(s, j)
            text, k = read_group(s, k)
            out.append(f"[{self.convert(text)}]({self.url(url)})")
            return k
        if name == "hyperref":
            label, k = read_optional(s, j)
            text, k = read_group(s, k)
            out.append(f"[{self.convert(text)}]({self.link_target(label)})")
            return k
        if name == "hyperlink":
            target, k = read_group(s, j)
            text, k = read_group(s, k)
            out.append(f"[{self.convert(text)}]({self.link_target(target)})")
            return k
        if name == "hypertarget":
            target, k = read_group(s, j)
            text, k = read_group(s, k)
            out.append(f"\x00{target}\x00" + self.convert(text))
            return k
        if name == "label":
            target, k = read_group(s, j)
            out.append(f"\x00{target}\x00")
            return k
        # A figure's note ends with "[live version]", a link to the footnote with the figure notebook's links,
        # which ends with \footnoteLabel (@local/TractableBufferStock.sty). Written as the book writes it.
        if name == "LiveVersion":
            target, k = read_group(s, j)
            out.append(f"[[live version]]({self.link_target(target)})")
            return k
        if name == "footnoteLabel":
            target, k = read_group(s, j)
            out.append(f"\x00{target}\x00")
            return k
        if name == "FigureRef":
            label, k = read_group(s, j)
            out.append(f"{{numref}}`{label}`")
            return k
        if name == "ref":
            label, k = read_group(s, j)
            out.append(f"{{numref}}`%s <{label}>`")
            return k
        if name == "eqref":
            label, k = read_group(s, j)
            out.append(f"{{eq}}`{label}`")
            return k
        if name in ("cite", "citet", "citep"):
            keys, k = read_group(s, j)
            role = "cite:p" if name == "citep" else "cite:t"
            out.append(f"{{{role}}}`{','.join(x.strip() for x in keys.split(','))}`")
            return k
        if name in ("textit", "emph"):
            body, k = read_group(s, j)
            out.append(f"*{self.convert(body)}*")
            return k
        if name == "textbf":
            body, k = read_group(s, j)
            out.append(f"**{self.convert(body)}**")
            return k
        if name == "texttt":
            body, k = read_group(s, j)
            # A link in code font, \texttt{\href{url}{text}}, is the chapter's [`text`](url).
            ml = re.fullmatch(r"\s*\\href\{([^}]*)\}\{([^}]*)\}\s*", body)
            out.append(f"[`{ml.group(2)}`]({self.url(ml.group(1))})" if ml else f"`{body}`")
            return k
        if name == "ensuremath":
            body, k = read_group(s, j)
            mt = re.fullmatch(r"\s*\\mathtt\{(.*)\}\s*", body, flags=re.S)
            if not mt:
                self.math_text.append(body)
            out.append(f"`{mt.group(1)}`" if mt else f"${body}$")
            return k
        if name == "texorpdfstring":
            tex_form, k = read_group(s, j)
            _, k = read_group(s, k)
            out.append(self.convert(tex_form))
            return k
        # A table cell's \parbox[t]{width}{text} is its text: the page sizes its columns itself.
        if name == "parbox":
            _, k = read_optional(s, j)
            _, k = read_group(s, k)
            body, k = read_group(s, k)
            out.append(self.convert(body))
            return k
        if name in self.text_macros:
            nargs, body = self.text_macros[name]
            k = j
            for a in range(1, nargs + 1):
                arg, k = read_group(s, k)
                body = body.replace(f"#{a}", arg)
            body = resolve_handout_link(body, self.handout_link, self.handout_homes)
            out.append(self.convert(body))
            return k
        if name in ("bibliographystyle", "bibliography"):
            _, k = read_group(s, j)
            return k  # MyST lists the references itself
        if name in DROPPED:
            return j
        if name == "appendix":
            return j
        return self.fail(s, i)

    def fail(self, s, i):
        raise ConversionError(f"unknown LaTeX at: {s[i:i + 60]!r}")

    def figure(self, body):
        body = strip_comments(body)
        cap_at = body.index("\\caption")
        caption, k = read_group(body, cap_at + len("\\caption"))
        label = re.search(r"\\label\{([^}]+)\}", body).group(1)
        g = re.search(r"\\includegraphics(\[[^\]]*\])?\{([^}]+)\}", body)
        path = g.group(2).replace("\\FigDir", self.paths["FigDir"])
        # The notebook's PNG of the figure, the image the chapter shows (the PDF shows the notebook's PDF).
        if not Path(path).suffix:
            path += ".png"
        if not (ROOT / path).exists():
            raise ConversionError(f"figure {label}: no {path}")
        caption = " ".join(self.convert(caption).split())
        # A \FigNote under the image becomes the figure's legend, the paragraph after the caption, which begins
        # "Note:" as the macro prints it. The class note-under shows the title above the image and the note just
        # under it, as in the book (myst-page-style.css).
        options = ""
        note_at = body.find("\\FigNote")
        if note_at >= 0:
            note, _ = read_group(body, note_at + len("\\FigNote"))
            caption += "\n\nNote: " + " ".join(self.convert(note).split())
            options = ":class: note-under\n"
        return f"\n\n```{{figure}} {path}\n:label: {label}\n{options}\n{caption}\n```\n\n"

    def table(self, body):
        """A table float holding one tabular, with no caption."""
        body = strip_comments(body)
        if "\\caption" in body or "\\label" in body:
            raise ConversionError("a table with a caption or label: write it as a {table} directive")
        start = body.index("\\begin{tabular}") + len("\\begin{tabular}")
        return self.tabular(body[start:body.index("\\end{tabular}", start)])

    def tabular(self, body):
        """A tabular (its column letters, then its rows): a Markdown table, as the book writes it. Its layout
        (centering, font size, column separation, row stretch, rules) is the page's to set."""
        body = strip_comments(body)
        cols, k = read_group(body, 0)
        rows = [r.strip() for r in re.split(r"\\\\", body[k:])]
        rows = [r for r in rows if r]
        header_rule = len(rows) > 1 and rows[1].startswith("\\hline")
        cells = []
        for r in rows:
            r = re.sub(r"^\\hline\s*", "", r)
            if not r:
                continue
            parts = self.split_cells(r)
            if len(parts) != len(cols):
                raise ConversionError(f"a row with {len(parts)} cells in a {len(cols)}-column table: {r[:60]!r}")
            cells.append(["" if not p.strip() else " ".join(self.convert(p).split()) for p in parts])
        if not header_rule:
            raise ConversionError("a table without a rule under its first row: which row is the header?")
        lines = ["| " + " | ".join(cells[0]) + " |", "|" + "---|" * len(cols)]
        lines += ["| " + " | ".join(c if c else "" for c in row) + " |" for row in cells[1:]]
        return "\n\n" + "\n".join(ln.replace("|  |", "| |") for ln in lines) + "\n\n"

    @staticmethod
    def split_cells(row):
        """Split a tabular row at its &, outside math and braces."""
        parts, depth, math, cur = [], 0, False, []
        i = 0
        while i < len(row):
            c = row[i]
            if c == "\\":
                cur.append(row[i:i + 2])
                i += 2
                continue
            if c == "$":
                math = not math
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == "&" and depth == 0 and not math:
                parts.append("".join(cur))
                cur = []
                i += 1
                continue
            cur.append(c)
            i += 1
        parts.append("".join(cur))
        return parts

    def itemize(self, body):
        items = re.split(r"\\item\b", body)
        if items[0].strip():
            raise ConversionError("text before the first \\item")
        lines = ["- " + " ".join(self.convert(it).split()) for it in items[1:]]
        return "\n\n" + "\n".join(lines) + "\n\n"

    # ---- document ------------------------------------------------------------------------------
    def document(self):
        tex = (ROOT / f"{self.name}.tex").read_text()
        title = re.search(r"\\begin\{verbatimwrite\}\{[^}]*\}\s*(.*?)\s*\\end\{verbatimwrite\}", tex, re.S).group(1)
        # Comments first: the handout has a commented-out \end{document} part of the way through.
        tex = strip_comments(tex)
        body = tex[tex.index("\\begin{document}") + len("\\begin{document}"):tex.index("\\end{document}")]
        md = self.convert(body)

        # Targets from \hypertarget, \label and \footnoteLabel go on their own line before the paragraph that held them.
        # MyST gives a block one label, so where several fall on one block, each but the last labels an empty div
        # just before it: the handout's \hypertarget{GIFMax}{}\hypertarget{DiscountMaxGICTBS}{}, two names for one
        # place in the PDF, stay two anchors on the page.
        # A margin note goes right after the block that held its mark, as the book places it beside its paragraph;
        # a paragraph that a display interrupts is two blocks here, and the note follows the one with the mark. A
        # \marginFootnoteAfterDisplay goes just before the block that held its mark, which must follow a display.
        fixed = []
        for b in split_blocks(md):
            targets = re.findall(r"\x00([^\x00]+)\x00", b)
            marks = [int(i) for i in re.findall(r"\x01(\d+)\x01", b)]
            if targets or marks:
                b = re.sub(r"\x00[^\x00]+\x00|\x01\d+\x01", "", b).strip("\n")
            ahead = [self.margin_block(self.margin_notes[i]) for i in marks if self.after_display[i]]
            if ahead and not (fixed and fixed[-1].strip().startswith("```{math}") and fixed[-1].strip().endswith("```")):
                raise ConversionError("a \\marginFootnoteAfterDisplay whose words don't come right after a display")
            fixed += ahead
            extra = "".join(f"({t})=\n:::{{div}}\n:::\n\n" for t in targets[:-1])
            fixed.append(extra + (f"({targets[-1]})=\n" if targets else "") + b)
            fixed += [self.margin_block(self.margin_notes[i]) for i in marks if not self.after_display[i]]
        md = "\n\n".join(fixed)

        # Tidy: no indentation or trailing spaces outside fenced blocks (trailing spaces would make
        # hard breaks), and no runs of blank lines.
        lines, fenced = [], False
        for ln in md.splitlines():
            if ln.strip().startswith("```"):
                fenced = not fenced if ln.strip() == "```" or not fenced else fenced
            lines.append(ln.rstrip() if fenced else ln.strip())
        md = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()

        # A footnote with a target (\footnoteLabel) is written over several lines, the target first.
        def definition(name, text):
            targets = re.findall(r"\x00([^\x00]+)\x00", text)
            if not targets:
                return f"[^{name}]: {text}"
            lines = [f"({t})=" for t in targets] + [re.sub(r"\x00[^\x00]+\x00", "", text).strip()]
            return f"[^{name}]:\n" + "\n".join("    " + ln for ln in lines)

        notes = "\n".join(definition(name, text) for name, text in self.footnotes)
        if "\x01" in notes:
            raise ConversionError("a margin note inside a footnote, which has no paragraph to sit beside")

        # The handout's own math macros that its math uses, defined as @local/TractableBufferStock.sty defines them.
        used = set(re.findall(r"\\([A-Za-z]+)", " ".join(self.math_text)))
        local = local_math_macros(used)
        math = "".join(f"  '\\{name}': '{body}'\n" for name, body in local.items())
        head = (
            "---\n"
            f"title: {yaml_text(title)}\n"
            "numbering:\n"
            "  headings: true\n"
            + (f"math:\n{math}" if math else "")
            + "---\n\n"
            f"% Generated from {self.name}.tex by tex2myst.py. Don't edit this file: edit the book's page, carry the\n"
            "% change to the .tex, and run ./tex2myst.py. The math keeps its macros: myst.yml takes the shared\n"
            "% ones from the registry in @resources (notation/econark-math.yml), and the frontmatter above the\n"
            "% handout's own, from @local/TractableBufferStock.sty.\n\n"
        )
        return head + md + ("\n\n" + notes if notes else "") + "\n"

    @staticmethod
    def margin_block(text):
        """A margin note, as the book writes one: its target (a \\footnoteLabel) on the first line, then its text."""
        targets = re.findall(r"\x00([^\x00]+)\x00", text)
        text = re.sub(r"\x00[^\x00]+\x00", "", text).strip()
        return ":::{margin}\n" + "".join(f"({t})=\n" for t in targets) + text + "\n:::"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if a .md is out of date; write nothing")
    args = ap.parse_args()
    pages = {}
    try:
        targets = all_targets()
    except ConversionError as e:
        print(f"tex2myst: {e}", file=sys.stderr)
        return 2
    for name in DOCUMENTS:
        try:
            pages[ROOT / f"{name}.md"] = Converter(name, targets).document()
        except ConversionError as e:
            print(f"tex2myst: {name}.tex: {e}", file=sys.stderr)
            return 2
    names = ", ".join(out.name for out in pages)
    if args.check:
        stale = [out.name for out, md in pages.items() if not out.exists() or out.read_text() != md]
        if stale:
            print(f"tex2myst: out of date: {', '.join(stale)}; run ./tex2myst.py", file=sys.stderr)
            return 1
        print(f"tex2myst: current: {names}")
        return 0
    for out, md in pages.items():
        out.write_text(md)
    print(f"tex2myst: wrote {names}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
