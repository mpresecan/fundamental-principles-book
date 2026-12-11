"""Stage 1: extract styled lines (with italic/underline runs) from the PDF into JSON."""
import pymupdf as fitz, json, sys, re, os

PDF = os.environ.get('FP_PDF', 'book.pdf')
OUT = os.path.join(os.environ.get('FP_WORK', 'work'), 'lines.json')

FONTCODE = {
    'MinionVariableConcept-Ro': 'R', 'MinionVariableConcept-It': 'I', 'MinionPro-Regular': 'M',
    'TrajanPro3-Semibold': 'TS', 'TrajanPro3-Regular': 'TR', 'TrajanPro3-ExtraLight': 'TX',
    'GreatVibes-Regular': 'GV', 'TrajanPro3-Bold': 'TB', 'OriginsSmooth-Regular': 'OS',
    'SnellRoundhand': 'GV',
}


def underline_segments(page):
    segs = []
    for d in page.get_drawings():
        col = d.get('color') or d.get('fill')
        w = d.get('width') or 0
        for it in d['items']:
            if it[0] == 'l' and w < 0.55:
                continue  # table borders (0.44-0.5pt), not underlines (0.6pt)
            if it[0] == 'l':
                p1, p2 = it[1], it[2]
                if abs(p1.y - p2.y) < 0.6 and abs(p1.x - p2.x) > 2:
                    segs.append((min(p1.x, p2.x), max(p1.x, p2.x), (p1.y + p2.y) / 2, col))
            elif it[0] == 're':
                r = it[1]
                if r.height < 1.3 and r.width > 2:
                    segs.append((r.x0, r.x1, (r.y0 + r.y1) / 2, col))
    return segs


def is_blue(col):
    if col is None:
        return False
    r, g, b = col[:3]
    return b > 0.45 and b - r > 0.25


def extract_page(page):
    segs = [s for s in underline_segments(page) if not is_blue(s[3])]
    vx = sorted(set(round(x) for x in vertical_lines(page)))
    spans = []
    raw = page.get_text('rawdict')
    for b in raw['blocks']:
        if b['type'] != 0:
            continue
        for l in b['lines']:
            for s in l['spans']:
                font = s['font']
                it = ('-It' in font) or ('Italic' in font) or ('ItCapt' in font) or bool(s['flags'] & 2)
                cs = []
                for ch in s['chars']:
                    x0, y0, x1, y1 = ch['bbox']
                    ox, oy = ch['origin']
                    cs.append(dict(c=ch['c'], x0=x0, x1=x1, y=oy, font=FONTCODE.get(font, font),
                                   size=round(s['size'], 1), color=s['color'], it=it))
                if cs:
                    spans.append(dict(x0=min(c['x0'] for c in cs), y=s['origin'][1], chars=cs))
    # dedupe shadow/duplicate spans
    seen = set(); uniq = []
    for sp in spans:
        k = (''.join(c['c'] for c in sp['chars']), round(sp['x0']), round(sp['y']))
        if k in seen:
            continue
        seen.add(k); uniq.append(sp)
    spans = uniq
    for sp in spans:
        for ch in sp['chars']:
            cx = (ch['x0'] + ch['x1']) / 2
            ch['ul'] = False
            for (a, bx, y, col) in segs:
                if a - 0.5 <= cx <= bx + 0.5 and -0.3 <= y - ch['y'] <= 3.8:
                    ch['ul'] = True
                    break
    # group spans into lines by baseline
    lines = []
    for sp in sorted(spans, key=lambda s: s['y']):
        for ln in lines[-8:]:
            if abs(ln['y'] - sp['y']) < 2.2:
                ln['spans'].append(sp); break
        else:
            lines.append(dict(y=sp['y'], spans=[sp]))
    out = []
    for ln in lines:
        sps = sorted(ln['spans'], key=lambda s: s['x0'])
        pieces = [[sps[0]]]
        for sp in sps[1:]:
            prev = pieces[-1][-1]
            pend = max(c['x1'] for c in prev['chars'])
            crosses = any(pend - 2 < v < sp['x0'] + 2 for v in vx)
            if sp['x0'] - pend > 40 or crosses:
                pieces.append([sp])
            else:
                pieces[-1].append(sp)
        for pc in pieces:
            cs = [c for sp in pc for c in sp['chars']]
            out.append(build_line(cs))
    out = [o for o in out if o['text'].strip()]
    out.sort(key=lambda o: (round(o['y'] / 2), o['x0']))
    return out


def vertical_lines(page):
    xs = []
    for d in page.get_drawings():
        for it in d['items']:
            if it[0] == 'l':
                p1, p2 = it[1], it[2]
                if abs(p1.x - p2.x) < 0.6 and abs(p1.y - p2.y) > 25:
                    xs.append(p1.x)
            elif it[0] == 're':
                r = it[1]
                if r.width < 1.5 and r.height > 25:
                    xs.append((r.x0 + r.x1) / 2)
    return xs


def build_line(cs):
    # Build runs, inserting spaces for visual gaps
    runs = []
    text = ''
    prev = None
    fonts = {}
    for c in cs:
        ch = c['c']
        if ch == '\t':
            ch = ' '
        if prev is not None and ch != ' ' and prev['c'] not in (' ', '\t'):
            gap = c['x0'] - prev['x1']
            if gap > 0.22 * c['size']:
                add_char(runs, ' ', prev['it'] and c['it'], prev['ul'] and c['ul'])
                text += ' '
        add_char(runs, ch, c['it'], c['ul'])
        text += ch
        if ch.strip():
            k = (c['font'], c['size'], c['color'])
            fonts[k] = fonts.get(k, 0) + 1
        prev = c
    dom = max(fonts.items(), key=lambda kv: kv[1])[0] if fonts else (cs[0]['font'], cs[0]['size'], cs[0]['color'])
    first = next((c for c in cs if c['c'].strip()), cs[0])
    return dict(y=round(sum(c['y'] for c in cs) / len(cs), 2), x0=round(first['x0'], 1), x1=round(max(c['x1'] for c in cs), 1),
                xs=round(cs[0]['x0'], 1), lead=len(text) - len(text.lstrip(' ')),
                font=dom[0], size=dom[1], color='%06x' % dom[2], text=text, runs=runs)


def add_char(runs, ch, it, ul):
    if runs and runs[-1][1] == it and runs[-1][2] == ul:
        runs[-1][0] += ch
    else:
        runs.append([ch, it, ul])


def main():
    doc = fitz.open(PDF)
    pages = []
    for i, page in enumerate(doc):
        pages.append(dict(page=i + 1, w=page.rect.width, lines=extract_page(page)))
        if i % 50 == 0:
            print('page', i + 1, file=sys.stderr)
    json.dump(pages, open(OUT, 'w'), ensure_ascii=False)


if __name__ == '__main__':
    main()
