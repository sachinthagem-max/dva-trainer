import re,json,sys
txt=open(sys.argv[1],encoding='utf-8').read()
DM={'Development with AWS Services':'DEV','Security':'SEC','Deployment':'DEP','Troubleshooting and Optimization':'TRO'}
MARK={'Correct answer','Correct selection','Your answer is correct','Your selection is correct'}
WRONGMARK={'Your answer is incorrect','Your selection is incorrect'}
out=[];bad=[]
tests=re.split(r'\nPractice Test #(\d+) \(',txt)
for i in range(1,len(tests),2):
    tn=int(tests[i]);body=tests[i+1]
    parts=re.split(r'\nQuestion (\d+)(Correct|Incorrect|Skipped)\n',body)
    for j in range(1,len(parts),3):
        qn,st,b=parts[j],parts[j+1],parts[j+2]
        dm=re.search(r'\nDomain\n(.+)',b);d=DM.get(dm.group(1).strip(),'?') if dm else '?'
        pre,_,expl=b.partition('\nOverall explanation\n')
        expl=re.split(r'\nDomain\n',expl)[0].strip()
        lines=pre.split('\n');toks=[];flag=False;k=0
        while k<len(lines):
            l=lines[k]
            if l.strip().startswith('```'):
                blk=[l];k+=1
                while k<len(lines) and not lines[k].strip().startswith('```'):blk.append(lines[k]);k+=1
                if k<len(lines):blk.append(lines[k])
                toks.append(['\n'.join(blk).strip(),flag]);flag=False;k+=1;continue
            s=l.strip();k+=1
            if not s or s=='*':continue
            if s in MARK:flag=True;continue
            if s in WRONGMARK:continue
            toks.append([s,flag]);flag=False
        nsel=len(re.findall(r'\n(Correct selection|Your selection is correct)\n',pre))
        n=4 if nsel==0 else (6 if nsel==3 else 5)
        if len(toks)<n+1: bad.append((tn,qn,len(toks)));continue
        stem=toks[:-n];opts=toks[-n:]
        a=[x for x,(t,f) in enumerate(opts) if f]
        if not a or any(f for t,f in stem): bad.append((tn,qn,'mark',len(toks),n));continue
        out.append(dict(id=f'T{tn}Q{qn}',d=d,s='\n'.join(t for t,f in stem),o=[t for t,f in opts],a=a,x=expl,m=1 if st=='Incorrect' else 0))
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,separators=(',',':'))
from collections import Counter
print(len(out),Counter(q['d'] for q in out),'bad',len(bad),bad[:15])
