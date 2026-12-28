(()=>{"use strict";
const $=id=>document.getElementById("oq-"+id), get=(k)=>{try{return localStorage.getItem(k)}catch{return null}},set=(k,v)=>{try{localStorage.setItem(k,v)}catch{}};
let bank, key, state, tick;
const openPads=new Set();
function save(){set(key,JSON.stringify(state));}
function notation(text){return window.ObjectiveNotation?.fragment(text)??document.createTextNode(text);}
function notationNode(tag,text,cls){const n=node(tag,null,cls);n.append(notation(text));return n;}
function node(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;}
function update(){
 const total=bank.items.length,count=bank.items.filter(q=>Number.isInteger(state.answers[q.id])).length;
 $("count").textContent=count+" / "+total+" 응답";$("progress").value=count;
 const secs=Math.max(0,Math.ceil((state.deadline-Date.now())/1000));$("timer").textContent=secs===0&&!state.ended?"시간 초과 · 계속 풀이":String(Math.floor(secs/60)).padStart(2,"0")+":"+String(secs%60).padStart(2,"0");
 // Time is advisory. Only explicit form submission reveals answers.
}
function render(){
 const list=$("items");list.replaceChildren();
 for(const [num,q] of bank.items.entries()){
  const selected=state.answers[q.id];
  const f=node("fieldset",null,"question oq-question"),l=node("legend",null,"oq-legend");
  f.dataset.key=bank.edition+":"+q.id;
  l.append(node("span",q.group==="pe"?"기술사":"화재안전기준","badge"),notation((num+1)+". "+q.stem));f.append(l);
  q.options.forEach((txt,k)=>{
   const la=node("label",null,"choice"),inpt=node("input");inpt.type="radio";inpt.name=q.id;inpt.value=String(k);inpt.checked=selected===k;
   inpt.addEventListener("change",()=>{state.answers[q.id]=k;save();update();});la.append(inpt,notationNode("span",(k+1)+". "+txt,"oq-choice-text"));f.append(la);
  });
  const pad=node("details",null,"oq-scratch"), summary=node("summary","필기 공간"), surface=node("div",null,"oq-scratchpad");
  pad.open=openPads.has(q.id);
  pad.addEventListener("toggle",()=>{if(!pad.isConnected)return;if(pad.open)openPads.add(q.id);else openPads.delete(q.id);state.openPads=[...openPads];save();});
  pad.append(summary,surface);f.append(pad);list.append(f);
 }
 paintGrades();
}
// Grade feedback has its own layout and ink anchor. Never alter the prompt's
// text, field geometry or scratchpad/option nodes on grade/resume.
function paintGrades(){
 const list=$("items");
 list.querySelectorAll(".oq-review-panel").forEach(p=>p.remove());
 const fields=list.querySelectorAll("fieldset.oq-question");
 bank.items.forEach((q,i)=>{
  const f=fields[i];if(!f)return;
  const selected=state.answers[q.id],answered=Number.isInteger(selected),right=answered&&selected===q.answer;
  f.classList.remove("oq-graded-correct","oq-graded-wrong","oq-graded-unanswered");
  f.querySelectorAll(".choice").forEach((la,k)=>{
   const input=la.querySelector("input");input.checked=selected===k;input.disabled=state.ended;
   la.classList.toggle("good",state.ended&&k===q.answer);la.classList.toggle("bad",state.ended&&k===selected&&!right);
  });
  if(!state.ended)return;
  f.classList.add(right?"oq-graded-correct":answered?"oq-graded-wrong":"oq-graded-unanswered");
  const review=node("div",null,"oq-review-panel "+(right?"oq-review-correct":"oq-review-wrong"));
  review.dataset.key=f.dataset.key+"::review";review.dataset.inkPrompt=q.stem;
  const h=node("div",null,"oq-review-head");
  h.append(node("strong",right?"✓ 정답":answered?"✕ 오답":"✕ 미응답 · 오답 처리","oq-question-status"),
           node("span","내 답: "+(answered?(selected+1)+"번":"미응답")+" · 정답: "+(q.answer+1)+"번","oq-review-answers"));
  review.append(h);
  const n=notationNode("p","해설: "+q.explain,"note");
  if(q.source){n.append(document.createElement("br"));const a=node("a",q.source.label);a.href=q.source.url;a.target="_blank";a.rel="noopener noreferrer";n.append(a);}
  review.append(n);f.after(review);
 });
 $("form").querySelector(".submit").hidden=state.ended;
}
function end(focus){
 if(!state.ended)state.endReason="manual";state.ended=true;if(!state.completedAt)state.completedAt=Date.now();save();clearInterval(tick);
 if($("items").querySelector("fieldset.oq-question"))paintGrades();else render();
 update();$("results").hidden=false;
 const peTotal=bank.items.filter(q=>q.group==="pe").length,nfTotal=bank.items.filter(q=>q.group==="nf").length;
 const all=bank.items.filter(q=>state.answers[q.id]===q.answer),unanswered=bank.items.filter(q=>!Number.isInteger(state.answers[q.id])).length;
 $("score").textContent=all.length+" / 50 정답 · 오답 "+(50-all.length)+" (미응답 "+unanswered+" 포함) · 기술사 "+all.filter(q=>q.group==="pe").length+"/"+peTotal+" · 화재안전기준 "+all.filter(q=>q.group==="nf").length+"/"+nfTotal;
 if(focus)$("results-title").focus();
}
function focusFirstQuestion(){
 const legend=$("items").querySelector("legend");if(!legend)return;
 legend.tabIndex=-1;legend.focus({preventScroll:true});
 legend.scrollIntoView({block:"start",behavior:"instant"});
}
function open(moveFocus=false,preserve=false){
 $("start").hidden=true;$("tracker").hidden=false;$("form").hidden=false;
 if(state.ended){end(false);return;}
 clearInterval(tick);if(preserve&&$("items").querySelector("fieldset.oq-question"))paintGrades();else render();update();if(!state.ended){tick=setInterval(update,1000);if(moveFocus)focusFirstQuestion();}
}
$("start").addEventListener("click",()=>{state={deadline:Date.now()+25*60000,answers:{},ended:false};save();open(true);});
$("form").addEventListener("submit",e=>{e.preventDefault();if(!state.ended)end(true);});
$("reset").addEventListener("click",()=>{$("results").hidden=true;state={deadline:Date.now()+25*60000,answers:{},ended:false};save();open(true);});
// Legacy auto-graded attempts and voluntarily graded attempts can be reopened explicitly. Keep every selected answer and original deadline.
const resume=node("button","기존 답 유지하고 계속 풀기","primary");resume.type="button";resume.id="oq-resume";$("results").insertBefore(resume,$("reset"));resume.addEventListener("click",()=>{if(!state?.ended)return;state.ended=false;delete state.completedAt;delete state.endReason;save();$("results").hidden=true;open(false,true);});
const defaults={active:"w01-d01-r2",rounds:[
 {id:"w01-d01-r2",label:"제1강 · 연소의 성질과 반응식",file:"objective-w01-d01-r2.json"},
 {id:"2026-12-20-v1",label:"2026년 12월 20일 · 연습 회차",file:"objective-2026-12-20-v1.json"}
]};
function getJson(path){
 return fetch("data/"+path,{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("data");return r.json();});
}
function useCatalog(c){
 if(!Array.isArray(c?.rounds)||!c.rounds.length||!c.rounds.some(e=>e.id===c.active)||new Set(c.rounds.map(e=>e.id)).size!==c.rounds.length||
    new Set(c.rounds.map(e=>e.file)).size!==c.rounds.length||
    c.rounds.some(e=>!/^[-a-z0-9]+$/.test(e.id)||typeof e.label!=="string"||typeof e.file!=="string"||!/^objective-[-a-z0-9]+\.json$/.test(e.file)))throw Error("catalog");
 return c;
}
getJson("objective-rounds.json").then(useCatalog).catch(()=>defaults).then(async catalog=>{
 const params=new URLSearchParams(location.search), today=new Date(Date.now()+32400000).toISOString().slice(0,10);
 const dated=e=>e.date||e.id.match(/\d{4}-\d{2}-\d{2}/)?.[0]||(e.id==='w01-d01-r2'?'2026-12-20':'');
 const rows=catalog.rounds.filter(e=>(!dated(e)||dated(e)<=today)&&(!e.publishedAt||Date.parse(e.publishedAt)<=Date.now()));
 const day=params.get('date')||today, wanted=params.get('edition');
 // A fresh visit always targets today. Earlier published rounds remain reachable by explicit selection.
 const row=wanted?rows.find(e=>e.id===wanted):(rows.find(e=>dated(e)===day&&e.id===catalog.active)||rows.find(e=>dated(e)===day));
 const select=$("editions");
 for(const e of rows.slice().sort((a,b)=>dated(b).localeCompare(dated(a)))){const d=dated(e);const opt=node("option",(d?d.slice(5).replace('-','.')+' · ':'')+e.label);opt.value=e.id;select.append(opt);}
 select.disabled=false;
 select.addEventListener("change",()=>{let u=new URL(location.href);u.searchParams.set('edition',select.value);const d=dated(rows.find(e=>e.id===select.value));if(d)u.searchParams.set('date',d);else u.searchParams.delete('date');location.assign(u);});
 if(!row){const err=node("option","회차를 선택하세요");err.value="";err.disabled=true;select.prepend(err);select.value="";throw Error(day?'date unavailable':'round');}
 select.value=row.id;
 const packageData=await getJson(row.file);
 if(packageData.edition!==row.id)throw Error("edition mismatch");
 document.querySelectorAll('.ed-quiz a[href^="essay.html"]').forEach(a=>{if(dated(row))a.href='essay.html?date='+dated(row);});
 return {...packageData,displayLabel:row.label};
}).then(b=>{
 if(b.items?.length!==50||b.items.some(x=>x.group!=="pe"&&x.group!=="nf")||new Set(b.items.map(x=>x.id)).size!==50||b.items.some(x=>x.options.length!==4||new Set(x.options).size!==4||!Number.isInteger(x.answer)||x.answer<0||x.answer>3))throw Error("bad bank");
 const pills=document.querySelectorAll(".exam-round-meta li");if(pills.length>=2){pills[0].textContent="기술사 "+b.items.filter(q=>q.group==="pe").length+"문항";pills[1].textContent="화재안전기준 "+b.items.filter(q=>q.group==="nf").length+"문항";}
 bank=b;key="fq_objective_edition_"+b.edition;
 const date=/^(\d{4})-(\d{2})-(\d{2})(?:-|$)/.exec(String(b.edition));
 const label=date?date[1]+"년 "+Number(date[2])+"월 "+Number(date[3])+"일":"";
 $("round-date").textContent=b.displayLabel||[label,String(b.title||"").trim()||"연습 회차"].filter(Boolean).join(" · ");
 const scope=$("scope");
 if(typeof b.scope==="string"&&b.scope.trim()){scope.textContent=b.scope;scope.hidden=false;}
 document.title="객관식 50문제 · "+$("round-date").textContent+" · 소방패스";
 try{state=JSON.parse(get(key));if(!state||typeof state.deadline!=="number"||!state.answers)state=null;}catch{state=null;}
 $("data-status").textContent="";$("start").disabled=false;if(state){if(Array.isArray(state.openPads))state.openPads.forEach(id=>openPads.add(id));open();}
}).catch(e=>{
 const params=new URLSearchParams(location.search), today=new Date(Date.now()+32400000).toISOString().slice(0,10), day=params.get("date")||today;
 const pending=e.message==="date unavailable"&&!params.get("edition");
 if(pending){
   $("round-date").textContent=day+" · 미공개";
   $("data-status").textContent=day===today?(Date.now()<Date.parse(today+"T13:00:00+09:00")?"오늘 객관식은 13:00 공개 예정입니다.":"오늘 객관식 공개본을 확인 중입니다. 이전 회차는 날짜를 선택해 풀 수 있습니다."):"이 날짜에 공개된 객관식이 없습니다. 다른 날짜를 선택해 주세요.";
 }else{
   $("round-date").textContent="회차 정보 없음";
   $("data-status").textContent="문항을 불러오지 못했습니다. 페이지를 새로고침하거나 다른 회차를 선택해 주세요.";
 }
});
})();
