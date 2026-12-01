#!/usr/bin/env python3
"""Fail any object in the handout's math that isn't written with its own macro (rule D).

Rule D, Chris Carroll, 2026-11-15 10:16:51 EST (typed in the workspace-course-choice session): "I want you to ensure
that the handouts/chapters always use the macro for the object, rather than writing it in plain latex; e.g., there
should never be simply "$C$" but instead "$\\CLvl$" etc". So every symbol in math that names an economic object is
written with its macro: the registry's (@resources/notation), or @local's for an object the registry lacks. The print
is then decided in one place, the macro's definition.

Two checks:

- **A raw letter that names an object.** A raw letter may stay only where it names no object (a date, an index,
  Euler's e, the differential d, an operator, the generic variables of a math fact) or is a throwaway letter (Chris,
  2026-11-11: a regression's or a fitted function's coefficients, a small perturbation). ALLOWED lists each, with
  where it is allowed and why.
- **A function's macro without its argument:** a \\xFunc or \\XFunc with a date subscript and no argument, as in
  \\VFunc_{t}. Fix it by writing the argument, \\VFunc_{t}(...), or (\\cdot) where the function itself is meant: a
  function stays upright and never becomes an italic quantity's macro. Chris, 2026-11-30 11:13:23 EST (typed in the
  workspace-course-choice session): "Our universal notational convention is that functions are upright Roman letters,
  and quantities are italic.  Your change makes the value function render as a scalar quantity instead of a
  function.  Wherever that notational convention is set, reinforce the strictness with which we want to implement it, so
  this kind of mistake will be less likely in the future." The ruling is functions-upright-strictly, in
  workspace-course-choice's notation/rulings.yml and notation/schema-2026-11-15/notation-schema.md, Shape (C). It holds
  for the whole book and every handout connected to it, not for this handout alone: Chris, 2026-11-30 11:39:55 EST
  (typed in this repository's session): "This was not intended as a ruling specific to the TractableBufferStock context;
  it was meant to apply for the entire book and all the connected handouts." A number's macro (\\vNrm_{t}, \\VLvl_{t})
  is only for a value at a point, where the text says what it is the value of; when it is unclear whether an object is a
  function or a number, ask, and never guess toward italic. Until that ruling this check advised writing "the number's
  own macro", and that advice turned BlanchardFiniteHorizon's argument-less value function \\VFunc_{t} into an italic
  number. Chris, 2026-11-15 10:45:09 EST, of value: "It can be \\vLvl_{t} or \\VLvl_{t} but \\vFunc_{t} is the value
  function always and everywhere (nonitalic roman)". FUNC_ALLOWED is for a function that must stand without an argument,
  with the reason; a FUNC_HELD flag resolves toward the function.

HELD and FUNC_HELD list what waits for a decision of Chris's; it is reported, and doesn't fail the check. An entry of
any list that no longer matches anything fails it, so the lists can't go stale.

    ./check-object-macros.py            check TractableBufferStock.tex and TractableBufferStock-Appendix.tex
    ./check-object-macros.py FILE ...   check other files

Math is $...$, \\(...\\), \\[...\\], \\ensuremath{...} and the equation environments; inside it, the arguments of
\\text, \\label, \\mathtt and the like are not math. Comments, comment environments and everything after
\\end{document} don't print, so they are skipped. A letter is a Latin letter, or a Greek or Hebrew letter written
with its command; \\nabla counts too, since this handout once wrote an object with it.

Exit status: 0 nothing to fix, 1 something to fix.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = ['TractableBufferStock.tex', 'TractableBufferStock-Appendix.tex', 'TractableBufferStock-Macro.tex']  # the handout, its appendix since the split, and its note since 2026-11-25

# Raw letters. (letter, where it may stay raw, why). Where: a pattern searched near the letter, which is marked
# [[ ]]; None for anywhere.
ALLOWED = [
    ('t', None, 'the date'),
    ('i', None, 'an index: a country, in the cross-country regression'),
    ('d', r'\[\[d\]\]\s*\\', 'the differential, as in d\\cFunc'),
    ('x', r'\\uFunc\((\[\[)?x(\]\])?(\[\[)?y(\]\])?\)', 'the generic variables of a property of CRRA utility'),
    ('y', r'\\uFunc\((\[\[)?x(\]\])?(\[\[)?y(\]\])?\)', 'the generic variables of a property of CRRA utility'),
    ('x', r'\\MPC\(\\mNrm\+\[\[x\]\]\)|\[\[x\]\]_\{t(\+1)?\}|\$\[\[x\]\]\$ therefore',
     "the large-wealth argument's gap between c(m)/kappa and m: a throwaway letter"),
    ('\\Delta', None, 'the difference operator, like the differential d'),
    ('\\eta', r'\[\[\\eta\]\]_\{[01]\}', "a regression's coefficients: throwaway letters"),
    ('\\epsilon', r'\[\[\\epsilon\]\]_\{i\}', "a regression's error: a throwaway letter"),
    ('\\epsilon', r'\(1\+(\[\[)?\\epsilon(\]\])?\)\^\{(\[\[)?\\zeta(\]\])?\}', "the generic variables of the Math Facts'"
     ' Taylor approximations'),
    ('\\zeta', r'\(1\+(\[\[)?\\epsilon(\]\])?\)\^\{(\[\[)?\\zeta(\]\])?\}', "the generic variables of the Math Facts'"
     ' Taylor approximations'),
]

# (letter, where, why it waits): raw object letters left for a decision of Chris's, which the macro would anticipate.
HELD = [
    ('c', r'\\tilde\{\\mathbf\{\[\[c\]\]\}\}', "reverse shooting's approximation to the consumption function, a bold c:"
     ' its macro, \\cFunc, prints an upright c (a symbol batch)'),
]

# Functions' macros without their argument. (macro, where, why): the macro, as a pattern; where, a pattern searched
# in the math around it (its whole equation).
FUNC_ALLOWED = []
FUNC_HELD = []

GREEK = set('alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa varkappa lambda mu nu xi '
            'pi varpi rho varrho sigma varsigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi '
            'Sigma Upsilon Phi Psi Omega varGamma varDelta varTheta varLambda varXi varPi varSigma varUpsilon varPhi '
            'varPsi varOmega aleph beth gimel daleth ell mho eth nabla'.split())
MATH_ENVS = r'equation|align|gather|multline|eqnarray|displaymath|flalign|alignat'
NOT_MATH = re.compile(r'\\(label|ref|eqref|pageref|hyperref|href|url|cite[a-z]*|text[a-z]*|mathtt|mbox|hbox|'
                      r'operatorname|tag|begin|end)\*?\s*(\[[^\]]*\])?\s*\{')
WINDOW = 160  # how far around a letter its pattern may look
GROUP = r'\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}'  # a brace group, nested up to three deep
ACCENT = r'\\(?:bar|check|hat|tilde|breve|dot|ddot|vec|grave|acute|mathring|underline|overline|widehat|widetilde)'
FUNC = re.compile(r'(?:' + ACCENT + r'\s*\{\s*\\[A-Za-z]*Func\s*\}|\\[A-Za-z]*Func(?![A-Za-z]))'  # \bar{\cFunc}_{t} too
                  r"((?:\s*(?:[_^]\s*(?:" + GROUP + r"|\\[A-Za-z]+|[^\s{}])|'))+)")
SUBSCRIPT = re.compile(r'_\s*(' + GROUP + r'|\\[A-Za-z]+|[^\s{}])')
DATE = re.compile(r'(?<![A-Za-z\\])[tT](?![A-Za-z])|\\prd[tT](?![A-Za-z])|\\Alt\{')
ARGUMENT = re.compile(r'\s*(\\(left|bigl?|Bigl?|biggl?|Biggl?)\s*)?\(')


def blank(s, a, b):
    """Replace s[a:b] by spaces, keeping newlines, so offsets stay put."""
    return s[:a] + ''.join(ch if ch == '\n' else ' ' for ch in s[a:b]) + s[b:]


def printed(text):
    """The source with what doesn't print blanked: comments, comment environments, what follows \\end{document}."""
    for m in list(re.finditer(r'(?<!\\)%[^\n]*', text)):
        text = blank(text, m.start(), m.end())
    m = re.search(r'\\end\{document\}', text)
    if m:
        text = blank(text, m.start(), len(text))
    for m in list(re.finditer(r'\\begin\{comment\}.*?\\end\{comment\}', text, re.S)):
        text = blank(text, m.start(), m.end())
    return text


