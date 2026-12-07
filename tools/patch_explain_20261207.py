#!/usr/bin/env python3
"""2026-12-07 1차 패치 · 해설 표기 정정 (index.html 현재 회차 + archives 사본)

사용자 지시 2건 반영:
  A. 범위·대상·수치가 여러 줄이면 쉼표 문장 대신 <table> 을 먼저 → WHY 를 아래에.
  B. NFTC 번호만 단독 표기 금지 — 장비·계통 이름을 함께. `**` 마크다운 잔여 금지.

대상: 2026-12-07 오후 회차 Q1·Q2·Q3(표), Q10(번호 단독·** 잔여)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "index.html", ROOT / "archives/index/2026-12-07-pm.json"]

Q1_OLD = ('<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">160 ㎏</span><span class=\\"ex-src\\">'
          'NFTC 106 · 시행 2024.8.1 · 표 2.2.1.1.1</span></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">'
          '구간을 먼저 고른다</div><ul class=\\"ex-list\\"><li>200 ㎥는 \\"150 ㎥ 이상 1,450 ㎥ 미만\\" 구간이다. '
          '이 구간의 단위체적당 약제량은 0.80 ㎏/㎥, 저장량의 최저한도는 135 ㎏이다.</li><li>200 × 0.80 = 160 ㎏. '
          '최저한도보다 크므로 계산값을 그대로 쓴다.</li></ul></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">'
          '최저한도와 비교하는 이유</div><ul class=\\"ex-list\\"><li>표는 네 구간으로 나뉘고 구간이 넓어질수록 1 ㎥당 양이 '
          '줄어든다(1.00 → 0.90 → 0.80 → 0.75). 구간마다 저장량의 최저한도도 함께 정해 두었다(45 · 45 · 135 · 1,125 ㎏). '
          '계산값이 그 구간의 최저한도보다 작으면 계산값 대신 최저한도를 쓴다. 체적만 곱한 값이 지나치게 작아지지 않도록 '
          '기준이 바닥값을 둔 구조다.</li></ul></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">34 %·개구부와 섞지 않는다'
          '</div><ul class=\\"ex-list\\"><li>34 %는 설계농도가 그 값 이상일 때 보정계수를 곱하는 문턱(2.2.1.1.2)이고, '
          '개구부 가산(2.2.1.1.3)은 자동폐쇄장치가 없을 때 붙는 별도 조건이다. 기본량에 자동으로 따라붙지 않는다.</li>'
          '</ul></div><div class=\\"ex-note\\"><b>함정</b> 135(최저한도) · 150(0.75 적용) · 200(1.00 적용)으로 바꿔 놓는다.'
          '</div>')

Q1_NEW = (
    '<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">160 ㎏</span><span class=\\"ex-src\\">'
    '이산화탄소소화설비(NFTC 106) · 표 2.2.1.1.1 · 시행 2024.8.1</span></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">표로 먼저 — 방호구역 체적별 단위량과 최저한도</div>'
    '<div class=\\"ex-scroll\\"><table class=\\"ex-table\\">'
    '<thead><tr><th>방호구역 체적</th><th>단위체적당 약제량</th><th>저장량 최저한도</th></tr></thead><tbody>'
    '<tr><td>45 ㎥ 미만</td><td>1.00 ㎏/㎥</td><td>45 ㎏</td></tr>'
    '<tr><td>45 ㎥ 이상 150 ㎥ 미만</td><td>0.90 ㎏/㎥</td><td>45 ㎏</td></tr>'
    '<tr class=\\"on\\"><td>150 ㎥ 이상 1,450 ㎥ 미만</td><td>0.80 ㎏/㎥</td><td>135 ㎏</td></tr>'
    '<tr><td>1,450 ㎥ 이상</td><td>0.75 ㎏/㎥</td><td>1,125 ㎏</td></tr>'
    '</tbody></table></div></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">어느 줄인지 먼저 고른다</div><ul class=\\"ex-list\\">'
    '<li>200 ㎥는 세 번째 줄(150 ㎥ 이상 1,450 ㎥ 미만)이다. 이 줄의 단위량은 0.80 ㎏/㎥, 최저한도는 135 ㎏이다.</li>'
    '<li>200 × 0.80 = 160 ㎏. 최저한도 135 ㎏보다 크므로 계산값을 그대로 쓴다.</li></ul></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">왜 최저한도를 함께 두는가</div><ul class=\\"ex-list\\">'
    '<li>체적이 넓어질수록 1 ㎥당 양은 줄고(1.00 → 0.90 → 0.80 → 0.75), 최저한도는 커진다(45 · 45 · 135 · 1,125 ㎏). '
    '작은 방은 체적에 곱한 값이 지나치게 작아지므로 표가 바닥값을 정해 두고, 계산값이 그보다 작으면 최저한도를 쓴다.</li>'
    '</ul></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">34 %·개구부와 섞지 않는다</div><ul class=\\"ex-list\\">'
    '<li>34 %는 설계농도가 그 값 이상일 때 보정계수를 곱하는 문턱(2.2.1.1.2)이고, 개구부 가산(2.2.1.1.3)은 '
    '자동폐쇄장치가 없을 때 붙는 별도 조건이다. 기본량에 자동으로 따라붙지 않는다.</li></ul></div>'
    '<div class=\\"ex-note\\"><b>함정</b> 135 ㎏(최저한도) · 150 ㎏(0.75 ㎏/㎥를 적용한 값) · '
    '200 ㎏(1.00 ㎏/㎥를 적용한 값)으로 바꿔 놓는다.</div>'
)

Q2_OLD = ('<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">45 ㎏</span><span class=\\"ex-src\\">'
          'NFTC 106 · 표 2.2.1.1.1</span></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">첫 두 구간이 같은 값</div>'
          '<ul class=\\"ex-list\\"><li>체적 45 ㎥ 미만과 45 ㎥ 이상 150 ㎥ 미만 구간은 저장량의 최저한도가 45 ㎏으로 같다. '
          '150 ㎥ 이상 구간은 135 ㎏, 1,450 ㎥ 이상 구간은 1,125 ㎏이다.</li></ul></div><div class=\\"ex-sec\\">'
          '<div class=\\"ex-h\\">바닥값이 붙는 자리</div><ul class=\\"ex-list\\"><li>표는 체적 구간마다 단위량과 함께 '
          '저장량의 최저한도를 정한다. 첫 두 구간(45 ㎥ 미만, 45 ㎥ 이상 150 ㎥ 미만)은 45 ㎏으로 같은 값이고, '
          '150 ㎥ 이상은 135 ㎏, 1,450 ㎥ 이상은 1,125 ㎏이다. 체적만 곱한 값이 그 구간의 최저한도에 못 미치면 '
          '최저한도를 쓴다.</li></ul></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">경계에서 계산값과 비교한다</div>'
          '<ul class=\\"ex-list\\"><li>149 ㎥라면 149 × 0.90 = 134.1 ㎏이고 이 구간의 최저한도는 45 ㎏이므로 134.1 ㎏을 쓴다. '
          '135 ㎏은 150 ㎥ 이상 구간의 최저한도라 여기에 쓰지 않는다.</li></ul></div><div class=\\"ex-note\\"><b>함정</b> '
          '135(다음 구간) · 1,125(대형 구간) · 90(0.90에 100을 곱한 값)을 넣는다.</div>')

Q2_NEW = (
    '<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">45 ㎏</span><span class=\\"ex-src\\">'
    '이산화탄소소화설비(NFTC 106) · 표 2.2.1.1.1</span></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">표로 먼저 — 구간별 저장량 최저한도</div>'
    '<div class=\\"ex-scroll\\"><table class=\\"ex-table\\">'
    '<thead><tr><th>방호구역 체적</th><th>단위체적당 약제량</th><th>저장량 최저한도</th></tr></thead><tbody>'
    '<tr class=\\"on\\"><td>45 ㎥ 미만</td><td>1.00 ㎏/㎥</td><td>45 ㎏</td></tr>'
    '<tr class=\\"on\\"><td>45 ㎥ 이상 150 ㎥ 미만</td><td>0.90 ㎏/㎥</td><td>45 ㎏</td></tr>'
    '<tr><td>150 ㎥ 이상 1,450 ㎥ 미만</td><td>0.80 ㎏/㎥</td><td>135 ㎏</td></tr>'
    '<tr><td>1,450 ㎥ 이상</td><td>0.75 ㎏/㎥</td><td>1,125 ㎏</td></tr>'
    '</tbody></table></div></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">왜 첫 두 구간이 같은가</div><ul class=\\"ex-list\\">'
    '<li>첫 두 구간은 단위량이 1.00과 0.90으로 다르지만 최저한도는 45 ㎏으로 같다. 작은 방에서 계산값이 지나치게 '
    '작아지지 않도록 표가 같은 바닥값을 정해 둔 것이다. 150 ㎥ 이상부터는 최저한도가 135 ㎏, 1,450 ㎥ 이상은 '
    '1,125 ㎏으로 올라간다.</li></ul></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">경계에서 계산값과 비교한다</div><ul class=\\"ex-list\\">'
    '<li>149 ㎥라면 149 × 0.90 = 134.1 ㎏이고 이 구간의 최저한도는 45 ㎏이므로 134.1 ㎏을 쓴다. '
    '135 ㎏은 150 ㎥ 이상 구간의 최저한도라 여기에 쓰지 않는다.</li></ul></div>'
    '<div class=\\"ex-note\\"><b>함정</b> 135 ㎏(다음 구간) · 1,125 ㎏(대형 구간) · 90 ㎏(0.90 × 100)을 넣는다.</div>'
)

Q3_OLD = ('<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">1.3 ㎏/㎥</span><span class=\\"ex-src\\">NFTC 106 · '
          '표 2.2.1.2.1 · 설계농도 50 %</span></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">대상물이 값을 정한다</div>'
          '<ul class=\\"ex-list\\"><li>전기설비·케이블실 1.3, 체적 55 ㎥ 미만의 전기설비 1.6, 서고·전자제품창고·목재가공품창고·'
          '박물관 2.0, 고무류·면화류창고·모피창고·석탄창고·집진설비 2.7 ㎏/㎥이다.</li><li>표면화재(0.75~1.00)보다 큰 이유는 '
          '가스가 연료 내부로 스며들어야 하기 때문이다. 표면이 꺼져도 속의 열로 재점화하므로 더 많은 양을 오래 방출한다.</li>'
          '</ul></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">같은 전기설비가 두 줄로 나뉜다</div><ul class=\\"ex-list\\">'
          '<li>표 2.2.1.2.1은 전기설비를 체적 55 ㎥ 이상(1.3 ㎏/㎥)과 55 ㎥ 미만(1.6 ㎏/㎥)으로 나눈다. 대상이 같아도 '
          '체적 구간이 다르면 단위량이 달라지므로, 답을 쓰기 전에 방호구역 체적이 어느 줄에 해당하는지 먼저 확인한다. '
          '지문에 55 ㎥ 이상 조건이 붙은 이유다.</li></ul></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">함께 붙는 조건'
          '</div><ul class=\\"ex-list\\"><li>이 대상의 설계농도는 50 %이고, 방출 시간은 7분 이내이면서 2분 이내에 방호구역 '
          'CO<sub>2</sub> 체적농도 30 %에 도달해야 한다(2.5.2.2). 개구부가 열려 있으면 1 ㎡당 10 ㎏을 더한다.</li>'
          '</ul></div><div class=\\"ex-note\\"><b>함정</b> 1.0(45 ㎥ 미만 표면화재) · 1.6(55 ㎥ 미만 전기설비) · '
          '2.0(서고)을 넣는다.</div>')

Q3_NEW = (
    '<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">1.3 ㎏/㎥</span><span class=\\"ex-src\\">'
    '이산화탄소소화설비(NFTC 106) · 표 2.2.1.2.1 · 설계농도 50 %</span></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">표로 먼저 — 심부화재 방호대상물별 단위체적당 약제량</div>'
    '<div class=\\"ex-scroll\\"><table class=\\"ex-table\\">'
    '<thead><tr><th>방호대상물</th><th>방호구역 체적</th><th>단위체적당 약제량</th></tr></thead><tbody>'
    '<tr class=\\"on\\"><td>전기설비·케이블실(유압기기 제외)</td><td>55 ㎥ 이상</td><td>1.3 ㎏/㎥</td></tr>'
    '<tr><td>전기설비·케이블실(유압기기 제외)</td><td>55 ㎥ 미만</td><td>1.6 ㎏/㎥</td></tr>'
    '<tr><td>서고·전자제품창고·목재가공품창고·박물관</td><td>체적 구분 없음</td><td>2.0 ㎏/㎥</td></tr>'
    '<tr><td>고무류·면화류창고·모피창고·석탄창고·집진설비</td><td>체적 구분 없음</td><td>2.7 ㎏/㎥</td></tr>'
    '</tbody></table></div></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">왜 표면화재보다 큰가</div><ul class=\\"ex-list\\">'
    '<li>심부화재는 가스가 연료 내부까지 스며들어야 꺼진다. 표면이 꺼져도 속의 열로 재점화하므로 더 많은 양을 더 오래 '
    '방출한다. 그래서 같은 이산화탄소라도 표면화재 표의 단위량(0.75~1.00 ㎏/㎥)보다 크다.</li></ul></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">같은 전기설비가 두 줄로 나뉜다</div><ul class=\\"ex-list\\">'
    '<li>이 표는 전기설비·케이블실을 체적 55 ㎥ 이상(1.3 ㎏/㎥)과 55 ㎥ 미만(1.6 ㎏/㎥)으로 나눈다. 대상이 같아도 '
    '체적 구간이 다르면 단위량이 달라지므로, 답을 쓰기 전에 방호구역 체적이 어느 줄인지 먼저 확인한다. '
    '지문에 55 ㎥ 이상 조건이 붙은 이유다.</li></ul></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">함께 붙는 조건</div><ul class=\\"ex-list\\">'
    '<li>이 대상의 설계농도는 50 %이고, 방출 시간은 7분 이내이면서 2분 이내에 방호구역 이산화탄소 체적농도 30 %에 '
    '도달해야 한다(2.5.2.2). 개구부가 열려 있으면 1 ㎡당 10 ㎏을 더한다.</li></ul></div>'
    '<div class=\\"ex-note\\"><b>함정</b> 1.0 ㎏/㎥(45 ㎥ 미만 표면화재) · 1.6 ㎏/㎥(55 ㎥ 미만 전기설비) · '
    '2.0 ㎏/㎥(서고)을 넣는다.</div>'
)

Q10_OLD = ('<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">X — 107A는 55 ℃</span><span class=\\"ex-src\\">'
           'NFTC 106 2.1.1.2 · NFTC 107A 2.3.1.2</span></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">두 기준의 온도가 '
           '다르다</div><ul class=\\"ex-list\\"><li>이산화탄소 저장용기 설치장소는 40 ℃ 이하, 할로겐화합물 및 불활성기체 '
           '저장용기 설치장소는 55 ℃ 이하다.</li><li>두 기준 모두 \\"온도 변화가 작은 곳\\"을 함께 요구한다. 온도가 오르면 '
           '용기 압력이 오르고, 충전량 기준도 흔들린다.</li></ul></div><div class=\\"ex-sec\\"><div class=\\"ex-h\\">왜 107A가 '
           '더 높은가</div><ul class=\\"ex-list\\"><li>약제를 액화 상태로 붙잡아 두는 압력과 임계온도가 약제마다 다르다. '
           '107A는 약제별 충전밀도·충전압력 표에 따라 용기를 설계하므로 허용 온도도 별도로 정한다.</li></ul></div>'
           '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">시험에서 뒤집는 자리</div><ul class=\\"ex-list\\"><li>40과 55를 서로 '
           '바꾸거나, 40을 방호구역 온도로 읽게 만든다. 두 값 모두 **저장용기 설치장소**의 온도이고 방호구역 온도가 '
           '아니다.</li></ul></div><div class=\\"ex-note\\"><b>함정</b> 106의 40을 107A에 적용하면 이 문장이 틀린 문장이 '
           '된다.</div>')

Q10_NEW = (
    '<div class=\\"ex-lead\\"><span class=\\"ex-answer\\">X — 할로겐·불활성(NFTC 107A)은 55 ℃</span>'
    '<span class=\\"ex-src\\">이산화탄소(NFTC 106) 2.1.1.2 · 할로겐화합물 및 불활성기체(NFTC 107A) 2.3.1.2</span></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">두 기준의 온도가 다르다</div>'
    '<div class=\\"ex-scroll\\"><table class=\\"ex-table\\">'
    '<thead><tr><th>설비</th><th>저장용기 설치장소 온도</th><th>근거</th></tr></thead><tbody>'
    '<tr><td>이산화탄소소화설비(NFTC 106)</td><td>40 ℃ 이하</td><td>2.1.1.2</td></tr>'
    '<tr class=\\"on\\"><td>할로겐화합물 및 불활성기체소화설비(NFTC 107A)</td><td>55 ℃ 이하</td><td>2.3.1.2</td></tr>'
    '</tbody></table></div></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">왜 할로겐·불활성(NFTC 107A)이 더 높은가</div><ul class=\\"ex-list\\">'
    '<li>약제를 액화 상태로 붙잡아 두는 압력과 임계온도가 약제마다 다르다. 할로겐화합물 및 불활성기체소화설비'
    '(NFTC 107A)는 약제별 충전밀도·충전압력 표에 따라 용기를 설계하므로 허용 온도도 별도로 정한다.</li>'
    '<li>두 기준 모두 \\"온도 변화가 작은 곳\\"을 함께 요구한다. 온도가 오르면 용기 압력이 오르고 충전량 기준도 흔들린다.</li>'
    '</ul></div>'
    '<div class=\\"ex-sec\\"><div class=\\"ex-h\\">시험에서 뒤집는 자리</div><ul class=\\"ex-list\\">'
    '<li>40 ℃와 55 ℃를 서로 바꾸거나, 40 ℃를 방호구역 온도로 읽게 만든다. 두 값 모두 '
    '<strong>저장용기 설치장소</strong>의 온도이고 방호구역 온도가 아니다.</li></ul></div>'
    '<div class=\\"ex-note\\"><b>함정</b> 이산화탄소(NFTC 106)의 40 ℃를 할로겐·불활성(NFTC 107A)에 적용하면 '
    '이 문장이 틀린 문장이 된다.</div>'
)

HINT_OLD = '"O": "40 ℃는 이산화탄소(106)의 값입니다. 107A는 55 ℃ 이하입니다. (107A 2.3.1.2)"'
HINT_NEW = '"O": "40 ℃는 이산화탄소소화설비(NFTC 106)의 값입니다. 할로겐화합물 및 불활성기체소화설비(NFTC 107A)는 55 ℃ 이하입니다. (NFTC 107A 2.3.1.2)"'
DEF_OLD = '"CO₂ 저장용기 설치장소 40 ℃ 이하, 107A 저장용기 설치장소 55 ℃ 이하입니다."'
DEF_NEW = '"이산화탄소소화설비(NFTC 106) 저장용기 설치장소 40 ℃ 이하, 할로겐화합물 및 불활성기체소화설비(NFTC 107A) 저장용기 설치장소 55 ℃ 이하입니다."'

PAIRS = [
    (Q1_OLD, Q1_NEW),
    (Q2_OLD, Q2_NEW),
    (Q3_OLD, Q3_NEW),
    (Q10_OLD, Q10_NEW),
    (HINT_OLD, HINT_NEW),
    (DEF_OLD, DEF_NEW),
]


def main() -> int:
    for path in FILES:
        s = path.read_text(encoding="utf-8")
        for old, new in PAIRS:
            n = s.count(old)
            if n != 1:
                print(f"!! {path.name}: 매칭 {n}건 — {old[:60]}…")
                return 1
            s = s.replace(old, new)
        path.write_text(s, encoding="utf-8")
        print("ok", path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
