#!/usr/bin/env python3
"""Translate the front matter of a language created with create-language.py.

    python scripts/translate-frontmatter.py <lang> [--model MODEL]

Translates lang/en/frontmatter/{general,acknowledgments,copyrightpage,epigraph}.tex into
lang/<lang>/frontmatter/ (overwriting the English copies). In general.tex only the text values
(title, subtitle, labels such as "Fundamental Principle" and "NOTE:") are translated.
"""
import os
import subprocess
import sys

FILES = ['general.tex', 'acknowledgments.tex', 'copyrightpage.tex', 'epigraph.tex']


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    lang = sys.argv[1]
    extra = sys.argv[2:]
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'translation.py')
    for f in FILES:
        r = subprocess.run([sys.executable, script, lang, 'frontmatter/' + f, 'overwrite'] + extra)
        if r.returncode:
            sys.exit(f'failed on {f}')
    print('Review lang/%s/frontmatter/general.tex: macro names, babel options and the ISBN must stay unchanged.' % lang)


if __name__ == '__main__':
    main()