def argument_end(text, i):
    """The index just past the brace group whose opening brace is just before i."""
    depth = 1
    while i < len(text) and depth:
        depth += {'{': 1, '}': -1}.get(text[i], 0)
        i += 1
    return i


def math_spans(text):
    spans = []
    for m in re.finditer(r'\\begin\{(' + MATH_ENVS + r')\*?\}(.*?)\\end\{\1\*?\}', text, re.S):
        spans.append((m.start(2), m.end(2)))
    for pattern in (r'\\\[(.*?)\\\]', r'\\\((.*?)\\\)', r'(?<![\\$])\$\$(.+?)\$\$', r'(?<![\\$])\$(?!\$)(.+?)(?<!\\)\$'):
        spans += [(m.start(1), m.end(1)) for m in re.finditer(pattern, text, re.S)]
    for m in re.finditer(r'\\ensuremath\s*\{', text):
        spans.append((m.end(), argument_end(text, m.end()) - 1))
    spans.sort()
    kept = []
    for s, e in spans:
        if not kept or s >= kept[-1][1]:
            kept.append((s, e))
    return kept


def raw_letters(text, spans):
    """Yield (offset, letter) for each raw letter in the math."""
    for s, e in spans:
        span = text[s:e]
        for m in NOT_MATH.finditer(span):
            span = blank(span, m.end(), argument_end(span, m.end()) - 1)
        # TeX's own reading: a control word, a control symbol, or one character
        for m in re.finditer(r'\\[A-Za-z]+|\\.|[A-Za-z]', span, re.S):
            tok = m.group()
            if not tok.startswith('\\') or tok[1:] in GREEK:
                yield s + m.start(), tok


