"""Build playbook.html: trigger -> answer rules measured against the 390 practice questions.
Usage: python3 build_playbook.py OUT.html   (run from anywhere; finds questions.json and the spotter annotations)
"""
import json,re,sys,os,glob,collections
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import rules as R

def find(*cands):
    for c in cands:
        p=os.path.normpath(os.path.join(H,c))
        if os.path.exists(p):return p
    raise SystemExit('not found: '+' or '.join(cands))
QP=find('../questions.json','../../questions.json')
ANN=find('../spotter-src/ann','../spotter/ann')
Q=json.load(open(QP));QI={q['id']:q for q in Q}
NEG=re.compile(r"\bNOT\b|\bEXCEPT\b|CANNOT|INCORRECT|\bnot (true|correct|supported|feasible|possible|valid)\b|does not help|is false")
NOTQ=[q['id'] for q in Q if NEG.search(q['s'])]
QM=[q for q in Q if q['id'] not in set(NOTQ)]  # measured set: flip questions invert every rule, so they are counted apart

def parse_ann(d):  # same format as the spotter's parse.py, read-only
    A={};cur=None
    for f in sorted(glob.glob(os.path.join(d,'*.txt'))):
        for ln in open(f,encoding='utf-8'):
            ln=ln.rstrip('\n')
            if not ln.strip():continue
            if ln.startswith('@'):cur={'t':[],'k':{},'w':{},'e':''};A[ln[1:].strip()]=cur;continue
            tag,_,rest=ln.partition(' ')
            if tag=='t':
                for p in rest.split('|'):ty,_,ph=p.strip().partition(':');cur['t'].append([ph.strip(),ty.strip()])
            elif tag=='k':
                for p in rest.split('|'):i,_,ph=p.strip().partition(':');cur['k'][int(i)]=[x.strip() for x in ph.split('/') if x.strip()]
            elif tag=='w':
                for p in rest.split('|'):i,_,ph=p.strip().partition(':');cur['w'][int(i)]=ph.strip()
            elif tag=='e':cur['e']=rest.strip()
    return A
A=parse_ann(ANN)
assert len(A)==len(Q),(len(A),len(Q))

def score(picks,ans):
    return len(set(picks)&set(ans))/max(len(picks),len(ans))

# ---------- trigger rules
rules=[];by_q=collections.defaultdict(list)
for (rid,grp,tl,srx,al,orx,acc,tip) in R.TRIGGERS:
    if rid in R.STEM_EXTRA:srx='(?:'+srx+')|(?:'+R.STEM_EXTRA[rid]+')'
    s=re.compile(srx,re.I);o=re.compile(orx,re.I)
    fires=[];dec=[];hits=[];traps=[];narrow=[];tot=0.0;dom=collections.Counter()
    for q in QM:
        if not s.search(q['s']):continue
        fires.append(q['id']);dom[q['d']]+=1
        picks=[i for i,t in enumerate(q['o']) if o.search(t)]
        if not picks or len(picks)==len(q['o']):continue
        dec.append(q['id']);sc=score(picks,q['a']);tot+=sc
        if set(picks)<=set(q['a']):hits.append(q['id'])
        elif set(picks)&set(q['a']):narrow.append([q['id'],picks])
        else:traps.append([q['id'],picks])
        if sc>0:by_q[q['id']].append((rid,sc))
    rel=round(100*tot/len(dec)) if dec else None
    rules.append(dict(id=rid,g=grp,t=tl,ans=al,tip=tip,acc=acc,f=len(fires),a=len(dec),h=len(hits),rel=rel,
        exp=round(tot,2),dom=dom.most_common(1)[0][0] if dom else '',doms=dict(dom),fires=fires,hits=hits,narrow=narrow,traps=traps))
RI={r['id']:r for r in rules}

# ---------- elimination
elim=[]
for (eid,srx,label,orx,why) in R.ELIM:
    s=re.compile(srx,re.I);o=re.compile(orx,re.I)
    qs=[];killed=0;wrong=0;bad=[]
    for q in QM:
        if not s.search(q['s']):continue
        ks=[i for i,t in enumerate(q['o']) if o.search(t)]
        if not ks or len(ks)==len(q['o']):continue
        qs.append(q['id']);killed+=len(ks);w=[i for i in ks if i not in q['a']];wrong+=len(w)
        if len(w)<len(ks):bad.append(q['id'])
    elim.append(dict(id=eid,label=label,why=why,f=len(qs),k=killed,w=wrong,acc=round(100*wrong/killed) if killed else None,ids=qs,bad=bad))

elim=[e for e in elim if e['f']]
# invented features: options the hand annotations tag as not existing at all
FAKE=re.compile(r"no such|doesn.t exist|not a thing|not a real|isn.t a command|not a valid|no such toggle",re.I)
fake=[]
for q in QM:
    for i,w in A[q['id']]['w'].items():
        if FAKE.search(w):fake.append([q['id'],i,w])
