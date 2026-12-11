#!/usr/bin/env python3
"""Translate every chapter (in book order) that does not exist yet in lang/<lang>/chapters.

    python scripts/translation-all.py <lang> [overwrite] [--keep-original] [--model MODEL] [--only principle1.tex ...]
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fplib import ROOT, chapter_files, load_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('lang')
    ap.add_argument('overwrite', nargs='?', choices=['overwrite'])
    ap.add_argument('--keep-original', action='store_true')
    ap.add_argument('--model')
    ap.add_argument('--only', nargs='*', help='translate only these chapter files')
    args = ap.parse_args()
    load_config(args.lang)

    files = args.only or chapter_files()
    script = os.path.join(ROOT, 'scripts', 'translation.py')
    for name in files:
        dst = os.path.join(ROOT, 'lang', args.lang, 'chapters', name)
        if os.path.exists(dst) and not args.overwrite:
            print(f'skip {name} (exists)')
            continue
        cmd = [sys.executable, script, args.lang, name]
        if args.overwrite:
            cmd.append('overwrite')
        if args.keep_original:
            cmd.append('--keep-original')
        if args.model:
            cmd += ['--model', args.model]
        print('==>', ' '.join(cmd[1:]))
        r = subprocess.run(cmd)
        if r.returncode != 0:
            sys.exit(f'translation of {name} failed')
    print('Done. Check the result with: python scripts/check-translation.py ' + args.lang)


if __name__ == '__main__':
    main()
