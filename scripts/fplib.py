"""Shared helpers for the translation scripts of The Fundamental Principles book."""
import os
import re
import sys
from collections import Counter

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SOURCE_LANG = 'en'

# Macros used in the chapters. Their arguments are translatable text unless listed in NON_TRANSLATABLE_ARGS.
BOOK_MACROS = [
    r'\principle{n}{short title}{statement}', r'\fpchapter{}', r'\clause{}', r'\subclause{}',
    r'\sourcegroup{}', r'\source{}', r'\note{}', r'\smallpara{}', r'\yearbooknote{}', r'\signature{}',
    r'\introsection{}', r'\fpepigraph{verse}{reference}', r'\qpar', r'\textit{}', r'\underline{}', r'\textbf{}',
    r'\textgreek{}', r'\future{}', r'\fpfigure[w]{file}{caption}', r'\costumefigure{file}{file}{caption}',
    r'\fullpageimage{file}', r'\landscapechart{file}',
    r'\begin{comparisontable}{left heading}{right heading}', r'\comparisonsection{}', r'\switchcolumn',
    r'\comparisonrowend', r'\end{comparisontable}',
    r'\begin{prophecytable}{}{}{}{}', r'\prophecysection{}', r'\prophecysectionnote{}',
    r'\prophecyrow{}{}{}{}', r'\end{prophecytable}', r'\newline',
]

# Paragraphs that consist only of these are copied without translation.
STRUCTURAL = re.compile(r'^\s*(\\(fullpageimage|landscapechart|clearpage|vspace\*?|input|switchcolumn|comparisonrowend|'
                        r'end\{comparisontable\}|end\{prophecytable\})(\{[^{}]*\})?\s*)+$')


def die(msg):
    sys.exit('Error: ' + msg)


def load_config(lang):
    path = os.path.join(ROOT, 'lang', lang, 'config.yaml')
    if not os.path.exists(path):
        die(f"config file '{path}' does not exist. Create the language with scripts/create-language.py first.")
    with open(path, encoding='utf-8') as f:
        cfg = yaml.safe_load(f) or {}
    for key in ('language', 'translation_mapping', 'bible_verse_translation'):
        if key not in cfg:
            die(f"'{key}' is missing in {path}")
    return cfg


def chapter_files():
    """Chapter file names in reading order, taken from lang/en/content.tex."""
    content = open(os.path.join(ROOT, 'lang', SOURCE_LANG, 'content.tex'), encoding='utf-8').read()
    names = re.findall(r'\\inputchapter\{([^}]+)\}', content)
    return [n + '.tex' for n in names]


def split_paragraphs(content):
    return [p.strip('\n') for p in re.split(r'\n\s*\n', content) if p.strip()]


def is_structural(par):
    return bool(STRUCTURAL.match(par)) or all(l.strip().startswith('%') for l in par.splitlines())


def macro_signature(text):
    """Counter of macro names and environment names -- must be identical in source and translation."""
    sig = Counter(re.findall(r'\\[A-Za-z]+\*?', text))
    sig.update('env:' + e for e in re.findall(r'\\(?:begin|end)\{([^}]+)\}', text))
    return sig


def brace_balance(text):
    depth = 0
    t = re.sub(r'\\[{}]', '', text)
    for ch in t:
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def structure_problems(src, trg):
    """List of human-readable differences in LaTeX structure between a source and translated paragraph."""
    problems = []
    a, b = macro_signature(src), macro_signature(trg)
    if a != b:
        missing = a - b
        extra = b - a
        if missing:
            problems.append('missing ' + ', '.join(f'{k}x{v}' for k, v in missing.items()))
        if extra:
            problems.append('extra ' + ', '.join(f'{k}x{v}' for k, v in extra.items()))
    if not brace_balance(trg):
        problems.append('unbalanced braces')
    return problems


# ---------------------------------------------------------------- typographic quotation marks

def is_considered_letter(c):
    if c in '{}':
        return False
    return c.isalpha()


def fix_quotation_marks(text):
    """Replace straight quotes by typographic ones (LLMs often output straight quotes)."""
    result = []
    for i, ch in enumerate(text):
        if ch in "\"'":
            prev = text[i - 1] if i > 0 else None
            nxt = text[i + 1] if i < len(text) - 1 else None
            if ch == "'" and prev is not None and nxt is not None and is_considered_letter(prev) and is_considered_letter(nxt):
                result.append('’')
                continue
            if prev is None or prev.isspace() or (not prev.isalpha() and prev not in '{}' and prev not in '.,?!:;') or prev == '{':
                result.append('“' if ch == '"' else '‘')
            elif nxt is None or nxt.isspace() or not is_considered_letter(nxt):
                result.append('”' if ch == '"' else '’')
            elif is_considered_letter(prev) and is_considered_letter(nxt):
                result.append('”' if ch == '"' else '’')
            else:
                result.append(ch)
        else:
            result.append(ch)
    return ''.join(result)
