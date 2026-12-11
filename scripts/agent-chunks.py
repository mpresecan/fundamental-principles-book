#!/usr/bin/env python3
"""Chunk helper for translating chapters with a coding agent (Claude Code, Codex, ...).

The agent translates a chapter piece by piece instead of rewriting a 60 KB file in one go:

    python scripts/agent-chunks.py split    <lang> <chapter>   # English -> work/<lang>/<chapter>.NN.en.tex
    python scripts/agent-chunks.py check    <lang> <chapter>   # compare every NN.<lang>.tex with NN.en.tex
    python scripts/agent-chunks.py assemble <lang> <chapter>   # join the chunks into lang/<lang>/chapters/<chapter>.tex
    python scripts/agent-chunks.py status   <lang>             # which chapters are done, in progress, untouched

<chapter> is the file name without .tex (preface, principle7, closing ...).
Chunks end on paragraph boundaries (blank lines), about CHUNK_CHARS characters each (default 9000).
`check` reports paragraph-count and macro differences per chunk, so a mistake is found in a 9 KB file,
not in the whole chapter. `assemble` refuses to run while a chunk is missing or fails the check,
and runs scripts/check-translation.py on the result. work/ is git-ignored.
"""
import glob
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fplib import ROOT, chapter_files, split_paragraphs, structure_problems  # noqa: E402

LIMIT = int(os.environ.get('CHUNK_CHARS', '9000'))


def workdir(lang):
    d = os.path.join(ROOT, 'work', lang)
    os.makedirs(d, exist_ok=True)
    return d


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def strip_comments(text):
    return '\n'.join(l for l in text.splitlines() if not l.lstrip().startswith('%'))


def split(lang, name):
    paras = split_paragraphs(read(os.path.join(ROOT, 'lang', 'en', 'chapters', name + '.tex')))
    chunks, size = [[]], 0
    for p in paras:
        if size + len(p) > LIMIT and chunks[-1]:
            chunks.append([])
            size = 0
        chunks[-1].append(p)
        size += len(p)
    d = workdir(lang)
    for old in glob.glob(os.path.join(d, f'{name}.[0-9][0-9].en.tex')):
        os.remove(old)
    for k, c in enumerate(chunks, 1):
        with open(os.path.join(d, f'{name}.{k:02d}.en.tex'), 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(c) + '\n')
    print(f'{name}: {len(paras)} paragraphs -> {len(chunks)} chunks in work/{lang}/')
    for k in range(1, len(chunks) + 1):
        print(f'  translate work/{lang}/{name}.{k:02d}.en.tex -> work/{lang}/{name}.{k:02d}.{lang}.tex')


def chunk_pairs(lang, name):
    d = workdir(lang)
    en = sorted(glob.glob(os.path.join(d, f'{name}.[0-9][0-9].en.tex')))
    if not en:
        sys.exit(f'no chunks for {name}; run: python scripts/agent-chunks.py split {lang} {name}')
    return [(e, e[:-len('.en.tex')] + f'.{lang}.tex') for e in en]


def check(lang, name, quiet=False):
    missing, bad = [], 0
    for en, tr in chunk_pairs(lang, name):
        if not os.path.exists(tr):
            missing.append(os.path.basename(tr))
            continue
        a = split_paragraphs(strip_comments(read(en)))
        b = split_paragraphs(strip_comments(read(tr)))
        msgs = []
        if len(a) != len(b):
            msgs.append(f'paragraph count differs: en {len(a)}, {lang} {len(b)}')
        for i, (p, q) in enumerate(zip(a, b)):
            pr = structure_problems(p, q)
            if pr:
                msgs.append(f'paragraph {i + 1}: {"; ".join(pr)}\n      en: {p[:90]!r}')
        if msgs:
            bad += 1
            print(os.path.basename(tr))
            for m in msgs[:15]:
                print('   ', m)
    if missing and not quiet:
        print('not translated yet:', ', '.join(missing))
    print(f'{name}: {bad} chunk(s) with problems, {len(missing)} missing')
    return bad == 0 and not missing


def assemble(lang, name):
    if not check(lang, name):
        sys.exit('fix the chunks above first')
    body = '\n\n'.join(read(tr).strip('\n') for _, tr in chunk_pairs(lang, name)) + '\n'
    dst = os.path.join(ROOT, 'lang', lang, 'chapters', name + '.tex')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'w', encoding='utf-8') as f:
        f.write(body)
    print('wrote', os.path.relpath(dst, ROOT))
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'check-translation.py'), lang, name + '.tex'])
    sys.exit(r.returncode)


def status(lang):
    d = os.path.join(ROOT, 'work', lang)
    for f in chapter_files():
        name = f[:-4]
        done = os.path.exists(os.path.join(ROOT, 'lang', lang, 'chapters', f))
        en = glob.glob(os.path.join(d, f'{name}.[0-9][0-9].en.tex'))
        tr = glob.glob(os.path.join(d, f'{name}.[0-9][0-9].{lang}.tex'))
        state = 'done' if done else (f'in progress ({len(tr)}/{len(en)} chunks)' if en else 'not started')
        print(f'{name:18} {state}')


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ('split', 'check', 'assemble', 'status'):
        sys.exit(__doc__)
    cmd, lang = sys.argv[1], sys.argv[2]
    if cmd == 'status':
        return status(lang)
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    name = sys.argv[3].removesuffix('.tex')
    {'split': split, 'check': check, 'assemble': assemble}[cmd](lang, name)


if __name__ == '__main__':
    main()