def functions_without_argument(text, spans):
    """Yield (offset, the macro with its scripts, its whole equation) for each dated function's macro with no argument."""
    for s, e in spans:
        span = text[s:e]
        for m in FUNC.finditer(span):
            dated = any(DATE.search(sub) for sub in SUBSCRIPT.findall(m.group(1)))
            if dated and not ARGUMENT.match(span, m.end()):
                yield s + m.start(), re.sub(r'\s+', '', m.group()), span


def check(path, problems, held_found, used):
    source = open(path, encoding='utf-8').read()
    text = printed(source)
    spans = math_spans(text)
    name = os.path.basename(path)
    line_of = lambda pos: source.count('\n', 0, pos) + 1

    for pos, letter in raw_letters(text, spans):
        near = text[max(0, pos - WINDOW):pos] + '[[' + letter + ']]' + text[pos + len(letter):pos + len(letter) + WINDOW]
        hit = next((('allowed', k) for k, (who, where, _) in enumerate(ALLOWED)
                    if who == letter and (where is None or re.search(where, near))), None)
        if hit is None:
            hit = next((('held', k) for k, (who, where, _) in enumerate(HELD)
                        if who == letter and re.search(where, near)), None)
            if hit:
                held_found.setdefault(hit, []).append(line_of(pos))
        if hit is None:
            problems.append(f'{name}:{line_of(pos)}: raw {letter} in math. Write the macro for the object it names; '
                            'if it names none, add it to ALLOWED with the reason')
        else:
            used.add(hit)

    for pos, macro, equation in functions_without_argument(text, spans):
        hit = next((('func allowed', k) for k, (what, where, _) in enumerate(FUNC_ALLOWED)
                    if re.match(what, macro) and re.search(where, equation)), None)
        if hit is None:
            hit = next((('func held', k) for k, (what, where, _) in enumerate(FUNC_HELD)
                        if re.match(what, macro) and re.search(where, equation)), None)
            if hit:
                held_found.setdefault(hit, []).append(line_of(pos))
        if hit is None:
            problems.append(f'{name}:{line_of(pos)}: {macro} is a function\'s macro without its argument. Write its '
                            'argument, as in \\VFunc_{t}(...), or (\\cdot) where the function itself is meant: a '
                            'function stays upright and never becomes an italic quantity\'s macro '
                            '(functions-upright-strictly). Unsure whether it is a function or a number? Ask; never '
                            'guess toward italic')
        else:
            used.add(hit)


def main():
    files = sys.argv[1:] or [os.path.join(HERE, f) for f in DEFAULT]
    problems, held_found, used = [], {}, set()
    for path in files:
        check(path, problems, held_found, used)
    tables = (('allowed', ALLOWED), ('held', HELD), ('func allowed', FUNC_ALLOWED), ('func held', FUNC_HELD))
    for kind, table in tables:
        for k, (what, _, why) in enumerate(table):
            if (kind, k) not in used:
                problems.append(f'The {kind} entry for {what} ({why}) matches nothing now: remove it')
    held = 0
    for kind, table in tables:
        for k, (what, _, why) in enumerate(table):
            lines = held_found.get((kind, k))
            if lines:
                held += len(lines)
                where = ', '.join(str(n) for n in sorted(set(lines)))
                print(f'held: {what.replace(chr(92) * 2, chr(92))}, {len(lines)} time(s), line(s) {where}: {why}')
    for p in problems:
        print(p)
    print(f'{len(problems)} problem(s), {held} held')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
