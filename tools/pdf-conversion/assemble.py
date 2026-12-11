"""Stage 2: turn styled lines (lines.json) into structured elements and LaTeX files."""
import json, re, os, sys, collections
import pymupdf as fitz

WORK = os.environ.get('FP_WORK', 'work')
PDF = os.environ.get('FP_PDF', 'book.pdf')
P = json.load(open(WORK + '/lines.json'))
DOC = fitz.open(PDF)

SHORT_TITLES = [
    'God', 'The Son of God', 'The Scriptures', 'Baptism', 'The New Birth', 'Prophecy',
    'Great Chains of Prophecy', 'The Temporal Millennium A Fable', 'The 2300-Day Prophecy',
    'Christ Our High Priest \\& the Heavenly Sanctuary', 'The Ten Commandments', 'The Sabbath',
    'The Man of Sin', 'A Peculiar People', 'Modesty of Attire', 'Tithe \\& Offerings', 'Conversion',
    'Righteousness by Faith', 'Spiritual Gifts', 'The Three Angels’ Messages', 'The Investigative Judgment',
    'The Grave', 'The State of Death', 'The First \\& Second Resurrections', 'The Last Trump',
    'The Millennium', 'The Wicked Consumed', 'New Heavens and a New Earth']

TABLE_PAGES = set(list(range(156, 161)) + list(range(231, 237)) + list(range(305, 310)) +
                  list(range(315, 321)) + list(range(333, 336)))
CHART_PAGES = {237: 'chart-2300-day-prophecy', 615: 'chart-prophecy-timeline', 616: None}
FULLPAGE_RENDER = {407: 'gods-commandments', 408: 'catholic-commandments'}

# ----------------------------------------------------------------------------- text helpers

LATEX_ESC = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
             '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
             '\xa0': '~', '‌': '', ' ': ' ', 'ﬁ': 'fi', 'ﬂ': 'fl', '•': r'\textbullet{}',
             '…': '...'}
GREEK = re.compile(r'[Ͱ-Ͽἀ-῿]+(?:[\sͰ-Ͽἀ-῿]*[Ͱ-Ͽἀ-῿])?')


def esc(s):
    out = []
    for ch in s:
        if ord(ch) < 32 or 0x7f <= ord(ch) <= 0x9f:
            continue
        out.append(LATEX_ESC.get(ch, ch))
    s = ''.join(out).replace('\xad', '')
    s = GREEK.sub(lambda m: r'\textgreek{' + m.group(0) + '}', s)
    return s


def norm_runs(runs):
    """merge runs with equal style, collapse spaces."""
    out = []
    for t, it, ul in runs:
        t = t.replace('\t', ' ').replace(' ', ' ')
        if not t:
            continue
        if out and out[-1][1] == it and out[-1][2] == ul:
            out[-1][0] += t
        else:
            out.append([t, it, ul])
    # collapse multiple spaces across runs
    res = []
    prev_space = False
    for t, it, ul in out:
        nt = ''
        for ch in t:
            if ch == ' ':
                if prev_space:
                    continue
                prev_space = True
            else:
                prev_space = False
            nt += ch
        if nt:
            res.append([nt, it, ul])
    return res


def strip_runs(runs):
    runs = [list(r) for r in runs]
    while runs and not runs[0][0].strip():
        runs.pop(0)
    while runs and not runs[-1][0].strip():
        runs.pop()
    if runs:
        runs[0][0] = runs[0][0].lstrip()
        runs[-1][0] = runs[-1][0].rstrip()
    return runs


