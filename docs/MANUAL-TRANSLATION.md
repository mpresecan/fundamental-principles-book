# Translating or proofreading by hand

This guide is for people who translate, revise or proofread the book themselves, in a text editor or on Overleaf.
To let an AI agent (Claude Code, Codex, …) do the translation, see [AGENTS.md](../AGENTS.md).
The API script route is described in the [README](../README.md#translating-with-ai).

You do not need to know LaTeX. You only need to recognise a handful of commands and leave them in place.

## 1. Get the files

- **With Git:** clone the repository, create a branch (`translate/<language>`), and edit `lang/<code>/`.
- **Without Git:** download the repository as a ZIP from GitHub, or ask for an Overleaf project:
  `python scripts/create-overleaf-project.py <code> iso-a5` builds a ZIP that you upload to overleaf.com
  (New Project → Upload Project). Overleaf compiles the PDF in the browser.

If your language does not exist yet, create it once (or ask a maintainer to):

```bash
python scripts/create-language.py <code> <Language> <babel-name> "<Bible version>"
```

Then fill in `lang/<code>/frontmatter/general.tex` (title, labels) and the term list in `lang/<code>/config.yaml`.
Write your decisions at the top of `config.yaml` as `#` comments — Bible version, how to write Ellen White's name,
date format. See `lang/es/config.yaml` for an example.

## 2. What a chapter file looks like

Each chapter is one file, `lang/<code>/chapters/principle7.tex` and so on. Open the English file
`lang/en/chapters/principle7.tex` side by side with yours. A typical piece:

```latex
\clause{That the Spirit of God was promised to manifest itself in the church}

\sourcegroup{Bible Verses}

“Wherefore I will not be negligent to put you always in remembrance...” 2 Peter 1:12, 13

\sourcegroup{Ellen White}

“\underline{The truth for this time} is broad in its outlines...”
\qpar “Every soul that has accepted...”

\source{\textit{The Review and Herald}, July 29, 1890, par. 4}
```

**Translate** the text between the commands. **Keep** the commands themselves:

| You see | What it is | What you do |
|---|---|---|
| `\clause{…}`, `\principle{…}{…}{…}` | headings | translate the text inside the braces |
| `\sourcegroup{Bible Verses}` | small heading | use your language's fixed label |
| `\underline{…}` | the compilers' emphasis | keep it on the same words of your sentence |
| `\textit{…}` | italics (book titles) | keep; book titles stay in English |
| `\qpar` | new paragraph inside one quotation | keep at the same place |
| `\source{…}` | reference line | translate “par.”, months, “brackets added”; keep titles and numbers |
| `\note{…}` | publishers' note | translate the text inside |
| `~`, `\&` | non-breaking space, ampersand | keep |
| `%` at the start of a line | a comment, not printed | ignore |
| a number standing alone mid-sentence (` 26 `) | a page number left over from the print PDF | leave it |

Three rules matter more than anything else:

1. **Do not add or remove blank lines.** Each paragraph of the English file is one paragraph in yours.
2. **Every `{` needs its `}`.** If you rearrange a sentence, move the whole `\underline{…}` with its braces.
3. **Do not add formatting** (no extra italics or underlines). Use quotation marks instead.

## 3. Bible verses and quotations

- Bible verses: copy them from the Bible version named in `config.yaml`, not from your own translation.
  Brackets inside a verse, like `[the angel]`, are the compilers' additions — translate them and keep the brackets.
- Ellen White and pioneer quotations: translate faithfully; do not shorten or modernise them. If an official translation
  of a passage exists in your language (for example on egwwritings.org), you may use it, as long as the underlined part
  still matches the English underline.
- The 1889 statements of the principles: use an existing published translation if there is one, and use exactly the
  same wording in the principle's title page and in its `\clause` headings.

## 4. Check your work

If you can run Python:

```bash
python scripts/check-translation.py <code>               # all chapters
python scripts/check-translation.py <code> principle7.tex  # one chapter
```

It prints `OK`, or the paragraph number and what differs (for example “\underline: en 3, es 2”). Fix that paragraph and
run it again. On Overleaf, a broken brace shows up as a compile error pointing at the line.

To build the PDF locally, set the language and layout at the top of `main.tex` (do not commit that change):

```latex
\def\currentlang{<code>}
\def\currentlayout{iso-a5}
```

and run `latexmk -pdf main.tex`. Chapters you have not translated yet appear in English, so you can build at any time.

## 5. Proofreading an existing translation

The Spanish edition was translated by an AI agent and has not been reviewed by a native speaker. Proofreading is the most
valuable contribution:

- Read the PDF, mark problems with the page number, then find the sentence in `lang/<code>/chapters/` (search for a few
  words of it).
- Check especially: Bible verses against the printed Bible, theological terms against `translation_mapping`,
  and that underlines cover the right words.
- Change only the words. Run the check script afterwards.
- Send changes as a pull request (one chapter or one topic per pull request), or open an issue listing page, wrong text
  and correction.

## 6. Covers

The cover text is in `lang/<code>/covers/cover-text.tex` (title, subtitle, tagline, back-cover quotation).
After editing it, run `python scripts/make-covers.py <code>` (needs XeLaTeX) to render the cover images for all layouts.

## Copyright

The book is © Judgment Hour Ministries. You may prepare translations with this repository; publish them only with the
copyright owner's permission (see `lang/en/frontmatter/copyrightpage.tex`).
