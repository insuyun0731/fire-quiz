(()=>{
  "use strict";
  const form=document.getElementById("lc-form");
  if(!form)return;
  const items=[...form.querySelectorAll(".lc-item")];
  const score=form.querySelector("#lc-score");
  const again=form.querySelector(".lc-reset");
  const grade=form.querySelector('[type="submit"]');
  const style=document.createElement("style");
  style.textContent=`
    .lesson-check .lc-status{display:table;padding:.35rem .7rem;margin:.18rem 0 .66rem;border:1px solid currentColor;border-radius:.42rem;font-weight:800;font-size:.95rem}
    .lesson-check .lc-status.lc-pass{background:#e4f3ea;color:#18533a}
    .lesson-check .lc-status.lc-fail{background:#fce9e5;color:#842e24}
    .lesson-check .lc-choice.lc-correct{border-style:solid}
    .lesson-check .lc-choice.lc-missed{outline:1px dashed #b64636;outline-offset:-1px}
    .lesson-check .lc-choice:has(.lc-option-note){flex-wrap:wrap}\n    .lesson-check .lc-option-note{display:block;flex:0 0 calc(100% - 2rem);margin:.04rem 0 .04rem 2rem;font-size:.79rem;font-weight:800}
    .lesson-check .lc-correct .lc-option-note::before{content:"✓ ";font-size:.95em}
    .lesson-check .lc-missed .lc-option-note::before{content:"✕ ";font-size:.95em}
    html[data-ed-embedded-theme="dark"] .lesson-check .lc-status.lc-pass{background:#25483d;color:#bbf4d0}
    html[data-ed-embedded-theme="dark"] .lesson-check .lc-status.lc-fail{background:#542f2e;color:#ffd3cb}
  `;
  document.head.append(style);
  form.addEventListener("submit",event=>{
    event.preventDefault();
    if(grade.hidden || !form.checkValidity())return;
    let correct=0;
    for(const item of items){
      const feedback=item.querySelector(".lc-feedback");
      const key=feedback.dataset.key;
      const picked=item.querySelector("input:checked");
      const right=picked?.value===key;
      const badge=document.createElement("p");
      badge.className="lc-status "+(right?"lc-pass":"lc-fail");
      badge.textContent=right?"✓ 맞았습니다":"✕ 틀렸습니다";
      item.querySelector("legend").after(badge);
      for(const input of item.querySelectorAll('input[type="radio"]')){
        const label=input.closest("label"), match=input.value===key;
        if(input.checked&&match)correct++;
        label.classList.toggle("lc-correct",match);
        label.classList.toggle("lc-missed",input.checked&&!match);
        if(match || input.checked&&!match){
          const note=document.createElement("strong");
          note.className="lc-option-note";
          note.textContent=match?(input.checked?"내 답 · 정답":"정답"):"내가 고른 오답";
          label.querySelector(".lc-choice-copy").after(note);
        }
        input.disabled=true;
      }
      feedback.hidden=false;
    }
    score.textContent=items.length+"문항 중 "+correct+"문항 정답 · "+(items.length-correct)+"문항 오답";
    grade.hidden=true;again.hidden=false;
    score.focus();
  });
  form.addEventListener("reset",()=>{
    for(const item of items){
      item.querySelector(".lc-feedback").hidden=true;
      for(const input of item.querySelectorAll("input")){
        input.disabled=false;
        input.closest("label").classList.remove("lc-correct","lc-missed");
      }
    }
    form.querySelectorAll(".lc-status,.lc-option-note").forEach(node=>node.remove());
    score.textContent="";
    again.hidden=true;grade.hidden=false;
    form.querySelector("input").focus();
  });
})();
