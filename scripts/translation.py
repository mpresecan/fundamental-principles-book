#!/usr/bin/env python3
"""Translate one chapter of the book with Claude.

    python scripts/translation.py <lang> <chapter.tex> [overwrite] [--keep-original] [--model MODEL]

Reads lang/en/chapters/<chapter.tex> and writes lang/<lang>/chapters/<chapter.tex>.
Paragraphs are sent in batches; every translated paragraph is checked to contain exactly the
same LaTeX macros and balanced braces as the English one, and is retried alone if it does not.
"""
import argparse
import os
import re
import sys
import time

from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fplib import (ROOT, BOOK_MACROS, die, load_config, split_paragraphs, is_structural,  # noqa: E402
                   structure_problems, fix_quotation_marks)

load_dotenv(os.path.join(ROOT, '.env'))

DEFAULT_MODEL = os.environ.get('CLAUDE_MODEL', 'claude-opus-5-5')
BATCH_SIZE = 12
MAX_RETRIES = 3


def system_prompt(cfg):
    language = cfg['language']
    mapping = '\n'.join(f'   - "{s}" → "{t}"' for s, t in (cfg.get('translation_mapping') or {}).items() if t)
    macros = ' '.join(BOOK_MACROS)
    return f"""You are a specialized translator of a Seventh-day Adventist resource book, "The Fundamental Principles", from English into {language}.
The book is written in LaTeX. Output only the translated text, without any comments or introductions.

Rules:
1. LaTeX must be preserved exactly. Every macro of the English paragraph must appear in the translation the same number of times, with balanced braces: {macros}
   - Translate the text inside the arguments (headings, quotations, notes, table cells), never the macro names, environment names or file paths (images/..., lang/...).
   - Keep \\underline{{}} around the {language} words that correspond to the underlined English words; underlining marks the compilers' emphasis.
   - \\qpar marks a new paragraph inside one quotation; keep it where it is.
2. Quotations:
   - Bible verses: use the wording of the "{cfg['bible_verse_translation']}" Bible. Keep the reference after the verse (translate book names into {language}).
   - Ellen White and the early Adventist pioneers: translate faithfully and completely, keeping square brackets, ellipses (...., ...) and quotation marks.
   - Quotations under \\sourcegroup{{Ellen White}} or with an Ellen White \\source{{}} are written by a woman: use feminine grammatical forms for her first person (e.g. "I was shown" in a gendered language). Pioneers' quotations use masculine forms unless the author is a woman.
   - Keep the typographic quotation marks of the target language.
3. References in \\source{{}}: keep author names and the titles of publications as in English (they identify the original sources); translate only the descriptive words such as "Vol.", "p.", "pp.", "par.", "No.", "brackets added", "brackets original", "Bible verse brought into text from footnote", month names.
4. Use these terms consistently:
{mapping if mapping else '   (none configured)'}
5. Do not add, drop or merge paragraphs."""


def call_claude(client, model, system, prompt, max_tokens=16000):
    for attempt in range(5):
        try:
            msg = client.messages.create(model=model, max_tokens=max_tokens, temperature=0, system=system,
                                         messages=[{'role': 'user', 'content': prompt}])
            return ''.join(b.text for b in msg.content if getattr(b, 'type', '') == 'text')
        except Exception as e:  # rate limits, overload
            wait = 10 * (attempt + 1)
            print(f'  API error ({e}); retrying in {wait}s')
            time.sleep(wait)
    die('the API kept failing')


def translate_batch(client, model, system, paragraphs, language):
    blocks = '\n'.join(f'<p id="{i + 1}">\n{p}\n</p>' for i, p in enumerate(paragraphs))
    prompt = (f'Translate each of the following {len(paragraphs)} LaTeX paragraphs into {language}. '
              f'Return exactly {len(paragraphs)} paragraphs, each wrapped in the same <p id="N"> tags as the input.\n\n{blocks}')
    out = call_claude(client, model, system, prompt)
    found = dict((int(i), t.strip('\n')) for i, t in re.findall(r'<p id="(\d+)">\n?(.*?)\n?</p>', out, flags=re.S))
    return [found.get(i + 1) for i in range(len(paragraphs))]


