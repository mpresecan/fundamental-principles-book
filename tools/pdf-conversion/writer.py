"""Stage 3: write LaTeX files for the book from the assembled elements."""
import re, os, sys, collections
sys.argv = sys.argv[:1]
from assemble import *

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CH = REPO + '/lang/en/chapters'


def tex_runs(runs):
    return runs_to_latex(runs)


def note_text(runs):
    runs = strip_runs(runs)
    s = plain(runs)
    m = re.match(r'\s*NOTE\s*[:.]?\s*', s)
    if m:
        cut = m.end()
        out = []
        n = 0
        for t, it, ul in runs:
            if n + len(t) <= cut:
                n += len(t); continue
            if n < cut:
                t = t[cut - n:]
                n = cut
            out.append([t, it, ul]); n += len(t)
        return tex_runs(out), True
    return tex_runs(runs), False


def cell_tex(lines):
    b = Builder()
    if not lines:
        return ''
    left = min(l['x0'] for l in lines)
    for l in lines:
        b.feed(l, left, 0)
    b.close()
    return '\n\n'.join(element_tex(e) for e in b.out)


def element_tex(e):
    k = e['kind']
    if k == 'para':
        if e.get('nlines', 1) == 1 and e.get('x0', 0) - e.get('left', 0) > 150:
            return r'\signature{' + tex_runs(e['runs']) + '}'
        return tex_runs(e['runs'])
    if k == 'source':
        return r'\source{' + tex_runs(e['runs']) + '}'
    if k == 'note':
        t, had = note_text(e['runs'])
        return (r'\note{' + t + '}') if had else (r'\smallpara{' + t + '}')
    if k == 'bluenote':
        return r'\yearbooknote{' + tex_runs(e['runs']) + '}'
    if k == 'group':
        return r'\sourcegroup{' + esc(e['text']) + '}'
    if k == 'clause':
        return r'\clause{' + tex_runs(e['runs']) + '}'
    if k == 'subclause':
        return r'\subclause{' + tex_runs(e['runs']) + '}'
    if k == 'chart':
        return r'\landscapechart{images/charts/' + e['name'] + '}'
    if k == 'fullpage':
        return r'\fullpageimage{images/figures/' + e['name'] + '}'
    if k == 'figure':
        cap = tex_runs(e['caption']) if e.get('caption') else ''
        if e['name'] == 'american-costume':
            return (r'\costumefigure{images/figures/american-costume-1}{images/figures/american-costume-2}{' + cap + '}')
        return r'\fpfigure[1.0]{images/figures/' + e['name'] + '}{' + cap + '}'
    if k == 'table':
        return table_tex(e['table'])
    raise ValueError(k)


def header_pair(t):
    hs = sorted(t['header'], key=lambda l: (l['y'], l['x0']))
    mid = (t['cols'][0] + t['cols'][-1]) / 2
    left = ' '.join(l['text'].strip() for l in hs if l['x0'] < mid)
    right = ' '.join(l['text'].strip() for l in hs if l['x0'] >= mid)
    return esc(re.sub(r'\s+', ' ', left)), esc(re.sub(r'\s+', ' ', right))


def table_tex(t):
    if t['ncol'] == 2:
        lh, rh = header_pair(t)
        out = [r'\begin{comparisontable}{' + lh + '}{' + rh + '}']
        # merge continuation rows into the previous row
        rows = []
        for it in t['items']:
            if it[0] == 'bar':
                rows.append(['bar', it[1]])
            elif it[0] == 'cont' and rows and rows[-1][0] == 'row':
                rows[-1][1] = [rows[-1][1][0] + it[1][0], rows[-1][1][1] + it[1][1]]
            else:
                rows.append(['row', [list(it[1][0]), list(it[1][1])]])
        for kind, val in rows:
            if kind == 'bar':
                out.append(r'\comparisonsection{' + tex_runs(val) + '}')
            else:
                out.append(cell_tex_joined(val[0]) + '\n\\switchcolumn\n' + cell_tex_joined(val[1]) + '\n\\comparisonrowend')
        out.append(r'\end{comparisontable}')
        return '\n\n'.join(out)
    # prophecy table
    out = [r'\begin{prophecytable}{Prophecy}{Fulfillment}{Year Foretold}{Year Fulfilled}']
    for it in t['items']:
        if it[0] == 'bar':
            out.append(r'\prophecysection{' + tex_runs(it[1]) + '}')
            if len(it) > 2 and it[2]:
                out.append(r'\prophecysectionnote{' + tex_runs(it[2]) + '}')
        else:
            cells = []
            for cl in it[1]:
                txt = cell_lines_inline(cl)
                cells.append(txt)
            out.append(r'\prophecyrow{' + '}{'.join(cells) + '}')
    out.append(r'\end{prophecytable}')
    return '\n'.join(out)


def cell_tex_joined(lines):
    """cell content; lines may come from two pages (continuation)."""
    if not lines:
        return ''
    # split into page chunks so that y-gaps work per page
    b = Builder()
    left = min(l['x0'] for l in lines)
    prev_y = None
    first = True
    for l in lines:
        if prev_y is not None and l['y'] < prev_y - 5:
            first = True
        b.feed(l, left, 0, first_on_page=first, prev_right=10 ** 6 if first and prev_y is not None else None)
        first = False
        prev_y = l['y']
    b.close()
    return '\n\n'.join(element_tex(e) for e in b.out)


