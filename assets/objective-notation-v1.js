/* Display-only notation for the objective quiz (raw text and grading stay unchanged). */
(() => {
  "use strict";
  const compounds = "C2H6O|C3H8|C2H4|C2H2|CH4|CO2|H2O|O2|H2|N2";
  const units = "Nm|km|cm|mm|m";
  const token = new RegExp(
    "(?<![\\p{Script=Latin}0-9_])(\\d+(?:\\.\\d+)?)?(?:(" + compounds + ")|(" + units + ")(\\^?)([23])|(t)(\\^)(2))(?![\\p{Script=Latin}0-9_])",
    "gu"
  );
  function script(kind, value) {
    const n = document.createElement(kind);
    n.textContent = value;
    return n;
  }
  function fragment(value) {
    const out = document.createDocumentFragment(), text = String(value ?? "");
    let end = 0;
    for (const m of text.matchAll(token)) {
      out.append(text.slice(end, m.index));
      if (m[1]) out.append(m[1]);
      if (m[2]) {
        for (const component of m[2].matchAll(/[A-Z][a-z]*|\d+/g)) {
          const v = component[0];
          out.append(/^\d/.test(v) ? script("sub", v) : v);
        }
      } else {
        const unit = m[3] || m[6], caret = m[4] || m[7], exponent = m[5] || m[8];
        out.append(unit);
        // Keep legacy textContent (including ^) identical for pen anchors.
        if (caret) {
          const literal = document.createElement("span");
          literal.hidden = true;
          literal.setAttribute("aria-hidden", "true");
          literal.textContent = caret;
          out.append(literal);
        }
        out.append(script("sup", exponent));
      }
      end = m.index + m[0].length;
    }
    out.append(text.slice(end));
    return out;
  }
  window.ObjectiveNotation = Object.freeze({ fragment });
})();
