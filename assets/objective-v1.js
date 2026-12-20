(()=>{"use strict";
const $=id=>document.getElementById("oq-"+id), get=(k)=>{try{return localStorage.getItem(k)}catch{return null}},set=(k,v)=>{try{localStorage.setItem(k,v)}catch{}};
let bank, key, state, tick, wrongOnly=false;
const openPads=new Set();
function save(){set(key,JSON.stringify(state));}
function node(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;}
function update(){
 const total=bank.items.length,count=bank.items.filter(q=>Number.isInteger(state.answers[q.id])).length;
 $("count").textContent=count+" / "+total+" 응답";$("progress").value=count;
 const secs=Math.max(0,Math.ceil((state.deadline-Date.now())/1000));$("timer").textContent=String(Math.floor(secs/60)).padStart(2,"0")+":"+String(secs%60).padStart(2,"0");
 if(secs===0&&!state.ended)end($("form").contains(document.activeElement));
}
function render(){
 const list=$("items");list.replaceChildren();let visible=0;
 for(const [num,q] of bank.items.entries()){
  const selected=state.answers[q.id],isCorrect=selected===q.answer;if(state.ended&&wrongOnly&&isCorrect)continue;
  visible++;
  const f=node("fieldset",null,"question oq-question"),l=node("legend",null,"oq-legend");f.dataset.key=bank.edition+":"+q.id;l.append(node("span",q.group==="pe"?"기술사":"화재안전기준","badge"),document.createTextNode((num+1)+". "+q.stem));f.append(l);
  q.options.forEach((txt,k)=>{
   const la=node("label",null,"choice"),inpt=node("input");inpt.type="radio";inpt.name=q.id;inpt.value=String(k);inpt.checked=selected===k;inpt.disabled=state.ended;
   inpt.addEventListener("change",()=>{state.answers[q.id]=k;save();update();});la.append(inpt,node("span",(k+1)+". "+txt));
   if(state.ended){if(k===q.answer){la.classList.add("good");la.append(node("strong","정답"));}else if(k===selected)la.classList.add("bad");}
   f.append(la);
  });
  if(state.ended){const n=node("p","해설: "+q.explain,"note");if(q.source){n.append(document.createElement("br"));const a=node("a",q.source.label);a.href=q.source.url;a.target="_blank";a.rel="noopener noreferrer";n.append(a);}f.append(n);}
  const pad=node("details",null,"oq-scratch"), summary=node("summary","필기 공간"), surface=node("div",null,"oq-scratchpad");
  pad.open=openPads.has(q.id);
  pad.addEventListener("toggle",()=>{if(pad.open)openPads.add(q.id);else openPads.delete(q.id);});
  pad.append(summary,surface);f.append(pad);
  list.append(f);
 }
 if(visible===0)list.append(node("p","이번 시험에서 틀린 문제는 없습니다."));
 $("form").querySelector(".submit").hidden=state.ended;
}
function end(focus){
 state.ended=true;if(!state.completedAt)state.completedAt=Date.now();save();clearInterval(tick);render();update();$("results").hidden=false;
 const all=bank.items.filter(q=>state.answers[q.id]===q.answer);
 $("score").textContent=all.length+" / 50 정답 · 기술사 "+all.filter(q=>q.group==="pe").length+"/35 · 화재안전기준 "+all.filter(q=>q.group==="nf").length+"/15";
 if(focus)$("results-title").focus();
}
function focusFirstQuestion(){
 const legend=$("items").querySelector("legend");if(!legend)return;
 legend.tabIndex=-1;legend.focus({preventScroll:true});
 legend.scrollIntoView({block:"start",behavior:"instant"});
}
function open(moveFocus=false){
 $("start").hidden=true;$("tracker").hidden=false;$("form").hidden=false;
 if(state.ended){end(false);return;}
 render();update();if(!state.ended){tick=setInterval(update,1000);if(moveFocus)focusFirstQuestion();}
}
$("start").addEventListener("click",()=>{state={deadline:Date.now()+25*60000,answers:{},ended:false};save();open(true);});
$("form").addEventListener("submit",e=>{e.preventDefault();if(!state.ended)end(true);});
$("wrong").addEventListener("click",()=>{wrongOnly=!wrongOnly;$("wrong").setAttribute("aria-pressed",String(wrongOnly));$("wrong").textContent=wrongOnly?"전체 문제 보기":"틀린 문제만 보기";render();$("items").scrollIntoView({block:"start"});});
$("reset").addEventListener("click",()=>{wrongOnly=false;$("wrong").setAttribute("aria-pressed","false");$("wrong").textContent="틀린 문제만 보기";$("results").hidden=true;state={deadline:Date.now()+25*60000,answers:{},ended:false};save();open(true);});
const defaults={active:"w01-d01-r2",rounds:[
 {id:"w01-d01-r2",label:"제1강 · 연소의 성질과 반응식",file:"objective-w01-d01-r2.json"},
 {id:"2026-12-20-v1",label:"2026년 12월 20일 · 연습 회차",file:"objective-2026-12-20-v1.json"}
]};
function getJson(path){
 return fetch("data/"+path,{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("data");return r.json();});
}
function useCatalog(c){
 if(!Array.isArray(c?.rounds)||!c.rounds.length||!c.rounds.some(e=>e.id===c.active)||new Set(c.rounds.map(e=>e.id)).size!==c.rounds.length||
    c.rounds.some(e=>!/^[-a-z0-9]+$/.test(e.id)||typeof e.label!=="string"||e.file!=="objective-"+e.id+".json"))throw Error("catalog");
 return c;
}
getJson("objective-rounds.json").then(useCatalog).catch(()=>defaults).then(async catalog=>{
 const wanted=new URLSearchParams(location.search).get("edition")||catalog.active;
 const row=catalog.rounds.find(e=>e.id===wanted);
 const select=$("editions");
 for(const e of catalog.rounds){const opt=node("option",e.label);opt.value=e.id;select.append(opt);}
 select.disabled=false;
 select.addEventListener("change",()=>{let u=new URL(location.href);if(select.value===catalog.active)u.searchParams.delete("edition");else u.searchParams.set("edition",select.value);location.assign(u);});
 if(!row){const err=node("option","회차를 선택하세요");err.value="";err.disabled=true;select.prepend(err);select.value="";throw Error("round");}
 select.value=row.id;
 const packageData=await getJson(row.file);
 if(packageData.edition!==row.id)throw Error("edition mismatch");
 return {...packageData,displayLabel:row.label};
}).then(b=>{
 if(b.items?.length!==50||b.items.filter(x=>x.group==="pe").length!==35||b.items.filter(x=>x.group==="nf").length!==15||new Set(b.items.map(x=>x.id)).size!==50||b.items.some(x=>x.options.length!==4||new Set(x.options).size!==4||!Number.isInteger(x.answer)||x.answer<0||x.answer>3))throw Error("bad bank");
 bank=b;key="fq_objective_edition_"+b.edition;
 const date=/^(\d{4})-(\d{2})-(\d{2})(?:-|$)/.exec(String(b.edition));
 const label=date?date[1]+"년 "+Number(date[2])+"월 "+Number(date[3])+"일":"";
 $("round-date").textContent=b.displayLabel||[label,String(b.title||"").trim()||"연습 회차"].filter(Boolean).join(" · ");
 const scope=$("scope");
 if(typeof b.scope==="string"&&b.scope.trim()){scope.textContent=b.scope;scope.hidden=false;}
 document.title="객관식 50문제 · "+$("round-date").textContent+" · 소방패스";
 try{state=JSON.parse(get(key));if(!state||typeof state.deadline!=="number"||!state.answers)state=null;}catch{state=null;}
 $("data-status").textContent="";$("start").disabled=false;if(state)open();
}).catch(()=>{$("round-date").textContent="회차 정보 없음";$("data-status").textContent="문항을 불러오지 못했습니다. 페이지를 새로고침해 주세요."});
})();
