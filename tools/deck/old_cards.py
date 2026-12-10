import json,re
W='/home/user/work/'
cards=[];pairs=[];nums=[]
def add(room,q,a,trap='',why='',hook='',src=''):
    cards.append(dict(room=room,q=q.strip(),a=a.strip(),trap=(trap or '').strip(),why=(why or '').strip(),hook=(hook or '').strip(),src=src))
# main palace
d=json.load(open(W+'main_deck.json'))
rm={'obs':'d4-obs','scale':'d4-scale','lambda':'d4-perf','api':'d1-api','ec2':'d4-ec2'}
for c in d['cards']:
    r=rm[c['room']]
    if c['room']=='scale' and re.search(r'Kinesis|PutRecords|shard|KCL',c['trigger']+c['picks'][0],re.I): r='d1-msg'
    if c['room']=='api' and re.search(r'SAR|Marketplace|Service Catalog|Pre-built',c['trigger']+c['picks'][0]): r='d3-iac'
    add(r,c['trigger'],c['picks'][0],c['traps'][0] if c['traps'] else '',c['why']['text'] if c.get('why') else '',c.get('hook',''),'Main palace')
for p in d['PAIRS']: pairs.append(dict(a=p[0],b=p[1],d=p[2],w=4 if 'X-Ray' in p[0]+p[1] or 'CloudTrail' in p[0] or 'scaling' in p[0].lower() else 1))
for n in d['NUMS']: nums.append(dict(n=n[0],d=n[1]))
# security
s=json.load(open(W+'sec_data.json'))
srm={'kms':'d2-kms','s3':'d2-kms','iam':'d2-iam','audit':'d2-audit','auth':'d2-auth','secrets':'d2-secrets','net':'d2-net','compute':'d4-ec2'}
for t in s['T']:
    for r in t['rows']:
        room=srm[t['id']]
        if t['id']=='compute' and re.search('Lambda|alias|version',r[0]+r[1],re.I): room='d3-lambda'
        key=r[5] if len(r)>5 else ''
        why=s['KC'].get(key,'') if key else ''
        add(room,r[0],r[1],r[3],why,r[2],'Security palace')
for p in s['PAIRS']: pairs.append(dict(a=p[0],b=p[1],d=p[2],w=2))
for n in s['NUMS']: nums.append(dict(n=n[0],d=n[1]))
# deployment
dep=json.load(open(W+'dep.json')); R=json.load(open(W+'depR.json'))['R']
drm={'pol':'d3-eb','env':'d3-eb','cfn':'d3-iac','samcdk':'d3-iac','code':'d3-cicd'}
for r in R:
    t,tr,pk,hk,nt,rf,k=(r+['']*7)[:7]
    why=dep['KEYS'].get(k,'') if k else ''
    add(drm[t],tr,pk,nt,why,hk if isinstance(hk,str) else '','Deployment palace')
for p in dep['PAIRS']: pairs.append(dict(a=p[0],b=p[1],d=p[2],w=3))
for n in dep['NUMS']: nums.append(dict(n=n[0],d=n[1]))
# mapping guide
m=json.load(open(W+'map.json')); R=json.load(open(W+'mapR.json'))['R']
for r in R:
    t,tr,ans,hk,trap,rf,note=(r+['']*7)[:7]
    room={'dns':'d2-net','lb':'d4-scale','data':'d1-ddb','sqs':'d1-msg','iac':'d3-iac','api':'d1-api','iam':'d2-iam','cost':'d4-perf'}.get(t)
    if t=='data' and re.search(r'RDS|Multi-AZ|replica|Memcached|Redis|SQL',tr+ans) and not re.search('DynamoDB|idempot|duplicate',tr+ans,re.I): room='d1-data'
    if t=='deploy': room='d3-lambda' if re.search('Lambda|SAM|CodeDeploy',tr+ans) else 'd3-eb'
    if t=='api' and re.search('stage|Deployment|snapshot|beta|alias',tr+ans,re.I) and not re.search('cache',tr+ans,re.I): room='d3-test'
    if t=='cost' and re.search('EFS|Fargate|Docker|Bind|Storage Gateway',tr+ans): room='d3-containers'
    why=m['NOTES'].get(note,['','',''])[2] if note else ''
    add(room,tr,ans,trap,why,hk,'Quick mapping guide')
for p in m['PAIRS']: pairs.append(dict(a=p[0],b=p[1],d=p[2],w=0))
for n in m['NUMS']: nums.append(dict(n=n[0],d=n[1]))
# dedupe by normalized q
seen=set();out=[]
for c in cards:
    k=re.sub(r'\W+','',c['q'].lower())
    if k in seen: continue
    seen.add(k);out.append(c)
ps=set();po=[]
for p in pairs:
    k=frozenset([p['a'].lower(),p['b'].lower()])
    if k in ps: continue
    ps.add(k);po.append(p)
ns=set();no=[]
for n in nums:
    k=n['n'].lower()+n['d'][:15].lower()
    if k in ns: continue
    ns.add(k);no.append(n)
json.dump(dict(cards=out,pairs=po,nums=no),open('/home/user/build/old.json','w'),indent=0)
from collections import Counter
print(len(cards),len(out),len(po),len(no)); print(Counter(c['room'] for c in out))
