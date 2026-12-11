import json, re, glob, collections, sys, os
sys.argv=sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
P=json.load(open(os.path.join(os.environ.get('FP_WORK', 'work'), 'lines.json')))
SKIP={237,615,616,407,408,310,29,30,31,32,33,34}
def words(s):
    s=s.replace('\xad','').replace('\u2028',' ')
    return re.findall(r"[A-Za-z0-9’']+", s)
src=collections.Counter()
for p in P:
    pn=p['page']
    if pn<13 or pn>640 or pn in SKIP: continue
    for l in p['lines']:
        t=l['text']
        if l['font']=='M' and l['y']<46: continue
        if l['color']=='0069a8' and l['font']=='R' and l['size']==12: continue
        if l['font']=='OS': continue
        src.update(words(t))
tex=collections.Counter()
for f in glob.glob(REPO + '/lang/en/chapters/*.tex'):
    s=open(f).read()
    s=re.sub(r'\\(textit|underline|textbf|textgreek|future|signature|source|note|smallpara|yearbooknote|sourcegroup|clause|subclause|fpchapter|introsection|comparisonsection|prophecysection|prophecysectionnote|prophecyrow|fpepigraph)\b','',s)
    s=re.sub(r'\\(principle)\{\d+\}\{[^}]*\}','',s)
    s=re.sub(r'\\[a-zA-Z]+(\[[^\]]*\])?(\{(images|lang)[^}]*\})?','',s)
    tex.update(words(s))
miss=src-tex; extra=tex-src
print('src words',sum(src.values()),'tex words',sum(tex.values()))
print('missing',sum(miss.values()), miss.most_common(40))
print('extra',sum(extra.values()), extra.most_common(40))