def runs_to_latex(runs):
    runs = norm_runs(strip_runs(runs))
    # italic spaces: a lone space run that is italic between non-italic -> make upright (harmless)
    parts = []
    for t, it, ul in runs:
        if not t.strip():
            # pure whitespace: carry underline only if neighbours are underlined (handled by merge)
            parts.append([t, False if not ul else it, ul])
        else:
            parts.append([t, it, ul])
    parts = norm_runs(parts)
    out = ''
    # group by underline first (outer), italic inside
    i = 0
    while i < len(parts):
        ul = parts[i][2]
        j = i
        while j < len(parts) and parts[j][2] == ul:
            j += 1
        group = parts[i:j]
        inner = ''
        for t, it, _ in group:
            if it and t.strip():
                lead = t[:len(t) - len(t.lstrip())]
                trail = t[len(t.rstrip()):]
                inner += lead + r'\textit{' + esc(t.strip()) + '}' + trail
            else:
                inner += esc(t)
        if ul and inner.strip():
            lead = inner[:len(inner) - len(inner.lstrip())]
            trail = inner[len(inner.rstrip()):]
            out += lead + r'\underline{' + inner.strip() + '}' + trail
        else:
            out += inner
        i = j
    out = re.sub(r'\s*\ue000\s*', r'\n\\qpar ', out)
    out = re.sub(r' {2,}', ' ', out)
    return out.strip()


def plain(runs):
    return ''.join(t for t, _, _ in runs)


# ----------------------------------------------------------------------------- line joining

def join_runs(a, b, prev_raw):
    """append runs b to a (line wrap join)."""
    if not a:
        return [list(r) for r in b]
    a = [list(r) for r in a]
    b = [list(r) for r in b]
    raw = prev_raw
    stripped = raw.rstrip(' \t')
    # strip trailing whitespace from a
    while a and not a[-1][0].strip(' \t'):
        a.pop()
    if a:
        a[-1][0] = a[-1][0].rstrip(' \t')
    while b and not b[0][0].strip(' \t'):
        b.pop(0)
    if b:
        b[0][0] = b[0][0].lstrip(' \t')
    if not a:
        return b
    if not b:
        return a
    nxt = b[0][0][:1]
    sep = ' '
    if stripped.endswith('\xad'):
        a[-1][0] = a[-1][0].rstrip('\xad')
        sep = ''
    elif stripped.endswith('-') and len(stripped) > 1 and stripped[-2].isalpha() and nxt.islower():
        if stripped.endswith('Scrip-'):
            a[-1][0] = a[-1][0][:-1]
        sep = ''
    elif stripped.endswith('—') and raw == stripped:
        sep = ''
    if sep:
        it = a[-1][1] and b[0][1]
        ul = a[-1][2] and b[0][2]
        a.append([sep, it, ul])
    return a + b


# ----------------------------------------------------------------------------- elements

class El(dict):
    pass


def el(kind, **kw):
    e = El(kind=kind)
    e.update(kw)
    return e


def is_pagenum(l):
    return l['font'] == 'M' and l['y'] < 46 and re.fullmatch(r'[\divxlc]+', l['text'].strip())


def is_thumb(l):
    return l['color'] == '0069a8' and l['font'] == 'R' and l['size'] == 12 and re.fullmatch(r'\d*', l['text'].strip())


def body_kind(l):
    if l['color'] == '0069a8' and l['size'] <= 10.5:
        return 'bluenote'
    if l['size'] <= 10.5:
        return 'note'
    return 'para'