def cell_lines_inline(cl):
    """Prophecy-table cell: short text, line breaks become spaces; small (Book) parts on own line."""
    if not cl:
        return ''
    parts = []
    runs = []
    prev = None
    for l in cl:
        red = l['color'] == 'd2232a'
        if prev is not None and (l['y'] - prev['y'] > l['size'] * 1.7):
            parts.append(runs); runs = []
        bold = ('Bold' in l['font'] or l['font'] == 'TB')
        lr = [list(r) + (['B'] if bold else []) for r in l['runs']]
        if runs and (bool(runs[0][3:4]) != bold):
            parts.append(runs); runs = []
        runs = join_runs(runs, lr, prev['text'] if prev else '') if runs else lr
        prev = l
    parts.append(runs)
    texts = []
    for r in parts:
        tx = tex_runs([x[:3] for x in r])
        if r and r[0][3:4] == ['B']:
            tx = r'\textbf{' + tx + '}'
        tx = re.sub(r'\bFuture\b', r'\\future{Future}', tx)
        texts.append(tx)
    return r' \newline '.join(texts)


def write_file(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(body.rstrip() + '\n')


def principle_files(out):
    files = collections.OrderedDict()
    cur = None
    for e in out:
        if e['kind'] == 'principle':
            cur = 'principle%d' % e['n']
            files[cur] = [e]
            continue
        if e['kind'] == 'clause' and plain(e['runs']).strip().lower().startswith('closing thoughts'):
            cur = 'closing'
            files[cur] = [e]
            continue
        files.setdefault(cur, []).append(e)
    return files


def render_principle(name, els):
    parts = []
    for e in els:
        if e['kind'] == 'principle':
            n = e['n']
            stmt = tex_runs(e['runs'])
            parts.append('%% Fundamental Principle %d\n\\principle{%d}{%s}{%s}' % (n, n, SHORT_TITLES[n - 1], stmt))
        elif name == 'closing' and e['kind'] == 'clause':
            parts.append(r'\fpchapter{' + tex_runs(e['runs']) + '}')
        else:
            parts.append(element_tex(e))
    return '\n\n'.join(parts)


INTRO_HEADINGS = ['Book Layout', 'Why the 1889 Fundamental Principles?', 'Early Adventists', 'Publishers Notes',
                  'Editorial Changes']


def frontmatter_chapter(pages, title):
    out = run(pages)
    parts = [r'\fpchapter{' + title + '}']
    for e in out:
        if e['kind'] == 'title':
            continue
        if e['kind'] == 'para':
            txt = plain(e['runs']).strip()
            hit = [h for h in INTRO_HEADINGS if txt.startswith(h + ' ') or txt == h]
            if hit and pages[0] == 26:
                h = hit[0]
                parts.append(r'\introsection{' + esc(h) + '}')
                rest = drop_prefix(e['runs'], h)
                if plain(rest).strip():
                    parts.append(tex_runs(rest))
                continue
        parts.append(element_tex(e))
    return '\n\n'.join(parts)


def drop_prefix(runs, prefix):
    runs = strip_runs(runs)
    n = len(prefix)
    out = []
    for t, it, ul in runs:
        if n >= len(t):
            n -= len(t); continue
        out.append([t[n:], it, ul]); n = 0
    return strip_runs(out)


def write_frontmatter():
    write_file(CH + '/preface.tex', frontmatter_chapter(list(range(13, 26)), 'Preface'))
    write_file(CH + '/introduction.tex', frontmatter_chapter([26, 27], 'Introduction'))
    # The original 1889 principles: intro text, facsimile pages, statement, epigraph
    intro = run([28])
    parts = [r'\fpchapter{The Original Fundamental Principles of 1889}']
    parts += [element_tex(e) for e in intro if e['kind'] != 'title']
    for i in range(1, 7):
        parts.append(r'\fullpageimage{images/facsimile/yearbook-1889-%d}' % i)
    parts.append('\\clearpage\n\\vspace*{\\fill}')
    parts += [element_tex(e) for e in run([35])]
    parts.append('\\vspace*{\\fill}')
    parts.append(r'\fpepigraph{“Thus saith the LORD, Stand ye in the ways, and see, and ask for the old paths, where is the good way, and walk therein, and ye shall find rest for your souls....”}{Jeremiah 6:16}')
    write_file(CH + '/principles-1889.tex', '\n\n'.join(parts))


if __name__ == '__main__':
    write_frontmatter()
    out = run(range(37, 641))
    files = principle_files(out)
    for name, els in files.items():
        body = render_principle(name, els)
        if name == 'closing':
            body += '\n\n' + r'\fpepigraph{“But this I confess unto thee, that after the way which they call heresy, so worship I the God of my fathers, believing all things which are written in the law and in the prophets.”}{Acts 24:14}'
        write_file(CH + '/' + name + '.tex', body)
        print(name, len(els), len(body))