# ---------- duels / tie-breakers
duels=[]
for (did,title,ra,la,rb,lb,rule,fav) in R.DUELS:
    a=re.compile(ra,re.I);b=re.compile(rb,re.I);f=re.compile(fav,re.I) if fav else None
    rows=[]
    for q in Q:
        ia=[i for i,t in enumerate(q['o']) if a.search(t) and not b.search(t)]
        ib=[i for i,t in enumerate(q['o']) if b.search(t) and not a.search(t)]
        if not ia or not ib:continue
        wa=any(i in q['a'] for i in ia);wb=any(i in q['a'] for i in ib)
        fv=bool(f.search(q['s'])) if f else None
        rows.append([q['id'],'a' if wa and not wb else 'b' if wb and not wa else 'both' if wa else 'none',fv])
    c=collections.Counter(r[1] for r in rows)
    # how well the "favour A when the stem says X, else B" rule called it, on duels with exactly one winner
    called=[r for r in rows if r[1] in('a','b')]
    good=sum(1 for r in called if (r[2] and r[1]=='a') or (not r[2] and r[1]=='b'))
    duels.append(dict(id=did,t=title,la=la,lb=lb,rule=rule,n=len(rows),aw=c['a'],bw=c['b'],both=c['both'],none=c['none'],
        acc=round(100*good/len(called)) if called else None,called=len(called),ids=rows))

duels=[d for d in duels if d['aw']+d['bw']]
# ---------- traps: the trigger fired, its answer was on the page, and it was wrong
traps=[]
seen=set()
for r in sorted(rules,key=lambda r:-(r['rel'] or 0)):
    for qid,picks in r['traps']:
        if qid in seen or qid in R.TRAP_SKIP:continue
        seen.add(qid);a=A[qid]
        why=R.TRAP_NOTES.get(qid) or '; '.join(a['w'].get(i,'') for i in picks)
        traps.append(dict(q=qid,r=r['id'],p=picks,why=why,hand=qid in R.TRAP_NOTES,eye=a['e']))
traps.sort(key=lambda t:(not t['hand'],t['q']))

# ---------- 4-step worked examples
def last_sentence(s):
    parts=[p for p in re.split(r'(?<=[.?!])\s+|\n+',s.strip()) if p.strip()]
    return parts[-1] if parts else s
ELIMC=[(e[0],re.compile(e[1],re.I),re.compile(e[3],re.I),e[2]) for e in R.ELIM]
worked=[]
for qid,force,note in R.WORKED:
    q=QI[qid];a=A[qid]
    cands=sorted(by_q.get(qid,[]),key=lambda x:-x[1])
    rid=force or (cands[0][0] if cands else None)
    wrong=[i for i in range(len(q['o'])) if i not in q['a']]
    # the two weakest: options the elimination rules kill first, then the ones the trigger rule doesn't point at
    kill=[]
    for i in wrong:
        for eid,s,o,lab in ELIMC:
            if s.search(q['s']) and o.search(q['o'][i]):kill.append([i,lab]);break
    orx=re.compile([t[5] for t in R.TRIGGERS if t[0]==rid][0],re.I) if rid else None
    for i in wrong:
        if len(kill)>=2:break
        if any(k[0]==i for k in kill):continue
        if orx and orx.search(q['o'][i]):continue
        kill.append([i,None])
    for i in wrong:
        if len(kill)>=2:break
        if not any(k[0]==i for k in kill):kill.append([i,None])
    kill=[[i,lab,a['w'].get(i,'')] for i,lab,*_ in [k+[None] for k in kill[:2]]]
    worked.append(dict(q=qid,last=last_sentence(q['s']),con=[p for p,t in a['t'] if t in 'rc'],svc=[p for p,t in a['t'] if t=='s'],kill=kill,r=rid,note=note,eye=a['e']))

# ---------- drill pool: questions a trigger rule gets right (or narrows to the right pair)
drill={}
for qid,c in by_q.items():
    c=sorted(c,key=lambda x:(-x[1],-(RI[x[0]]['rel'] or 0),RI[x[0]]['f']))  # most specific trigger first on ties
    drill[qid]=[x[0] for x in c]

# ---------- cheat sheet: top 50 by expected right answers, then reliability
ranked=sorted([r for r in rules if r['a']],key=lambda r:(-r['exp'],-(r['rel'] or 0),-r['f']))
cheat=[r['id'] for r in ranked[:50]]

ann={qid:{'t':A[qid]['t'],'k':{str(i):v for i,v in A[qid]['k'].items()},'w':{str(i):v for i,v in A[qid]['w'].items()},'e':A[qid]['e']} for qid in QI}
data=dict(fake=fake,notq=NOTQ,nq=len(Q),elim=elim,duels=duels,traps=traps,worked=worked,drill=drill,cheat=cheat,ann=ann,
          rules=rules,groups=['Messaging','Data','Security','Compute','Monitor','Deploy','Network'])
if __name__=='__main__':
    tpl=open(os.path.join(H,'playbook_template.html'),encoding='utf-8').read()
    js=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    out=tpl.replace('/*DATA*/null',js)
    open(sys.argv[1],'w',encoding='utf-8').write(out)
    dec=[r for r in rules if r['a']]
    print('rules',len(rules),'deciding',len(dec),'drill pool',len(drill),'traps',len(traps),'elim',[(e['id'],e['f'],e['acc']) for e in elim])
    print('duels',[(d['id'],d['n'],d['aw'],d['bw'],d['acc']) for d in duels])
    print('worked',[(w['q'],w['r'],[k[0] for k in w['kill']]) for w in worked])
    print('bytes',len(out))