class Builder:
    """Builds paragraph-level elements from body lines, keeping state across pages."""

    def __init__(self):
        self.out = []
        self.cur = None  # dict(kind, runs, last_raw, last_y, last_x1, size)

    def close(self):
        if self.cur is not None:
            c = self.cur
            if plain(c['runs']).strip():
                self.out.append(el(c['kind'], runs=c['runs'], page=c['page'], x0=c.get('x0', 0), left=c.get('left', 0),
                                   nlines=c.get('nlines', 1)))
            self.cur = None

    def emit(self, e):
        self.close()
        self.out.append(e)

    def feed(self, l, left, page, first_on_page=False, right=None, prev_right=None):
        txt = l['text'].strip()
        if not txt:
            return
        indent = l['x0'] - left
        kind = body_kind(l)
        lh = l['size'] * 1.2
        cur = self.cur
        # ---- source / reference line
        if txt.startswith('–') and indent > 4:
            self.close()
            runs = [list(r) for r in l['runs']]
            # drop leading dash + spaces
            while runs and not runs[0][0].strip():
                runs.pop(0)
            if runs:
                runs[0][0] = runs[0][0].lstrip().lstrip('–').lstrip()
            self.cur = dict(kind='source', runs=runs, last_raw=l['text'], last_y=l['y'], last_x1=l['x1'],
                            size=l['size'], page=page, left=left)
            return
        if cur is not None:
            gap = l['y'] - cur['last_y'] if not first_on_page else None
            if cur['kind'] == 'source':
                cont = (gap is not None and gap < lh * 1.45 and (l['lead'] > 0 or indent > 4))
                if cont:
                    cur['runs'] = join_runs(cur['runs'], l['runs'], cur['last_raw'])
                    cur['last_raw'] = l['text']; cur['last_y'] = l['y']; cur['last_x1'] = l['x1']
                    return
                self.close(); cur = None
            elif first_on_page:
                full = prev_right is not None and cur['last_x1'] > prev_right - 75
                lastt = cur['last_raw'].rstrip()
                ends_ref = re.search(r'(\d+:\d+[\d,\-–; ]*|\))$', lastt) and cur['kind'] == 'para'
                ptxt = plain(cur['runs'])
                closed = ptxt.rfind('”') > ptxt.rfind('“')
                newq = txt.startswith('“') and closed
                cont = (full and kind == cur['kind'] and indent < 4 and l['lead'] == 0 and not ends_ref and not newq)
                if kind in ('note', 'bluenote') and cur['kind'] in ('note', 'bluenote') and not txt.startswith('NOTE'):
                    cont = True
                if cont:
                    cur['runs'] = join_runs(cur['runs'], l['runs'], cur['last_raw'])
                    cur['last_raw'] = l['text']; cur['last_y'] = l['y']; cur['last_x1'] = l['x1']
                    cur['nlines'] = cur.get('nlines', 1) + 1
                    return
                self.close(); cur = None
            else:
                fam = ('note', 'bluenote')
                samekind = kind == cur['kind'] or (kind in fam and cur['kind'] in fam and not txt.startswith('NOTE'))
                newpara = not samekind or gap > lh * 1.5 or gap < -2
                if kind == 'para' and txt.startswith('“'):
                    ptxt = plain(cur['runs'])
                    if ptxt.rfind('”') > ptxt.rfind('“') and re.search(
                            r'(\d+:\d+[\d,\-–; ]*|brackets (added|original))$', cur['last_raw'].rstrip()):
                        newpara = True
                if kind == 'note' and txt.startswith('NOTE'):
                    newpara = True
                if not newpara:
                    if l['lead'] >= 2 and kind == 'para' and indent > 3:
                        # paragraph break inside the same quotation
                        cur['runs'] = strip_trailing(cur['runs']) + [['\ue000 ', False, False]] + \
                            strip_runs(l['runs'])
                    else:
                        cur['runs'] = join_runs(cur['runs'], l['runs'], cur['last_raw'])
                    cur['last_raw'] = l['text']; cur['last_y'] = l['y']; cur['last_x1'] = l['x1']
                    cur['nlines'] = cur.get('nlines', 1) + 1
                    return
                self.close(); cur = None
        self.cur = dict(kind=kind, runs=strip_runs(l['runs']), last_raw=l['text'], last_y=l['y'], last_x1=l['x1'],
                        size=l['size'], page=page, left=left, x0=l['x0'], nlines=1)


def strip_trailing(runs):
    runs = [list(r) for r in runs]
    while runs and not runs[-1][0].strip():
        runs.pop()
    if runs:
        runs[-1][0] = runs[-1][0].rstrip()
    return runs


# ----------------------------------------------------------------------------- geometry helpers

def page_drawings(pn):
    return DOC[pn - 1].get_drawings()


