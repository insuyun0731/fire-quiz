(() => {
  "use strict";
  const root = document.getElementById("methane-mol-lab");
  if (!root) return;
  const out = k => root.querySelector('[data-mval="' + k + '"]');
  const buttons = [...root.querySelectorAll("button[data-mol]")];
  function update(n) {
    if (![1,2,3].includes(n)) return;
    for (const b of buttons) b.setAttribute("aria-pressed", String(Number(b.dataset.mol) === n));
    for (const [key,number] of Object.entries({ch4:n,o2:2*n,co2:n,h2o:2*n})) out(key).textContent = number + " mol";
    out("atoms").textContent = "반응 전과 후의 원자별 물질량: 각각 C " + n + " mol · H " + 4*n + " mol · O " + 4*n + " mol";
  }
  for (const b of buttons) b.addEventListener("click", () => update(Number(b.dataset.mol)));
})();
