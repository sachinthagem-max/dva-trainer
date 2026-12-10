import json,re,sys
sys.path.insert(0,'/home/user/build')
from meta import WINGS,ROOMS,NEW_PAIRS,NEW_NUMS
from new_d1 import D1
from new_d2 import D2
from new_d34 import D3,D4
old=json.load(open('/home/user/build/old.json'))
rooms=[dict(id=r[0],wing=r[1],name=r[2],topic=r[3],anchor=r[4],skills=r[5]) for r in ROOMS]
RW={r['id']:r['wing'] for r in rooms}
cards=[]
for c in old['cards']:
    cards.append(dict(r=c['room'],q=c['q'],a=c['a'],t=c['trap'],y=c['why'],h=c['hook'],s=c['src'],n=0))
for (r,q,a,t,y) in D1+D2+D3+D4:
    assert r in RW, r
    cards.append(dict(r=r,q=q,a=a,t=t,y=y,h='',s='New (gap fill)',n=1))
for i,c in enumerate(cards):
    c['id']='k%d'%i
    c['m']=1 if 'you missed' in c['y'] else 0
    c['y']=c['y'].replace('  ← you missed this one','').strip()
    if c['t'] and c['t'].lower()==c['a'].lower(): c['t']=''
# old pair wing by keyword
def wing_of(txt):
    t=txt.lower()
    rules=[(4,'x-ray|cloudtrail|cloudwatch|flow log|scaling|backlog|shard|kcl|throughput|memory setting|cpu|health check|user data|metric|cross-zone|horizontal|429|504'),
           (2,'kms|sse|deny|iam|policy|cognito|authorizer|trust|boundary|scp|acl|security group|nacl|key|cert|secret|routing|cname|alias record|a record|ptr|geoloc|latency|weighted|failover'),
           (3,'deploy|rolling|immutable|blue|canary|linear|cloudformation|sam|cdk|ebextensions|stage|mappings|parameters|!ref|transform|codebuild|codecommit|codedeploy|stack|export'),
           (1,'.')]
    for w,p in rules:
        if re.search(p,t): return w
pairs=[]
for p in old['pairs']:
    pairs.append(dict(a=p['a'],b=p['b'],d=p['d'],w=wing_of(p['a']+' '+p['b']+' '+p['d']),n=0))
for a,b,d,w in NEW_PAIRS: pairs.append(dict(a=a,b=b,d=d,w=w,n=1))
nums=[]
for n in old['nums']: nums.append(dict(n=n['n'],d=n['d'],w=wing_of(n['d']),nw=0))
for n,d,w in NEW_NUMS: nums.append(dict(n=n,d=d,w=w,nw=1))
data=dict(wings=WINGS,rooms=rooms,cards=cards,pairs=pairs,nums=nums)
json.dump(data,open('/home/user/build/data.json','w'),ensure_ascii=False)
from collections import Counter
cw=Counter(RW[c['r']] for c in cards); ow=Counter(RW[c['r']] for c in cards if not c['n'])
print('cards',len(cards),'old by wing',dict(ow),'all by wing',dict(cw),'pairs',len(pairs),'nums',len(nums),'missed',sum(c['m'] for c in cards))
print(Counter(c['r'] for c in cards))
