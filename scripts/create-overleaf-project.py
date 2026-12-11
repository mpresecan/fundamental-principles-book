#!/usr/bin/env python3
"""Create a ZIP that can be uploaded to Overleaf (New Project > Upload Project).

    python scripts/create-overleaf-project.py [lang] [layout]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def main():
    lang = (sys.argv[1] if len(sys.argv) > 1 else 'en').lower()
    layout = sys.argv[2] if len(sys.argv) > 2 else None
    lang_folder = os.path.join('lang', lang)
    if not os.path.isdir(os.path.join(ROOT, lang_folder)):
        sys.exit(f"Error: the language folder '{lang_folder}' does not exist.")
    zip_name = os.path.join(ROOT, f'The Fundamental Principles {lang.upper()}.zip')
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as z:
        for folder in ('images', lang_folder, 'latex-setup'):
            for root, _, files in os.walk(os.path.join(ROOT, folder)):
                for f in files:
                    p = os.path.join(root, f)
                    z.write(p, os.path.relpath(p, ROOT))
        main_tex = open(os.path.join(ROOT, 'main.tex'), encoding='utf-8').read()
        main_tex = re.sub(r'\\def\\currentlang\{[^}]+\}', r'\\def\\currentlang{' + lang + '}', main_tex)
        if layout:
            main_tex = re.sub(r'\\def\\currentlayout\{[^}]+\}', r'\\def\\currentlayout{' + layout + '}', main_tex)
        z.writestr('main.tex', main_tex)
    print(f'Created {zip_name}')


if __name__ == '__main__':
    main()
