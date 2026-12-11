#!/usr/bin/env python3
"""Render front/back cover images for a language and all (or selected) layouts.

Usage:  python3 scripts/make-covers.py es [us-letter iso-a5 ...]

Needs xelatex and pdftoppm. Reads lang/<lang>/covers/cover-text.tex and writes
lang/<lang>/covers/<layout>/front.jpg and back.jpg at 300 dpi in the exact page
proportions of each layout (the book includes them at full page size).
"""
import os, subprocess, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fplib import load_config  # noqa: E402

LAYOUTS = {  # paper width, height (same as latex-setup/layout/*.sty)
    'us-letter': ('8.5in', '11in'),
    'us-letter-half': ('5.5in', '8.5in'),
    'iso-a4': ('210mm', '297mm'),
    'iso-a5': ('148mm', '210mm'),
    'book-print': ('6in', '9in'),
    'mobile': ('3in', '6in'),
}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def render(lang, layout, side, tmp):
    babel = load_config(lang).get('babel', 'english') if lang != 'en' else 'english'
    babel = {'ngerman': 'german', 'naustrian': 'german', 'brazilian': 'portuguese'}.get(babel, babel)  # polyglossia names
    w, h = LAYOUTS[layout]
    name = f'cover-{layout}-{side}'
    tex = (rf'\def\coverwidth{{{w}}}\def\coverheight{{{h}}}'
           rf'\def\coverlang{{{lang}}}\def\coverbabel{{{babel}}}'
           rf'\def\coverside{{{side}}}'
           r'\input{latex-setup/covers/cover-template}')
    cmd = ['xelatex', '-interaction=nonstopmode', '-halt-on-error',
           f'-output-directory={tmp}', f'-jobname={name}', tex]
    for _ in range(2):  # remember picture needs two passes
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stdout[-3000:])
    out = os.path.join(ROOT, 'lang', lang, 'covers', layout)
    os.makedirs(out, exist_ok=True)
    subprocess.run(['pdftoppm', '-r', '300', '-jpeg', '-jpegopt', 'quality=92',
                    '-singlefile', os.path.join(tmp, name + '.pdf'),
                    os.path.join(out, side)], check=True)
    print('wrote', os.path.relpath(os.path.join(out, side + '.jpg'), ROOT))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    lang, layouts = sys.argv[1], sys.argv[2:] or list(LAYOUTS)
    tmp = tempfile.mkdtemp()
    try:
        for layout in layouts:
            for side in ('front', 'back'):
                render(lang, layout, side, tmp)
    finally:
        shutil.rmtree(tmp)


if __name__ == '__main__':
    main()
