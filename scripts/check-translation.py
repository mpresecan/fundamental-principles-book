#!/usr/bin/env python3
"""Compare the LaTeX structure of a translation with the English chapters.

    python scripts/check-translation.py <lang> [chapter.tex ...]

For every chapter it reports: missing files, a different number of paragraphs, and paragraphs whose
macros (\\source, \\underline, \\clause, ...) or braces differ from the English paragraph at the same position.
Run it before compiling a translated book; it points at the exact paragraph to fix.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fplib import ROOT, chapter_files, split_paragraphs, structure_problems  # noqa: E402


def strip_comments(text):
    return '\n'.join(l for l in text.splitlines() if not l.lstrip().startswith('%'))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    lang = sys.argv[1]
    files = sys.argv[2:] or chapter_files()
    total = 0
    for name in files:
        src = os.path.join(ROOT, 'lang', 'en', 'chapters', name)
        dst = os.path.join(ROOT, 'lang', lang, 'chapters', name)
        if not os.path.exists(dst):
            print(f'{name}: not translated yet')
            continue
        a = [p for p in split_paragraphs(strip_comments(open(src, encoding='utf-8').read()))]
        b = [p for p in split_paragraphs(strip_comments(open(dst, encoding='utf-8').read()))]
        issues = []
        if len(a) != len(b):
            issues.append(f'paragraph count differs: en {len(a)}, {lang} {len(b)}')
        for i, (p, q) in enumerate(zip(a, b)):
            pr = structure_problems(p, q)
            if pr:
                issues.append(f'paragraph {i + 1}: {"; ".join(pr)}\n      en: {p[:90]!r}')
        total += len(issues)
        print(f'{name}: ' + ('OK' if not issues else f'{len(issues)} issue(s)'))
        for x in issues[:30]:
            print('   ', x)
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
