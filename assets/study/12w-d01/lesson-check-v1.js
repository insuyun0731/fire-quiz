(()=>{
  "use strict";
  const form=document.getElementById("lc-form");
  if(!form)return;
  const items=[...form.querySelectorAll(".lc-item")];
  const score=form.querySelector("#lc-score");
  const again=form.querySelector(".lc-reset");
  const grade=form.querySelector('[type="submit"]');
  form.addEventListener("submit",event=>{
    event.preventDefault();
    if(grade.hidden || !form.checkValidity())return;
    let correct=0;
    for(const item of items){
      const feedback=item.querySelector(".lc-feedback");
      const key=feedback.dataset.key;
      for(const input of item.querySelectorAll('input[type="radio"]')){
        const label=input.closest("label"), match=input.value===key;
        if(input.checked&&match)correct++;
        label.classList.toggle("lc-correct",match);
        label.classList.toggle("lc-missed",input.checked&&!match);
        input.disabled=true;
      }
      feedback.hidden=false;
    }
    score.textContent=items.length+"문항 중 "+correct+"문항 정답";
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
    score.textContent="";
    again.hidden=true;grade.hidden=false;
    form.querySelector("input").focus();
  });
})();
