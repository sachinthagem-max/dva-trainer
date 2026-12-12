import json,re,sys,glob,collections
import os;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from parse import parse,Q
from patterns import P
A,errs=parse(sorted(glob.glob(os.path.join(H,'ann','*.txt'))))
assert not errs and len(A)==390,errs
order=list(Q)
ann={}
for qid in order:
    a=A[qid]
    ann[qid]={'t':a['t'],'k':{str(i):v for i,v in a['k'].items()},'w':{str(i):v for i,v in a['w'].items()},'e':a['e']}
pats=[]
for name,kind,rx,cs,tip in P:
    r=re.compile(rx,0 if cs else re.I)
    ids=[];cnt=collections.Counter()
    for qid in order:
        a=A[qid]
        txt=' | '.join(p for p,_ in a['t'])+' | '+a['e'].split('→')[0]
        if r.search(txt):
            ids.append(qid)
            rhs=a['e'].split('→',1)[-1].strip()
            for i,phs in a['k'].items():
                cnt[re.sub(r'[`\'"]','',phs[0]).strip().lower()]+=1
    pats.append({'n':name,'k':kind,'tip':tip,'ids':ids,'top':cnt.most_common(5)})
pats.sort(key=lambda p:(p['k']=='s',-len(p['ids'])))
tpl=open(os.path.join(H,'spotter_template.html')).read()
data=json.dumps({'ann':ann,'pats':pats},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
out=tpl.replace('/*DATA*/null',data)
open(sys.argv[1],'w').write(out)
print('patterns',[(p['n'],len(p['ids'])) for p in pats])
cov=set(i for p in pats for i in p['ids']);print('covered',len(cov),'bytes',len(out))
