## Steps to create an EPUB

1. In `main.tex` set the language and choose the `book-print` layout.
2. In `epub/config.cfg` change the cover path for the language.
3. Compile the PDF first. If it succeeds, run:

```
tex4ebook -B epub/output -d epub -c epub/config.cfg main.tex
```

The covers and QR codes are skipped automatically in EPUB output (`\ifepub`).
