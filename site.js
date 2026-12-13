/* DVA-C03 study site: shared navigation, daily log, streak and account sync.
   Every page keeps its own state in localStorage (works offline, per browser).
   When the viewer is signed in, each tracked key is also kept in the artifact's
   private per-user storage and merged across devices. */
(function(){
"use strict";
var KEYS=["dva-palace-v1","dva-exam-v1","dva-spotter-v1","dva-playbook-v1","dva-site-log","dva-site-prefs"];
var META="dva-sync-meta";
var LS=null;try{LS=window.localStorage;LS.getItem("x")}catch(e){LS=null}
var origSet=LS?Storage.prototype.setItem:null;
function rawSet(k,v){if(!LS)return;try{origSet.call(LS,k,v)}catch(e){}}
function get(k){if(!LS)return null;try{return LS.getItem(k)}catch(e){return null}}
function parse(s){if(s==null)return null;try{return JSON.parse(s)}catch(e){return null}}
function pad(n){return String(n).padStart(2,"0")}
function dayKey(d){d=d||new Date();return d.getFullYear()+"-"+pad(d.getMonth()+1)+"-"+pad(d.getDate())}
function addDays(k,n){var p=k.split("-").map(Number);return dayKey(new Date(p[0],p[1]-1,p[2]+n))}
function isObj(x){return x!==null&&typeof x==="object"&&!Array.isArray(x)}

/* ---------- page identity ---------- */
var pm=document.querySelector('meta[name="dva-page"]');
var PAGE=pm?pm.getAttribute("content"):"page";
var PAGE_KEYS=pm&&pm.getAttribute("data-keys")?pm.getAttribute("data-keys").split(/\s+/).filter(Boolean):[];
var bootRaw={};KEYS.forEach(function(k){bootRaw[k]=get(k)});
var wroteSinceBoot={};

/* ---------- meta: local reset stamps ---------- */
function meta(){var m=parse(get(META));return isObj(m)?m:{r:{}}}
function setMeta(m){rawSet(META,JSON.stringify(m))}

/* ---------- merge rules ---------- */
function count(e){if(!isObj(e))return -1;return typeof e.n==="number"?e.n:typeof e.seen==="number"?e.seen:0}
function mergeCards(l,r){var o={},k;for(k in r)o[k]=r[k];for(k in l){if(!(k in r)||count(l[k])>=count(r[k]))o[k]=l[k]}return o}
function mergeNewest(l,r){var o={},k;for(k in r)o[k]=r[k];for(k in l){if(!(k in r)||!isObj(r[k])||(isObj(l[k])&&(+l[k].t||0)>=(+r[k].t||0)))o[k]=l[k]}return o}
function deep(l,r){
 if(!isObj(l))return r===undefined?l:(l===undefined||l===null?r:l);
 if(!isObj(r))return l;
 var o={},k;
 for(k in r)o[k]=r[k];
 for(k in l){
  if(!(k in r)){o[k]=l[k];continue}
  if((k==="cards"||k==="c")&&isObj(l[k])&&isObj(r[k]))o[k]=mergeCards(l[k],r[k]);
  else if(k==="missed"&&isObj(l[k])&&isObj(r[k]))o[k]=mergeNewest(l[k],r[k]);
  else if(typeof l[k]==="number"&&typeof r[k]==="number")o[k]=Math.max(l[k],r[k]);
  else if(isObj(l[k])&&isObj(r[k]))o[k]=deep(l[k],r[k]);
  else o[k]=l[k];
 }
 return o;
}
function isBlank(k,o){
 if(!isObj(o))return false;
 var cards=o.cards||o.c,days=o.days||o.log;
 if(!isObj(cards)||Object.keys(cards).length)return false;
 if(isObj(days))for(var d in days)if(days[d])return false;
 return true;
}
/* returns merged raw string given local raw + localReset and remote {v,r} */
function mergeRaw(k,lraw,lr,rv,rr){
 lr=lr||0;rr=rr||0;
 if(rv==null)return lraw;
 if(lraw==null)return rv;
 if(rr>lr)return rv;          /* other device reset after our data */
 if(lr>rr)return lraw;        /* we reset after the remote data */
 var a=parse(lraw),b=parse(rv);
 if(!a)return rv;if(!b)return lraw;
 return JSON.stringify(deep(a,b));
}

/* ---------- local write hook ---------- */
if(LS){
 Storage.prototype.setItem=function(k,v){
  origSet.call(this,k,v);
  if(this===LS&&KEYS.indexOf(k)>=0){
   wroteSinceBoot[k]=1;
   if(isBlank(k,parse(v))&&k!=="dva-site-log"){var m=meta();m.r=m.r||{};m.r[k]=Date.now();setMeta(m)}
   schedulePush(k);
   emit();
  }
 };
}

/* ---------- daily log ---------- */
function log(){var o=parse(get("dva-site-log"));if(!isObj(o))o={};if(!isObj(o.days))o.days={};return o}
function logVisit(){
 if(!LS||PAGE==="page")return;
 var o=log(),t=dayKey();var d=o.days[t]||(o.days[t]={});d[PAGE]=(d[PAGE]||0)+1;o.last=o.last||{};o.last[PAGE]=Date.now();
 LS.setItem("dva-site-log",JSON.stringify(o));
}

/* ---------- stats shared by nav and home ---------- */
var DOM={DEV:{w:30,name:"Development with AWS Services",total:139},SEC:{w:26,name:"Security",total:79},DEP:{w:22,name:"Testing and Deployment",total:65},TRO:{w:22,name:"Troubleshooting and Optimization",total:107}};
function examStats(x){
 var by={},id,d,seen=0,ok=0,open=0,score=0,enough=true;
 for(d in DOM)by[d]={n:0,ok:0,total:DOM[d].total,w:DOM[d].w,name:DOM[d].name};
 if(isObj(x.cards))for(id in x.cards){var c=x.cards[id];if(!isObj(c)||!by[c.d])continue;seen++;by[c.d].n++;if(c.ok){by[c.d].ok++;ok++}}
 if(isObj(x.missed))for(id in x.missed){var m=x.missed[id];if(isObj(m)&&!m.g)open++}
 for(d in by){var b=by[d];b.acc=b.n?100*b.ok/b.n:0;if(b.n<10)enough=false;score+=b.w*b.acc/100}
 var mocks=[];if(isObj(x.attempts))for(id in x.attempts){var a=x.attempts[id];if(isObj(a)&&a.mode==="mock")mocks.push(a)}
 mocks.sort(function(a,b){return(a.ts||0)-(b.ts||0)});
 var last2=mocks.slice(-2),gate=last2.length===2&&last2.every(function(a){return(a.pct||0)>=80});
 return{days:isObj(x.days)?x.days:{},seen:seen,ok:ok,open:open,by:by,score:score,enough:enough,mocks:mocks,gate:gate};
}
function numKey(n){var d=new Date(n*864e5);return d.getUTCFullYear()+"-"+pad(d.getUTCMonth()+1)+"-"+pad(d.getUTCDate())}
function todayNum(){var d=new Date();return Math.floor((d-d.getTimezoneOffset()*6e4)/864e5)}
function decks(){
 var p=parse(get("dva-palace-v1"))||{},tn=todayNum(),m=0,l=0,due=0,n=0,days={};
 if(isObj(p.c))for(var id in p.c){var e=p.c[id];if(!isObj(e)||!(e.b>0))continue;n++;if(e.b>=4)m++;else l++;if(e.due<=tn)due++}
 if(isObj(p.log))for(var k in p.log)days[numKey(+k)]=p.log[k];
 var sp=parse(get("dva-spotter-v1"))||{},pb=parse(get("dva-playbook-v1"))||{};
 return{palace:{days:days,seen:n,mastered:m,learning:l,due:due},exam:examStats(parse(get("dva-exam-v1"))||{}),spotter:{days:isObj(sp.days)?sp.days:{}},playbook:{days:isObj(pb.days)?pb.days:{}}};
}
function activity(){
 var D=decks(),out={};
 ["palace","exam","spotter","playbook"].forEach(function(s){var days=D[s].days;for(var k in days){var n=+days[k]||0;if(n>0){out[k]=out[k]||{total:0};out[k][s]=(out[k][s]||0)+n;out[k].total+=n}}});
 return out;
}
function streaks(act){
 act=act||activity();var t=dayKey(),cur=0,d=act[t]?t:addDays(t,-1);
 while(act[d]){cur++;d=addDays(d,-1)}
 var keys=Object.keys(act).sort(),best=0,run=0,prev=null;
 keys.forEach(function(k){run=prev&&addDays(prev,1)===k?run+1:1;if(run>best)best=run;prev=k});
 return{current:cur,best:Math.max(best,cur),today:act[t]?act[t].total:0,doneToday:!!act[t]};
}

/* ---------- sync ---------- */
var SYNC={state:LS?"local":"none",col:null};
var queue=Promise.resolve(),pending={},timer=null;
function setStatus(s){SYNC.state=s;emit()}
function withTimeout(p,ms){return Promise.race([p,new Promise(function(_,rej){setTimeout(function(){rej(new Error("timeout"))},ms)})])}
function fetchRemote(k){
 return withTimeout(SYNC.col.doc(k).get(),10000).then(function(s){
  var fc=s&&s.metadata&&s.metadata.fromCache;
  if(s&&s.exists){var d=s.data()||{};return{v:typeof d.v==="string"?d.v:null,r:+d.r||0,cache:fc}}
  return{v:null,r:0,cache:fc,none:true};
 });
}
function syncKey(k,fromLoad){
 return fetchRemote(k).then(function(rem){
  if(rem.none&&rem.cache)return false; /* unsure: don't overwrite what may exist */
  var m=meta();m.r=m.r||{};var lr=m.r[k]||0;
  var lraw=get(k);var merged=mergeRaw(k,lraw,lr,rem.v,rem.r);
  var changed=false;
  if(rem.r>lr){m.r[k]=rem.r;setMeta(m)}
  if(merged!=null&&merged!==lraw){rawSet(k,merged);changed=true}
  var r=Math.max(lr,rem.r);
  if(merged!=null&&(merged!==rem.v||r!==rem.r))return withTimeout(SYNC.col.doc(k).set({v:merged,r:r,t:Date.now()}),10000).then(function(){return changed});
  return changed;
 });
}
function schedulePush(k){
 pending[k]=1;if(!SYNC.col)return;
 clearTimeout(timer);timer=setTimeout(flush,1500);
}
function flush(){
 if(!SYNC.col)return queue;
 var ks=Object.keys(pending);pending={};if(!ks.length)return queue;
 setStatus("syncing");
 ks.forEach(function(k){queue=queue.then(function(){return syncKey(k)}).catch(function(){pending[k]=1})});
 queue=queue.then(function(){setStatus(Object.keys(pending).length?"error":"synced")});
 return queue;
}
document.addEventListener("visibilitychange",function(){if(document.visibilityState==="hidden")flush()});
function startSync(){
 var c=window.claude;
 if(!LS||!c||typeof c.use!=="function"){bootNow();return}
 setStatus("connecting");
 var gate=setTimeout(bootNow,3000);
 Promise.all([c.use("db"),c.use("user")]).then(function(x){
  var db=x[0],user=x[1];if(!db||!user){setStatus("local");bootNow();return}
  return withTimeout(user.id(),10000).then(function(id){
   if(!id){setStatus("local");bootNow();return}
   SYNC.col=db.collection("data/users/"+id);
   setStatus("syncing");
   /* 1: read every key in parallel and merge into this browser before the page starts */
   return Promise.all(KEYS.map(function(k){return fetchRemote(k).then(function(r){return[k,r]},function(){return[k,null]})})).then(function(list){
    var changedKeys=[];
    list.forEach(function(e){
     var k=e[0],rem=e[1];
     if(!rem){pending[k]=1;return}
     if(rem.none&&rem.cache)return;
     var m=meta();m.r=m.r||{};var lr=m.r[k]||0;var lraw=get(k);
     var merged=mergeRaw(k,lraw,lr,rem.v,rem.r);
     if(rem.r>lr){m.r[k]=rem.r;setMeta(m)}
     if(merged!=null&&merged!==lraw){rawSet(k,merged);changedKeys.push(k)}
     if(merged!=null&&(merged!==rem.v||Math.max(lr,rem.r)!==rem.r))pending[k]=1;
    });
    var late=booted;
    clearTimeout(gate);bootNow();
    window.dispatchEvent(new CustomEvent("dva-sync",{detail:{changed:changedKeys}}));
    /* 2: write back whatever the account was missing */
    flush().then(function(){if(!Object.keys(pending).length)setStatus("synced")});
    if(!Object.keys(pending).length)setStatus("synced");
    if(late){
     var mine=changedKeys.filter(function(k){return PAGE_KEYS.indexOf(k)>=0});
     if(mine.length){
      if(mine.every(function(k){return !wroteSinceBoot[k]}))location.reload();
      else banner();
     }
    }
   });
  });
 }).catch(function(){setStatus("local");bootNow()});
}
var booted=false,bootFns=[];
function bootNow(){if(booted)return;booted=true;var f=bootFns;bootFns=[];f.forEach(run)}
function run(fn){try{fn()}catch(e){setTimeout(function(){throw e})}}
function boot(fn){if(booted)run(fn);else bootFns.push(fn)}

/* ---------- UI: nav + banner ---------- */
var css=".dva-nav{font:500 14px/1.3 Inter,system-ui,sans-serif;background:light-dark(#0d0f1a,#05060c);color:#fff;position:relative;z-index:50}"+
".dva-nav .in{max-width:1240px;margin:0 auto;padding:6px max(4vw,16px);display:flex;align-items:center;gap:6px 14px;flex-wrap:wrap}"+
".dva-nav .brand{font:700 15px 'Space Grotesk',Inter,sans-serif;color:#fff;text-decoration:none;margin-right:6px;display:flex;align-items:center;gap:8px;min-height:40px}"+
".dva-nav .brand i{width:22px;height:22px;border-radius:6px;background:#3a1fd1;display:inline-grid;place-items:center;font-style:normal;font-size:12px}"+
".dva-nav nav{display:flex;gap:2px;overflow-x:auto;flex:1 1 auto;scrollbar-width:none}"+
".dva-nav nav a{flex:none;color:#d8d9e6;text-decoration:none;padding:0 10px;min-height:40px;display:inline-flex;align-items:center;border-radius:8px}"+
".dva-nav nav a:hover{background:#ffffff1a;color:#fff}.dva-nav nav a[aria-current=page]{background:#ffffff26;color:#fff}"+
".dva-nav .st{display:flex;align-items:center;gap:10px;margin-left:auto;font-size:13px;color:#d8d9e6;white-space:nowrap}"+
".dva-nav .fl{display:inline-flex;align-items:center;gap:4px;font:700 15px 'Space Grotesk',Inter,sans-serif;color:#fff}"+
".dva-nav .fl svg{width:16px;height:16px}.dva-nav .fl.off{opacity:.55}"+
".dva-nav .dot{width:8px;height:8px;border-radius:50%;display:inline-block;background:#8b8fa6;margin-right:5px}"+
".dva-nav .dot.ok{background:#5cd18a}.dva-nav .dot.busy{background:#ffe14d}.dva-nav .dot.err{background:#ff6e64}"+
".dva-nav a:focus-visible{outline:3px solid #ffe14d;outline-offset:1px}"+
".dva-banner{position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:60;background:#0d0f1a;color:#fff;border-radius:12px;padding:10px 12px 10px 16px;display:flex;gap:12px;align-items:center;font:14px Inter,system-ui,sans-serif;box-shadow:0 6px 24px #0005;max-width:calc(100vw - 24px)}"+
".dva-banner button{min-height:40px;border-radius:8px;border:0;padding:0 14px;font:600 14px Inter,sans-serif;cursor:pointer;background:#ffe14d;color:#0d0f1a}.dva-banner button.x{background:transparent;color:#fff}"+
"@media(max-width:640px){.dva-nav .st .sy{display:none}}";
var LINKS=[["home","index.html","Home"],["palace","palace.html","Memory palace"],["guide","guide.html","80/20 guide"],["gaps","gaps.html","Gap analysis"],["spotter","spotter.html","Keyword spotter"],["playbook","playbook.html","Playbook"],["exam","exam.html","Exam mode"]];
var FLAME='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3.5 2-4.5 0 2 1 3 2 3 0-3-1-6 1-9.5z" fill="#ffb02e"/><path d="M12 13c1 1.5 2 2.3 2 3.6a2 2 0 0 1-4 0c0-1.2.9-2.1 2-3.6z" fill="#ffe14d"/></svg>';
var navEl=null;
function statusText(){return{none:"Progress can't be saved here",local:"Saved in this browser",connecting:"Connecting…",syncing:"Saving to your account…",synced:"Saved to your account",error:"Sync paused, saved in this browser"}[SYNC.state]||""}
function statusDot(){return{synced:"ok",syncing:"busy",connecting:"busy",error:"err"}[SYNC.state]||""}
function renderNav(){
 if(!navEl)return;var s=streaks();
 navEl.querySelector(".st").innerHTML='<span class="sy"><span class="dot '+statusDot()+'"></span>'+statusText()+'</span><span class="fl'+(s.doneToday?"":" off")+'" title="'+(s.doneToday?"Practised today":"Practise today to keep the streak")+'" aria-label="'+s.current+' day streak">'+FLAME+s.current+'</span>';
}
function mountNav(){
 if(navEl||!document.body)return;
 var st=document.createElement("style");st.textContent=css;document.head.appendChild(st);
 navEl=document.createElement("div");navEl.className="dva-nav";
 navEl.innerHTML='<div class="in"><a class="brand" href="index.html"><i>C03</i>DVA study</a><nav aria-label="Site">'+LINKS.map(function(l){return'<a href="'+l[1]+'"'+(l[0]===PAGE?' aria-current="page"':'')+'>'+l[2]+'</a>'}).join("")+'</nav><div class="st" aria-live="polite"></div></div>';
 document.body.insertBefore(navEl,document.body.firstChild);
 renderNav();
}
function banner(){
 if(document.querySelector(".dva-banner"))return;
 var b=document.createElement("div");b.className="dva-banner";b.setAttribute("role","status");
 b.innerHTML='<span>Progress from another device was merged in.</span><button type="button">Reload to see it</button><button type="button" class="x" aria-label="Dismiss">✕</button>';
 b.querySelector("button").onclick=function(){location.reload()};b.querySelector(".x").onclick=function(){b.remove()};
 document.body.appendChild(b);
}
var evT=null;function emit(){clearTimeout(evT);evT=setTimeout(function(){renderNav();window.dispatchEvent(new Event("dva-change"))},50)}

window.DVA={boot:boot,dayKey:dayKey,addDays:addDays,decks:decks,activity:activity,streaks:streaks,log:log,sync:SYNC,flush:flush,parse:parse,_merge:mergeRaw,_isBlank:isBlank,statusText:statusText};

function init(){mountNav();logVisit();startSync()}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
