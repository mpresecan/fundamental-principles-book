#!/usr/bin/env python3
"""Create the folder for a new language from the English one.

    python scripts/create-language.py <lang-code> "<Language name>" <babel-name> ["<Bible translation>"]

Example:
    python scripts/create-language.py hr Croatian croatian "Šarić"

Creates lang/<code>/ with config.yaml, frontmatter (copied from English, babel language set),
content.tex (untranslated chapters fall back to English) and covers (copied from English -- replace them with
translated covers). The front matter strings (title, labels, copyright text) still need translating:
run scripts/translate-frontmatter.py <code> or edit lang/<code>/frontmatter/*.tex by hand.
"""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fplib import ROOT  # noqa: E402


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    code, name, babel = sys.argv[1], sys.argv[2], sys.argv[3]
    bible = sys.argv[4] if len(sys.argv) > 4 else 'the standard Protestant Bible translation in ' + name
    en = os.path.join(ROOT, 'lang', 'en')
    dst = os.path.join(ROOT, 'lang', code)
    if os.path.exists(dst):
        sys.exit(f'{dst} already exists')
    os.makedirs(os.path.join(dst, 'chapters'))
    shutil.copytree(os.path.join(en, 'frontmatter'), os.path.join(dst, 'frontmatter'))
    shutil.copytree(os.path.join(en, 'covers'), os.path.join(dst, 'covers'))

    # content.tex uses \\currentlang and \\inputchapter (falls back to English for untranslated chapters)
    shutil.copy(os.path.join(en, 'content.tex'), os.path.join(dst, 'content.tex'))

    gpath = os.path.join(dst, 'frontmatter', 'general.tex')
    g = open(gpath, encoding='utf-8').read()
    g = re.sub(r'\\usepackage\[greek,english\]\{babel\}', r'\\usepackage[greek,' + babel + ']{babel}', g)
    open(gpath, 'w', encoding='utf-8').write(g)

    cfg = open(os.path.join(en, 'config.yaml'), encoding='utf-8').read()
    cfg = re.sub(r'^language: .*$', f'language: "{name}"', cfg, flags=re.M)
    cfg = re.sub(r'^babel: .*$', f'babel: "{babel}"', cfg, flags=re.M)
    cfg = re.sub(r'^bible_verse_translation: .*$', f'bible_verse_translation: "{bible}"', cfg, flags=re.M)
    open(os.path.join(dst, 'config.yaml'), 'w', encoding='utf-8').write(cfg)

    print(f'Created {dst}.')
    print(f'1. Fill in translation_mapping in lang/{code}/config.yaml (fixed terms).')
    print(f'2. python scripts/translate-frontmatter.py {code}')
    print(f'3. python scripts/translation-all.py {code}')
    print(f'4. python scripts/check-translation.py {code}')
    print(f'5. Set \\def\\currentlang{{{code}}} in main.tex and compile.')


if __name__ == '__main__':
    main()