def translate_paragraphs(client, model, system, paragraphs, language):
    result = [None] * len(paragraphs)
    todo = [i for i, p in enumerate(paragraphs) if not is_structural(p)]
    for i, p in enumerate(paragraphs):
        if is_structural(p):
            result[i] = p
    for start in range(0, len(todo), BATCH_SIZE):
        idx = todo[start:start + BATCH_SIZE]
        print(f'  paragraphs {idx[0] + 1}-{idx[-1] + 1} of {len(paragraphs)}')
        out = translate_batch(client, model, system, [paragraphs[i] for i in idx], language)
        for i, t in zip(idx, out):
            result[i] = t
    # verify and retry single paragraphs that lost or gained LaTeX structure
    for i, p in enumerate(paragraphs):
        for attempt in range(MAX_RETRIES):
            t = result[i]
            problems = ['missing translation'] if t is None else structure_problems(p, t)
            if not problems:
                break
            print(f'  paragraph {i + 1}: {"; ".join(problems)} -> retry {attempt + 1}')
            result[i] = translate_batch(client, model, system, [p], language)[0]
        else:
            t = result[i]
            problems = ['missing translation'] if t is None else structure_problems(p, t)
            if problems:
                print(f'  WARNING paragraph {i + 1} still has problems ({"; ".join(problems)}); kept English text in a comment')
                result[i] = '% TODO: translation check failed -- ' + '; '.join(problems) + '\n' + \
                    '\n'.join('% ' + l for l in p.splitlines()) + ('\n' + t if t else '\n' + p)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('lang')
    ap.add_argument('chapter', help='file in lang/en/chapters (principle1.tex) or a path below lang/en (frontmatter/epigraph.tex)')
    ap.add_argument('overwrite', nargs='?', choices=['overwrite'])
    ap.add_argument('--keep-original', action='store_true', help='write each English paragraph as a LaTeX comment above its translation')
    ap.add_argument('--model', default=DEFAULT_MODEL)
    args = ap.parse_args()

    # 'principle1.tex' -> lang/en/chapters/principle1.tex; 'frontmatter/epigraph.tex' -> lang/en/frontmatter/epigraph.tex
    rel = args.chapter if '/' in args.chapter else os.path.join('chapters', args.chapter)
    src = os.path.join(ROOT, 'lang', 'en', rel)
    if not os.path.exists(src):
        die(f"chapter file '{src}' does not exist.")
    cfg = load_config(args.lang)
    dst = os.path.join(ROOT, 'lang', args.lang, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and not args.overwrite:
        die(f"'{dst}' already exists. Add 'overwrite' to replace it.")

    api_key = os.environ.get('CLAUDE_API_KEY') or os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        die('CLAUDE_API_KEY (or ANTHROPIC_API_KEY) is not set in .env')
    from anthropic import Anthropic
    client = Anthropic(api_key=api_key)

    paragraphs = split_paragraphs(open(src, encoding='utf-8').read())
    print(f"Translating {args.chapter} into {cfg['language']} with {args.model} ({len(paragraphs)} paragraphs)")
    translated = translate_paragraphs(client, args.model, system_prompt(cfg), paragraphs, cfg['language'])

    out = []
    for p, t in zip(paragraphs, translated):
        t = fix_quotation_marks(t) if cfg.get('fix_quotation_marks', True) else t
        if args.keep_original and not is_structural(p):
            out.append('\n'.join('% ' + l for l in p.splitlines()) + '\n' + t)
        else:
            out.append(t)
    with open(dst, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(out) + '\n')
    print(f'Written {dst}')


if __name__ == '__main__':
    main()
