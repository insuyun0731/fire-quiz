#!/usr/bin/env python3
"""5차 대개편(2026-12-09) — 60문제 복습 힌트(23번) · 근거 조항 먼저 보기.

index.html · pe.html 의 reviewCardHtml 에 '근거 조항만 먼저 → 전체 해설' 두 단계를 넣는다.
클릭 처리는 fx.js [FX5] 블록이 문서 하나로 받는다(두 페이지 공통).
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

OLD_CARD = '''          <div class="explain" id="rev-exp-${idx}">${sourceQuestion(q).explain || q.explain}</div>'''
NEW_CARD = '''          <div class="rev-hint" data-rev-hint="${idx}">
            <div class="rev-hint-bar">
              <button type="button" class="rev-hint-btn" data-rev-clauses="${idx}" aria-pressed="false">1️⃣ 근거 조항 번호만 먼저</button>
              <button type="button" class="rev-hint-btn" data-rev-explain="${idx}" aria-expanded="false">2️⃣ 전체 해설 보기</button>
              <span class="rev-hint-note">조항을 먼저 떠올린 뒤 해설을 여세요</span>
            </div>
            <div class="rev-clauses" id="rev-cl-${idx}"></div>
            <div class="explain is-gated" id="rev-exp-${idx}">${sourceQuestion(q).explain || q.explain}</div>
          </div>'''

OLD_GRADE = '''        exp.classList.add("show");'''
NEW_GRADE = '''        exp.classList.add("show");
        exp.classList.remove("is-gated");'''

for name in ("index.html", "pe.html"):
    p = ROOT / name
    s = p.read_text(encoding="utf-8")
    assert OLD_CARD in s, name + " card"
    s = s.replace(OLD_CARD, NEW_CARD, 1)
    assert OLD_GRADE in s, name + " grade"
    s = s.replace(OLD_GRADE, NEW_GRADE, 1)
    p.write_text(s, encoding="utf-8")
    print(name, "patched")
