(()=> {
  "use strict";
  const root=document.getElementById("methane-mol-lab");
  if(!root)return;
  const out=key=>root.querySelector('[data-mval="'+key+'"]');
  const buttons=[...root.querySelectorAll("button[data-mol]")];
  const ns="http://www.w3.org/2000/svg";
  const chemistry={
    ch4:[["C",25,16],["H",9,8],["H",41,8],["H",14,26],["H",37,27]],
    o2:[["O",17,16],["O",33,16]],
    co2:[["C",25,16],["O",9,16],["O",41,16]],
    h2o:[["O",25,12],["H",13,24],["H",37,24]]
  };
  const color={C:"#40546e",H:"#f0e9db",O:"#b94440"};
  const keys=Object.keys(chemistry);
  const make=(tag,attrs)=>{const node=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))node.setAttribute(k,String(v));return node};
  function molecule(key){
    const graphic=make("svg",{viewBox:"0 0 50 34","aria-hidden":"true",focusable:"false",class:"mol-token"});
    const [center,...rest]=chemistry[key];
    for(const [_,x,y] of rest)graphic.append(make("line",{x1:center[1],y1:center[2],x2:x,y2:y,stroke:"#766e65","stroke-width":2}));
    for(const [letter,x,y] of chemistry[key]){
      graphic.append(make("circle",{cx:x,cy:y,r:letter==="H"?6:7,fill:color[letter],stroke:"#50606f","stroke-width":.7}));
      const t=make("text",{x,y:y+2.6,"text-anchor":"middle","font-family":"system-ui,sans-serif","font-weight":800,"font-size":letter==="H"?7:9,fill:letter==="H"?"#261f19":"#fff"});
      t.textContent=letter;graphic.append(t);
    }
    return graphic;
  }
  const help=document.createElement("p");
  help.className="mol-demo-caption";
  help.textContent="분자 아이콘 한 개가 이 모형의 1 mol을 나타냅니다. C는 탄소, H는 수소, O는 산소입니다.";
  root.querySelector(".mol-grid").after(help);
  const strips=Object.fromEntries(keys.map(k=>{
    const s=document.createElement("span");s.className="mol-token-row";s.dataset.moleculeStrip=k;
    s.setAttribute("aria-hidden","true");out(k).parentElement.append(s);
    return [k,s];
  }));
  const style=document.createElement("style");
  style.textContent="#methane-mol-lab .mol-token-row{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:3px;min-width:0;padding-top:4px}#methane-mol-lab svg.mol-token{width:clamp(32px,7vw,45px);height:auto;flex:0 0 auto}#methane-mol-lab .mol-demo-caption{font-size:.85em;color:var(--quiet,var(--ink));margin:.45rem 0}#methane-mol-lab .mol-side>div{flex-wrap:wrap;min-width:0}#methane-mol-lab .mol-side .mol-token-row{flex:0 0 100%}";
  document.head.append(style);
  function update(n){
    if(![1,2,3].includes(n))return;
    for(const b of buttons)b.setAttribute("aria-pressed",String(Number(b.dataset.mol)===n));
    for(const [k,number] of Object.entries({ch4:n,o2:2*n,co2:n,h2o:2*n})){
      out(k).textContent=number+" mol";
      strips[k].replaceChildren(...Array.from({length:number},()=>molecule(k)));
    }
    out("atoms").textContent="반응 전과 후의 원자별 물질량: 각각 C "+n+" mol · H "+4*n+" mol · O "+4*n+" mol";
  }
  for(const b of buttons)b.addEventListener("click",()=>update(Number(b.dataset.mol)));
  update(1);
})();
