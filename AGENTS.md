# AGENTS.md — translating this book with a coding agent

Instructions for coding agents (Claude Code, OpenAI Codex, Cursor, Aider, Gemini CLI, …) that translate
*The Fundamental Principles* into another language. Claude Code reads this file through `CLAUDE.md`;
Codex reads `AGENTS.md` directly. People who translate by hand: see [docs/MANUAL-TRANSLATION.md](docs/MANUAL-TRANSLATION.md).

The Spanish edition (`lang/es`) was produced with exactly this workflow and is the reference example.

## The job in one paragraph

The English book lives in `lang/en/chapters/*.tex` (preface, introduction, principles-1889, principle1 … principle28,
closing). A translation is a folder `lang/<code>/` with the same files, where every chapter has **the same paragraphs
in the same order and exactly the same LaTeX macros** as the English one; only the words change.
`scripts/check-translation.py` enforces this. The agent translates each chapter in chunks of about 9 KB,
checks every chunk, assembles the chapter, checks it again, and commits it. Untranslated chapters fall back
to English, so the book compiles at every step.

## Hard rules

1. **Never edit `lang/en/`, `latex-setup/` or `main.tex` while translating.** If you find an error in the English
   source, report it instead of fixing it (fixes there change every language).
2. **Keep every macro, in the same order and the same number** per paragraph: `\principle`, `\clause`, `\sourcegroup`,
   `\source`, `\note`, `\qpar`, `\underline`, `\textit`, `\textbf`, `\&`, `~`, `\fpchapter`, `\fpepigraph`, tables
   (`\comparisonsection`, `\switchcolumn`, `\comparisonrowend`, `\prophecyrow`), `\fullpageimage`, `\landscapechart`.
   Do not add `\emph`, `\textit` or `\underline` that the English paragraph does not have.
3. **Keep blank lines exactly where they are.** A paragraph is the text between blank lines; the count must match.
   Never insert a blank line inside a paragraph and never join two paragraphs.
4. **Translate meaning, not markup.** Text inside `\underline{…}` must be the translation of the English underlined
   words. If the target language reorders the sentence, move the underline with the words. If one English underline
   would become two pieces (or two would become one), rephrase until the count matches.
5. **Never invent quotations.** Bible verses come from the published Bible named in `lang/<code>/config.yaml`
   (`bible_verse_translation`), quoted from your knowledge of that text. Ellen White and pioneer quotations are
   translated faithfully from the English; do not "improve" or shorten them.
6. **Do not touch other languages.** Another agent or person may be working on `lang/<other>` at the same time.
7. **One commit per chapter**, after it passes the check (see below). Pull/rebase before pushing.

## Setting up a new language

```bash
python scripts/create-language.py <code> <Language> <babel-name> "<Bible version>"
# e.g.  python scripts/create-language.py pt Portuguese portuguese "Almeida Revista e Corrigida (ARC)"
```

This creates `lang/<code>/` with `config.yaml`, `content.tex`, `frontmatter/` and `covers/` copied from English. Then:

