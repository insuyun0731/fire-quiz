/* Practice layout based on HRDK Q-Net's 2026 published first-session answer
   sheet: 22 horizontal rows, left number/indent guides, double frame. No
   personal-information field, no official logo. Each page has its own ink key. */
(()=>{"use strict";
const wrap=document.getElementById("essayWrap");if(!wrap||window.FQEssayWriting)return;
window.FQEssayWriting=true;
const pageKey="fq_essay_writing_page_counts_v1";
let counts={};try{counts=JSON.parse(localStorage.getItem(pageKey)||"{}")||{}}catch{}
function save(){try{localStorage.setItem(pageKey,JSON.stringify(counts));return true}catch{return false}}
function mk(tag,cls,text){const x=document.createElement(tag);if(cls)x.className=cls;if(text!=null)x.textContent=text;return x}
const style=mk("style");style.textContent=`
.essay-writing-card{box-sizing:border-box;margin:0 0 1rem;padding:clamp(.3rem,1vw,.65rem);border:1px solid var(--line,#c9c4b6);border-radius:12px;background:var(--card,#fff);min-width:0}
.essay-writing-header{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;justify-content:space-between;margin-bottom:.55rem}
.essay-writing-header h3{margin:0;font-size:1rem}
.essay-writing-controls{display:flex;gap:.4rem;flex-wrap:wrap;margin:.3rem 0 .5rem}
.essay-writing-controls button,.essay-writing-add{font:inherit;min-height:44px;padding:.35rem .6rem;border:1px solid currentColor;border-radius:.4rem;background:transparent;color:inherit;cursor:pointer}
.essay-writing-controls button:disabled,.essay-writing-add:disabled{opacity:.5;cursor:default}
.essay-writing-caption{font-size:.8rem;margin:.1rem 0 .6rem;opacity:.83}
.essay-writing-page{box-sizing:border-box;position:relative;width:100%;max-width:1100px;aspect-ratio:578/844;margin:1.65rem auto 1rem;border:4px double #37312a;background:#fffefb;color:#37312a;user-select:none;-webkit-user-select:none;touch-action:pan-y pinch-zoom}
.essay-writing-page::before{content:attr(data-page-label);position:absolute;right:0;top:-1.45rem;font-size:.8rem;color:var(--ink,#292722)}
.essay-writing-row{box-sizing:border-box;height:calc(100% / 22);border-bottom:1px dotted #a6a49d;pointer-events:none}
.essay-writing-row:last-child{border-bottom:0}
.essay-writing-guides{position:absolute;inset:0;pointer-events:none}
.essay-writing-guides i{position:absolute;top:0;bottom:0;border-left:1px dotted #a6a49d}
.essay-writing-guides i:nth-child(1){left:6%}.essay-writing-guides i:nth-child(2){left:10%}.essay-writing-guides i:nth-child(3){left:14%}
.essay-writing-num{position:absolute;top:.2em;left:.35%;font-size:clamp(7px,1.5vw,12px);pointer-events:none}
html[data-theme="dark"] .essay-writing-card{background:#1c2320;border-color:#46534b}
html[data-theme="dark"] .essay-writing-page{background:#202722;color:#dedbd0;border-color:#b7b9af}
html[data-theme="dark"] .essay-writing-row,html[data-theme="dark"] .essay-writing-guides i{border-color:#657067}
html[data-theme="dark"] .essay-writing-page::before{color:#ebece7}
html.fx-pen-input-on .essay-writing-page{touch-action:pan-y pinch-zoom}
html.fx-pen-input-on.fx-stylus-gesture .essay-writing-page{touch-action:none}
main.container:has(#essayWrap){width:100%;max-width:min(calc(100% - 12px),1180px)!important;padding-inline:clamp(6px,1.2vw,14px)!important;box-sizing:border-box}
#essayWrap{display:block!important;min-width:0}
#essayWrap > .essay-writing-card[hidden]{display:none!important}
@media(max-width:420px){.essay-writing-card{padding:.25rem}.essay-writing-controls button{font-size:.85rem}}
`;document.head.append(style);
function addPage(host,key,prompt,i){
 const sheet=mk("div","essay-writing-page");sheet.dataset.key=key+"::writing-page-"+i;sheet.dataset.inkPrompt=prompt;sheet.dataset.pageLabel=i+"쪽";sheet.setAttribute("role","region");sheet.setAttribute("aria-label","답안지 "+i+"쪽, 22줄 필기 공간");
 for(let n=0;n<22;n++)sheet.append(mk("div","essay-writing-row"));
 const guides=mk("div","essay-writing-guides");guides.setAttribute("aria-hidden","true");for(let n=0;n<3;n++)guides.append(mk("i"));sheet.append(guides);
 if(i===1)sheet.append(mk("span","essay-writing-num","번호"));
 host.append(sheet);
}
function make(card){
 const key=card.dataset.key, topic=card.querySelector(".essay-topic")?.textContent||"", prompt=topic+" "+(card.querySelector(".prompt")?.textContent||"");
 const big=!![...card.querySelectorAll(".essay-top .badge")].find(x=>/25\s*점/.test(x.textContent));
 const defaultCount=big?3:1;
 let count=Math.min(14,Math.max(defaultCount,Number(counts[key])||defaultCount));
 const box=mk("section","essay-writing-card");box.dataset.writingFor=key;box.hidden=card.hidden;
 const h=mk("div","essay-writing-header"),title=mk("h3",null,(card.querySelector(".q-no")?.textContent||"") +" · 나의 답안지");
 const pageCount=mk("span","essay-writing-caption",count+"쪽 / 최대 14쪽");h.append(title,pageCount);box.append(h);
 const controls=mk("div","essay-writing-controls");
 const pen=mk("button",null,"✎ 필기 시작");pen.type="button";pen.addEventListener("click",()=>{if(window.FXPen){FXPen.hide(false);FXPen.on(true);FXPen.tool("pen")}else return;host.firstElementChild?.scrollIntoView({block:"start",behavior:"instant"})});
 controls.append(pen);
 for(const label of ["모범답안","해설"]){
   const b=mk("button",null,label+" 보기");b.type="button";b.addEventListener("click",()=>{const orig=card.querySelector('[data-essay-panel-toggle="'+label+'"]');if(!orig)return;if(orig.getAttribute("aria-expanded")!=="true")orig.click();document.getElementById(orig.getAttribute("aria-controls"))?.scrollIntoView({block:"start",behavior:"instant"})});controls.append(b);
 }
 box.append(controls,mk("p","essay-writing-caption","실제 기술사 답안지의 22줄·번호 칸·들여쓰기 안내선 기준. 필기는 이 기기에 자동 저장됩니다."));
 const host=mk("div","essay-writing-pages");for(let i=1;i<=count;i++)addPage(host,key,prompt,i);box.append(host);
 const more=mk("button","essay-writing-add","＋ 답안지 1쪽 추가");more.type="button";more.disabled=count>=14;
 more.addEventListener("click",()=>{if(count>=14)return;count++;counts[key]=count;const saved=save();addPage(host,key,prompt,count);pageCount.textContent=count+"쪽 / 최대 14쪽"+(saved?"":" · 쪽수 저장 실패");more.disabled=count>=14;host.lastElementChild.scrollIntoView({block:"start",behavior:"instant"})});
 box.append(more);card.after(box);return box;
}
function reconcile(){
 const cards=[...wrap.querySelectorAll(":scope > .essay-card[data-key]")],keys=new Set(cards.map(x=>x.dataset.key));
 wrap.querySelectorAll(":scope > .essay-writing-card").forEach(box=>{if(!keys.has(box.dataset.writingFor))box.remove()});
 cards.forEach(card=>{let box=card.nextElementSibling;if(!box?.matches(".essay-writing-card")||box.dataset.writingFor!==card.dataset.key)box=make(card);if(box.hidden!==card.hidden)box.hidden=card.hidden;});
}
let pending=false;function queue(){if(pending)return;pending=true;requestAnimationFrame(()=>{pending=false;reconcile()})}
new MutationObserver(queue).observe(wrap,{childList:true,subtree:true,attributes:true,attributeFilter:["hidden"]});
reconcile();
})();