def table_geometry(pn):
    vx, hy = [], []
    dark_fills = []
    for d in page_drawings(pn):
        f = d.get('fill')
        if f is not None and d['rect'].width > 100 and f[0] < 0.3 and f[2] > 0.35:
            dark_fills.append(d['rect'])
        col = d.get('color')
        blue = col is not None and col[2] > 0.5 and col[2] - col[0] > 0.3
        for it in d['items']:
            if it[0] == 'l' and not blue:
                p1, p2 = it[1], it[2]
                w = d.get('width') or 0
                if abs(p1.x - p2.x) < 0.6 and abs(p1.y - p2.y) > 15:
                    vx.append((p1.x, min(p1.y, p2.y), max(p1.y, p2.y)))
                elif abs(p1.y - p2.y) < 0.6 and abs(p1.x - p2.x) > 10 and w < 0.55:
                    hy.append((p1.y, min(p1.x, p2.x), max(p1.x, p2.x)))
    if not vx:
        return None
    # table vertical borders: ignore thumb-tab marks at the page edge (x > 560 or < 50)
    vx = [v for v in vx if 50 < v[0] < 565]
    xs = sorted(set(round(v[0]) for v in vx))
    cols = []
    for x in xs:
        if not cols or x - cols[-1] > 4:
            cols.append(x)
    left, right = cols[0], cols[-1]
    ys = sorted(set(round(h[0], 1) for h in hy if h[1] >= left - 3 and h[2] <= right + 3))
    rows = []
    for y in ys:
        if not rows or y - rows[-1] > 2:
            rows.append(y)
    top = min([r.y0 for r in dark_fills] + rows[:1])
    bottom = max(rows) if rows else max(v[2] for v in vx)
    return dict(cols=cols, rows=rows, top=top, bottom=bottom, left=left, right=right, dark=dark_fills)


# ----------------------------------------------------------------------------- page processing

def page_left(lines):
    xs = [l['x0'] for l in lines if l['font'] in ('R', 'I') and l['size'] >= 11 and l['lead'] == 0]
    if not xs:
        return 54.0
    c = collections.Counter(round(x) for x in xs)
    return min(x for x, n in c.items() if n >= max(1, c.most_common(1)[0][1] * 0.2))


def page_right(lines):
    xs = [l['x1'] for l in lines if l['font'] in ('R', 'I') and l['size'] >= 11]
    return max(xs) if xs else 540


def merge_heading(lines):
    return ' '.join(l['text'].strip() for l in lines)


def merge_heading_runs(lines):
    runs = []
    prev = ''
    for l in lines:
        runs = join_runs(runs, l['runs'], prev) if runs else [list(r) for r in l['runs']]
        prev = l['text']
    return runs