1. **`config.yaml`** — check `babel` (a babel language name; `pdflatex` must have it) and `bible_verse_translation`.
   Fill `translation_mapping` with fixed terms. Start from `lang/es/config.yaml`: the same English keys, your language's
   values. If the Forgotten Pillar book exists in your language
   ([forgotten-pillar/the-forgotten-pillar-book](https://github.com/forgotten-pillar/the-forgotten-pillar-book), `lang/<code>/`),
   reuse its mappings and wording — the two books share many quotations and terms.
2. **`frontmatter/general.tex`** — book title, subtitle, labels printed by the macros (“Fundamental Principle”,
   “NOTE:”, “Table of Contents”, group labels) and the `\usepackage[…]{babel}` line (Spanish loads `greek,spanish`; the
   `greek` option is needed for the Greek words in Principles 2, 23 and 26). Translate the other front-matter files
   (`acknowledgments.tex`, `copyrightpage.tex`, `epigraph.tex`, `tocpage.tex`) keeping their macros.
   Keep the copyright notice's legal meaning intact.
3. **`content.tex`** — only the `%` comments after `\inputchapter{…}` are translatable; leave the commands.
4. **`covers/cover-text.tex`** — copy `lang/es/covers/cover-text.tex`, translate the strings, then render the covers
   (see [Covers](#covers)).
5. Write a short **style sheet** at the top of `config.yaml` as YAML comments (see `lang/es/config.yaml`): Bible version,
   how Ellen White's name is written, what is translated in source lines, date format, quotation marks. Every later
   chapter must follow it; it is how a second agent continues your work consistently.

## Translating a chapter

Work in this order: `introduction`, `principles-1889`, `preface`, `principle1` … `principle28`, `closing`
(the order in `lang/en/content.tex` is also fine). For each chapter:

```bash
python scripts/agent-chunks.py split    <code> principle7    # writes work/<code>/principle7.NN.en.tex
#   translate each work/<code>/principle7.NN.en.tex into work/<code>/principle7.NN.<code>.tex
python scripts/agent-chunks.py check    <code> principle7    # after every chunk; must report 0 problems
python scripts/agent-chunks.py assemble <code> principle7    # writes lang/<code>/chapters/principle7.tex and checks it
git add lang/<code>/chapters/principle7.tex
git commit -m "<Language>: Fundamental Principle 7"
```

- Read the whole English chunk before writing; write the translated chunk as a complete new file.
- Run `check` after **each** chunk and fix problems immediately — the message names the paragraph and the macro.
- `python scripts/agent-chunks.py status <code>` shows what is done, in progress, or untouched; use it to resume
  after a break or a context reset. `work/` is git-ignored scratch space.
- A chunk may begin with a `\source{…}` that belongs to the last quotation of the previous chunk. That is normal;
  translate it in place.

### What to translate and what to keep

| Element | Rule |
|---|---|
| `\principle{n}{short title}{statement}` | Translate the short title. For the 1889 statement use an existing published translation of the 1889 *Fundamental Principles* in your language if one exists (Spanish took it from the Forgotten Pillar's `lang/es/suggestions/appendix.txt`); otherwise translate it and keep it identical everywhere it appears. |
| `\clause{…}` | The clause repeats words of the statement — use the same wording as your statement. Bracketed insertions like `[That … is]` stay bracketed. |
| `\sourcegroup{…}` | Use the labels fixed in `config.yaml` (Spanish: Versículos bíblicos / Elena G. de White / Primeros adventistas / Conclusión). |
| Bible verses | The configured Bible version, with that Bible's book names and abbreviations (Spanish: “Romanos 3:23”, “Apoc. 14:12”). Brackets inside verses (`[the angel]`) are the compilers' insertions: translate them, keep the brackets. |
| Ellen White and pioneer quotations | Translate faithfully. Keep `\underline` on the same words. Keep `\qpar` breaks. |
| `\source{…}` | Translate the words (par. → your abbreviation, “brackets added”, “Bible verses brought into text from footnote”, month names, “No.”, “Book”), **keep publication titles in English inside `\textit{…}`** (the reader must be able to find them on egwwritings.org). Keep page and paragraph numbers. |
| Author names | Use the established form in your language for Ellen White if there is one (Spanish: *Elena G. de White*); keep other names as written. |
| Dates, BC/AD | Your language's normal format (Spanish: “15 de diciembre de 1885”, “457 a. C.”). |
| Quotation marks | Keep the English curly quotes unless `fix_quotation_marks` / your style sheet says otherwise. Keep nested ‘…’ inside “…”. |
| Numbers that appear alone mid-text (e.g. ` 26 `) | Leftover page numbers from the source PDF. Keep them where they are; do not translate or remove. |
| `~` (non-breaking space), `\&` | Keep the same count; put each `~` between the corresponding translated words. |
| Image and chart commands | Copy unchanged. |

### Fixing check failures

- **`\underline` count differs** — you merged two underlined phrases or split one. Re-cut the sentence so each English
  underline has exactly one translated counterpart, even if the result is slightly less smooth.
- **`\textit` count differs** — usually an italic word you added (a foreign word, a title) or one you dropped. Use
  quotation marks instead of extra italics; restore dropped ones.
- **paragraph count differs** — a blank line was added or removed, often around `\source{…}` lines or inside `\note{…}`.
- **braces unbalanced** — a `}` was lost when a macro argument was reordered.

Never "fix" a failure by changing the English chunk; regenerate it with `split` if you edited it by accident.

## Checking and building the whole book

```bash
python scripts/check-translation.py <code>      # every chapter: "OK" or the exact paragraphs to fix
# compile without editing main.tex:
sed -e 's/\\def\\currentlang{en}/\\def\\currentlang{<code>}/' \
    -e 's/\\def\\currentlayout{us-letter}/\\def\\currentlayout{iso-a5}/' main.tex > book-<code>.tex
pdflatex -interaction=nonstopmode book-<code>.tex && pdflatex -interaction=nonstopmode book-<code>.tex
rm book-<code>.*   # after copying the PDF somewhere
```

Layouts: `book-print`, `iso-a4`, `iso-a5`, `mobile`, `us-letter`, `us-letter-half`. Before calling a translation
finished: `check-translation.py` reports OK for every chapter, the book compiles, and you have opened a few pages
(a principle title page, a page with a comparison table in Principle 10, the closing chapter) to look at them.

## Covers

```bash
python scripts/make-covers.py <code>            # needs xelatex and pdftoppm
```

Renders `lang/<code>/covers/<layout>/front.jpg` and `back.jpg` for every layout from
`lang/<code>/covers/cover-text.tex` (title, subtitle, tagline, back-cover quotation). The back-cover text is
sized automatically to fill the frame. Look at the generated images: a long title may need a shorter line break.

## Running it with an agent harness

**Claude Code** (in the repository root):

```
claude
> Translate the book into Portuguese following AGENTS.md. Use language code pt and the
  Almeida Revista e Corrigida for Bible verses. Set up the language first, then translate
  chapter by chapter, committing each chapter. Stop and ask me before pushing.
```

**OpenAI Codex CLI**:

```
codex "Follow AGENTS.md: continue the Portuguese (pt) translation. Run
       python scripts/agent-chunks.py status pt, finish the chapter in progress, then
       translate the next three chapters, one commit each."
```

Tips:

- The English chapters are about 2.2 MB of LaTeX (~270 chunks). It will not fit in one context window: let the agent work
  chapter by chapter and commit as it goes. After a context reset, `agent-chunks.py status` and `git log` tell it where
  to continue.
- Give the agent the decisions up front (language code, Bible version, how to write Ellen White's name, whether to reuse
  Forgotten Pillar wording). These are the things that are expensive to change after 30 chapters.
- Parallel work: run one agent per language, or split chapters between agents on separate branches
  (`translate/<code>-part1`, …) and merge; two agents must never write the same chapter.
- Use the strongest model you have for translation; quality of the theological vocabulary matters more than speed.
- Commit messages: `<Language>: Fundamental Principle N`, `<Language>: Preface`, `<Language>: Closing Thoughts`.

## Alternative: API script (no agent)

`scripts/translation-all.py <code>` translates all chapters through the Anthropic API in batches and validates the
same structure rules (see README). It is unattended and cheaper to supervise, but it cannot reason about a failing
paragraph the way an agent can; failed paragraphs are left as `% TODO` with the English beside them. An agent can
finish those: `grep -rn "% TODO" lang/<code>/chapters`.

## Copyright

The book is © Judgment Hour Ministries (see `lang/en/frontmatter/copyrightpage.tex`). Translations may be prepared with
this repository, but publish them only with the copyright owner's permission.
