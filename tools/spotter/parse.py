import json,re,sys,glob
Q={q['id']:q for q in json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','..','questions.json')))}
def norm(s): return re.sub(r'\s+',' ',s).lower()
def parse(files):
    A={};cur=None;errs=[]
    for f in files:
        for ln in open(f,encoding='utf-8'):
            ln=ln.rstrip('\n')
            if not ln.strip(): continue
            if ln.startswith('@'):
                cur={'t':[],'k':{},'w':{},'e':''};A[ln[1:].strip()]=cur;continue
            tag,_,rest=ln.partition(' ')
            if tag=='t':
                for p in rest.split('|'):
                    ty,_,ph=p.strip().partition(':');cur['t'].append([ph.strip(),ty.strip()])
            elif tag=='k':
                for p in rest.split('|'):
                    i,_,ph=p.strip().partition(':');cur['k'][int(i)]=[x.strip() for x in ph.split('/') if x.strip()]
            elif tag=='w':
                for p in rest.split('|'):
                    i,_,ph=p.strip().partition(':');cur['w'][int(i)]=ph.strip()
            elif tag=='e': cur['e']=rest.strip()
            else: errs.append('badline '+ln)
    for qid,a in A.items():
        q=Q.get(qid)
        if not q: errs.append('noq '+qid);continue
        st=norm(q['s'])
        for ph,ty in a['t']:
            if ty not in 'rcs' or len(ty)!=1: errs.append(f'{qid} type {ty}')
            if norm(ph) not in st: errs.append(f'{qid} T miss: {ph}')
        if set(a['k'])!=set(q['a']): errs.append(f'{qid} k idx {sorted(a["k"])} vs {q["a"]}')
        for i,phs in a['k'].items():
            if i>=len(q['o']): continue
            for ph in phs:
                if norm(ph) not in norm(q['o'][i]): errs.append(f'{qid} K miss {i}: {ph}')
        want={i for i in range(len(q['o'])) if i not in q['a']}
        if set(a['w'])!=want: errs.append(f'{qid} w idx {sorted(a["w"])} vs {sorted(want)}')
        if not a['e']: errs.append(qid+' no eye')
        if not a['t']: errs.append(qid+' no triggers')
    return A,errs
if __name__=='__main__':
    A,e=parse(sorted(glob.glob(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'ann','*.txt'))))
    print(len(A),'annotated');print('\n'.join(e) or 'OK')