class Converter:
    def __init__(self):
        self.b = Builder()
        self.prev_right = None
        self.table = None  # open table element
        self.pending = []  # lines printed below a table that continues on the next page
        self.leftover = []

    # -------------------------------------------------- tables
    def process_table_page(self, pn, lines):
        g = table_geometry(pn)
        assert g, pn
        tl = []
        rest = []
        for l in lines:
            inside = (g['top'] - 2 <= l['y'] <= g['bottom'] + 2) and (g['left'] - 3 <= l['x0'] <= g['right'] + 3)
            (tl if inside else rest).append(l)
        return g, tl, rest

    def build_table(self, pn, g, tl):
        cols = g['cols']
        ncol = len(cols) - 1
        rows = g['rows']
        # header text (inside dark fills)
        header = []
        body = []
        for l in tl:
            in_dark = any(r.y0 - 1 <= l['y'] <= r.y1 + 1 for r in g['dark'])
            (header if in_dark or l['color'] == 'ffffff' else body).append(l)
        bands = []
        bounds = [g['top']] + [r for r in rows if r > g['top'] + 2]
        used = set()
        for a, b in zip(bounds, bounds[1:]):
            bl = [l for l in body if a <= l['y'] - 2 < b]
            used.update(id(l) for l in bl)
            if bl:
                bands.append(bl)
        self.leftover = [l for l in body if id(l) not in used]
        # lines below the last row line are ignored (should not happen)
        items = []
        for bl in bands:
            if all(l['color'] == '284d82' for l in bl) and any(l['font'] == 'TB' and l['size'] >= 10.9 for l in bl):
                tit = [l for l in bl if l['font'] == 'TB']
                sub = [l for l in bl if l['font'] != 'TB']
                items.append(('bar', merge_heading_runs(sorted(tit, key=lambda l: l['y'])),
                              merge_heading_runs(sorted(sub, key=lambda l: l['y'])) if sub else None))
                continue
            cells = []
            for ci in range(ncol):
                x0, x1 = cols[ci], cols[ci + 1]
                cl = sorted([l for l in bl if x0 - 2 <= l['x0'] < x1 - 2], key=lambda l: (l['y'], l['x0']))
                cells.append(cl)
            items.append(('row', cells))
        return dict(ncol=ncol, header=header, items=items, page=pn, cols=cols)

    def cell_elements(self, cl, cols_left):
        b = Builder()
        if not cl:
            return []
        left = min(l['x0'] for l in cl)
        for l in cl:
            b.feed(l, left, 0)
        b.close()
        return b.out

    def flush_table(self):
        if self.table is None:
            return
        t = self.table
        self.table = None
        self.b.emit(el('table', table=t))
        pend, self.pending = self.pending, []
        for pn, left, l in pend:
            self.b.feed(l, left, pn)
        self.b.close()

    def add_table(self, t):
        """merge with an open table when the page continues it."""
        if self.table is not None and self.table['ncol'] == t['ncol']:
            self.table['items'].extend([('cont',) + tuple(it[1:]) if i == 0 and it[0] == 'row' and t['ncol'] == 2
                                        else it for i, it in enumerate(t['items'])])
        else:
            self.flush_table()
            self.table = t

    # -------------------------------------------------- figures
    def page_images(self, pn):
        page = DOC[pn - 1]
        res = []
        for info in page.get_image_info(xrefs=True):
            res.append(info)
        return res

    # -------------------------------------------------- main page loop
    def process_page(self, pn):
        lines = [l for l in P[pn - 1]['lines'] if not is_pagenum(l) and not is_thumb(l)]
        if pn in CHART_PAGES:
            self.flush_table()
            if CHART_PAGES[pn]:
                self.b.emit(el('chart', name=CHART_PAGES[pn], page=pn))
            return
        if pn in FULLPAGE_RENDER:
            self.flush_table()
            self.b.emit(el('fullpage', name=FULLPAGE_RENDER[pn], page=pn))
            return
        table_items = []
        if pn in TABLE_PAGES:
            g, tl, lines = self.process_table_page(pn, lines)
            t = self.build_table(pn, g, tl)
            table_items.append((g['top'], t))
            below = [l for l in lines if l['y'] > g['bottom']] + self.leftover
            if pn + 1 in TABLE_PAGES and below:
                lft = page_left(below + [l for l in tl if l['font'] == 'R'])
                lines = [l for l in lines if l['y'] <= g['bottom']]
                self.pending.extend((pn, min(l['x0'] for l in below), l) for l in sorted(below, key=lambda l: l['y']))
            elif self.leftover:
                lines = lines + self.leftover
        else:
            # table ended on the previous page?
            pass
        left = page_left(lines)
        right = page_right(lines)
        # images on page with captions
        imgs = []
        if pn in IMAGE_PAGES:
            spec = IMAGE_PAGES[pn]
            cap_lines = [l for l in lines if spec.get('caption') and spec['caption'](l)]
            lines = [l for l in lines if l not in cap_lines]
            cap = [[spec['caption_text'], False, False]] if spec.get('caption_text') else (merge_heading_runs(cap_lines) if cap_lines else None)
            imgs.append((spec['y'], el('figure', name=spec['name'], caption=cap,
                                       page=pn, rotate=spec.get('rotate', 0), width=spec.get('width', 0.8))))
        events = [(l['y'], 'line', l) for l in lines] + [(y, 'table', t) for y, t in table_items] + \
                 [(y, 'img', e) for y, e in imgs]
        events.sort(key=lambda e: (e[0], 0 if e[1] != 'line' else 1))
        first = True
        i = 0
        evs = events
        while i < len(evs):
            y, typ, obj = evs[i]
            if typ == 'table':
                if self.table is None or first is False:
                    pass
                self.b.close()
                self.add_table(obj)
                first = False
                i += 1
                continue
            if typ == 'img':
                self.flush_table()
                self.b.emit(obj)
                first = False
                i += 1
                continue
            l = obj
            f, sz, col = l['font'], l['size'], l['color']
            if self.table is not None and pn not in TABLE_PAGES:
                self.flush_table()
            if self.table is not None and pn in TABLE_PAGES and y > max(ty for ty, _ in table_items):
                # text below table on a table page: table ends here
                self.flush_table()
            if f == 'OS':
                grp = [l]
                while i + 1 < len(evs) and evs[i + 1][1] == 'line' and evs[i + 1][2]['font'] == 'OS':
                    i += 1; grp.append(evs[i][2])
                title = merge_heading(grp)
                m = re.match(r'Fundamental Principle (\d+)', title)
                if m:
                    n = int(m.group(1))
                    stmt = []
                    while i + 1 < len(evs) and evs[i + 1][1] == 'line' and evs[i + 1][2]['font'] == 'TR':
                        i += 1; stmt.append(evs[i][2])
                    self.flush_table()
                    self.b.emit(el('principle', n=n, runs=merge_heading_runs(stmt), page=pn))
                else:
                    self.b.emit(el('title', text=title, page=pn))
                i += 1; first = False
                continue
            if f == 'TS' and col == '0069a8':
                grp = [l]
                while i + 1 < len(evs) and evs[i + 1][1] == 'line' and evs[i + 1][2]['font'] == 'TS' \
                        and evs[i + 1][2]['y'] - grp[-1]['y'] < 25:
                    i += 1; grp.append(evs[i][2])
                self.flush_table()
                self.b.emit(el('clause', runs=merge_heading_runs(grp), page=pn))
                i += 1; first = False
                continue
            if f == 'GV':
                self.flush_table()
                lab = l['text'].strip().replace('Cnclusion', 'Conclusion')
                lab = re.sub(r'\s+', ' ', lab.replace('\xa0', ' ')).strip()
                self.b.emit(el('group', text=lab, page=pn))
                i += 1; first = False
                continue
            if f == 'I' and sz >= 13.5 and col == '0069a8':
                grp = [l]
                while i + 1 < len(evs) and evs[i + 1][1] == 'line' and evs[i + 1][2]['font'] == 'I' \
                        and evs[i + 1][2]['size'] >= 13.5 and evs[i + 1][2]['y'] - grp[-1]['y'] < 22:
                    i += 1; grp.append(evs[i][2])
                self.b.emit(el('subclause', runs=merge_heading_runs(grp), page=pn))
                i += 1; first = False
                continue
            if f in ('R', 'I', 'M') or True:
                self.b.feed(l, left, pn, first_on_page=first, right=right, prev_right=self.prev_right)
                first = False
            i += 1
        self.prev_right = right


def set_text(l):
    return l['text']


# images: name -> spec (y = position in flow, caption predicate)
IMAGE_PAGES = {
    310: dict(name='mosaic-tabernacle', y=60, caption=lambda l: l['size'] <= 10.5 or l['font'] == 'GV',
              rotate=90, width=1.0,
              caption_text='Made according to the pattern of the heavenly sanctuary, the earthly tabernacle contained a '
                           'Holy place and Most Holy place. The priests would enter the Holy place every day and the High '
                           'Priest would enter the Most Holy place once a year on the Day of Atonement.'),
    438: dict(name='american-costume', y=0, caption=lambda l: l['x0'] > 370 and l['font'] == 'I' and l['size'] <= 10.5),
}


def run(pages):
    c = Converter()
    for pn in pages:
        c.process_page(pn)
    c.flush_table()
    c.b.close()
    return c.b.out


if __name__ == '__main__':
    out = run(range(37, 641))
    import pickle
    pickle.dump(out, open(WORK + '/elements.pkl', 'wb'))
    cnt = collections.Counter(e['kind'] for e in out)
    print(cnt)
