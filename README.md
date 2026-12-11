# The Fundamental Principles — LaTeX edition

LaTeX source of *The Fundamental Principles* — “the foundation principles that have made us what we are—Seventh-day Adventists”, compiled by Natalia McCaffrey (Judgment Hour Ministries, 2025). The 28 Fundamental Principles of 1889 are broken into their phrases, and each phrase is supported by Bible verses, Ellen White and early Adventist statements.

The project follows the structure of [the-forgotten-pillar-book](https://github.com/forgotten-pillar/the-forgotten-pillar-book): one `main.tex`, interchangeable page layouts, and one folder per language, so the whole book can be translated with AI and compiled in any language.

> Copyright © 2025 Judgment Hour Ministries. All rights reserved — see `lang/en/frontmatter/copyrightpage.tex`. Publish translations only with the copyright owner's permission.

## Build

```bash
latexmk -pdf main.tex
```

Change language and layout at the top of `main.tex`:

```latex
\def\currentlang{en}          % language folder in lang/
\def\currentlayout{us-letter} % book-print, iso-a4, iso-a5, mobile, us-letter, us-letter-half
```

Requires a full TeX Live (pdfLaTeX) with `ebgaramond`, `cinzel`, `paracol`, `ulem`, `qrcode`, `tex4ebook` and the babel language of the translation. EPUB: see `epub/instruction.md`.

## Project structure

```
main.tex                      language + layout switch
latex-setup/
  styles/options.sty          typography, headers, TOC, chapter/section style
  styles/fundamentalprinciples.sty   the book's semantic macros (see below)
  layout/*.sty                page sizes
  covers/                     front cover, title page, back cover
lang/en/
  config.yaml                 settings for the translation scripts
  content.tex                 order of the book
  frontmatter/                general.tex (title, labels, babel), acknowledgments, copyright, epigraph, TOC
  chapters/                   preface, introduction, principles-1889, principle1 … principle28, closing
  covers/<layout>/            front.jpg, back.jpg
images/
  facsimile/                  the 1889 Year Book pages
  figures/                    tabernacle, Ten Commandments, American Costume, title globe
  charts/                     2300-day prophecy and prophecy timeline (vector PDF)
scripts/                      AI translation and helper scripts
  agent-chunks.py             split / check / assemble chapters for coding agents
  check-translation.py        compares a translation's LaTeX structure with English
  make-covers.py              renders the covers of a language for every layout
AGENTS.md, CLAUDE.md          instructions for coding agents
docs/MANUAL-TRANSLATION.md    guide for human translators and proofreaders
tools/pdf-conversion/         the scripts that converted the print PDF into these LaTeX files
```

## Markup

Chapters contain only text and a small set of semantic macros, so they translate cleanly:

| Macro | Meaning |
|---|---|
| `\principle{n}{short title}{1889 wording}` | title page of a Fundamental Principle |
| `\clause{…}` | a phrase of the principle (section heading, in the TOC) |
| `\sourcegroup{Bible Verses}` | group label: Bible Verses / Ellen White / Early Adventists / Conclusion |
| `\source{…}` | reference line under a quotation (`– Author, Title, p., par.`) |
| `\qpar` | new paragraph inside the same quotation |
| `\underline{…}` | compilers' emphasis in a quotation |
| `\note{…}` | publishers' note (printed with `NOTE:`) |
| `\yearbooknote{…}` | note printed with the 1889 Year Book |
| `\subclause{…}`, `\fpchapter{…}`, `\introsection{…}`, `\signature{…}`, `\fpepigraph{…}{…}` | headings and special lines |
| `comparisontable`, `\comparisonsection`, `\switchcolumn`, `\comparisonrowend` | two-column priesthood/sanctuary tables |
| `prophecytable`, `\prophecysection`, `\prophecyrow{}{}{}{}` | Prophecy & Fulfillment table (Principle 7) |

Labels printed by the macros (“Fundamental Principle”, “NOTE:”, “Table of Contents”) live in `lang/<lang>/frontmatter/general.tex`.

## Translating

Three ways to translate the book — all produce the same `lang/<code>/` folder and are checked by `scripts/check-translation.py`:

| Route | For | Guide |
|---|---|---|
| **Coding agent** (Claude Code, OpenAI Codex, Cursor, …) | best quality; the agent translates chapter by chapter, fixes check failures itself and commits each chapter | [AGENTS.md](AGENTS.md) |
| **API script** | unattended bulk translation with your own API key | [below](#translating-with-ai) |
| **By hand** | translators and proofreaders, in an editor or on Overleaf | [docs/MANUAL-TRANSLATION.md](docs/MANUAL-TRANSLATION.md) |

Agent quick start, from the repository root (Claude Code picks up `CLAUDE.md` → `AGENTS.md`, Codex reads `AGENTS.md`):

```bash
claude "Translate the book into Portuguese (code pt, Bible: Almeida Revista e Corrigida) following AGENTS.md."
codex  "Follow AGENTS.md and continue the pt translation."
```

Translations in this repository: Spanish (`es`, complete, not yet proofread by a native speaker), German (`de`, in progress).
Proofreading and new languages are welcome as pull requests.

## Translating with AI

Put your API key in `.env`:

```
CLAUDE_API_KEY=sk-ant-...
# optional: CLAUDE_MODEL=claude-opus-5-5
```

Install: `pip install anthropic pyyaml python-dotenv`

```bash
# 1. create the language folder (copies front matter, covers, config)
python scripts/create-language.py hr Croatian croatian "Šarić"

# 2. fill in fixed terms in lang/hr/config.yaml (translation_mapping), then
python scripts/translate-frontmatter.py hr

# 3. translate all chapters (or one: python scripts/translation.py hr principle1.tex)
python scripts/translation-all.py hr            # add --keep-original to keep English as comments

# 4. check LaTeX structure against English before compiling
python scripts/check-translation.py hr

# 5. set \def\currentlang{hr} in main.tex and compile
```

How the translation works:

- Chapters are split on blank lines and sent in numbered batches; Bible verses use the version set in `bible_verse_translation`.
- Each translated paragraph must contain exactly the same macros and balanced braces as the English one; otherwise it is retried alone. Paragraphs that still fail are marked `% TODO` with the English text beside them.
- Untranslated chapters fall back to English (`\inputchapter`), so a partly translated book still compiles.
- `scripts/fix-quotations.py` and `scripts/fix-quotations-back.py` adjust quotation marks; set `fix_quotation_marks: false` in config for languages that use „ “ or « ».
- `create-overleaf-project.py <lang> [layout]` builds a ZIP for Overleaf.

Not translatable as text: the facsimile pages of the 1889 Year Book, the two charts and the Ten Commandments images (they are pictures). Replace the files in `images/` if translated versions exist.

## Regenerating from the PDF

`tools/pdf-conversion/` holds the converter (PyMuPDF) that produced `lang/en/chapters` from the InDesign PDF: it reads fonts, colours and the drawn underlines, rebuilds paragraphs across pages and tables, and writes the macros above.

```bash
mkdir work && FP_PDF=book.pdf FP_WORK=work python tools/pdf-conversion/extract.py
FP_PDF=book.pdf FP_WORK=work python tools/pdf-conversion/writer.py
FP_WORK=work python tools/pdf-conversion/verify.py   # word-level comparison PDF vs LaTeX
```

## Covers

Covers are rendered per language and layout from `latex-setup/covers/cover-template.tex`
(leather texture, emblem and fonts in `latex-setup/covers/art/`) and the strings in
`lang/<lang>/covers/cover-text.tex`:

    python3 scripts/make-covers.py es            # all layouts
    python3 scripts/make-covers.py es mobile     # one layout

This writes `lang/<lang>/covers/<layout>/front.jpg` and `back.jpg` at 300 dpi in each layout's exact proportions.
