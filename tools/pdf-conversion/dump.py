import pymupdf as fitz, sys, os
doc=fitz.open(os.environ.get('FP_PDF', 'book.pdf'))
ab={'MinionVariableConcept-Ro':'R','MinionVariableConcept-It':'I','MinionPro-Regular':'M','TrajanPro3-Semibold':'TS','TrajanPro3-Regular':'TR','TrajanPro3-ExtraLight':'TX','GreatVibes-Regular':'GV','TrajanPro3-Bold':'TB'}
for pn in map(int,sys.argv[1:]):
    p=doc[pn-1]; print('==== page',pn)
    for b in p.get_text('dict')['blocks']:
        if b['type']!=0: print('  [IMAGE]',b['bbox']); continue
        for l in b['lines']:
            sp=l['spans']
            out=''
            for s in sp:
                f=ab.get(s['font'],s['font'][:6])
                out+='{%s%g%s}%s'%(f,s['size'],'' if s['color']==0x231f20 else '#%06x'%s['color'],s['text'])
            print('%4d %5.1f %s'%(l['bbox'][0],sp[0]['origin'][1],out[:220]))
