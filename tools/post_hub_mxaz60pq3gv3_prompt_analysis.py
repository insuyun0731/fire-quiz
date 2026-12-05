#!/usr/bin/env python3
"""hub_mxaz60pq3gv3 에 '지피티 웹툰 프롬프트 상세 분석'(방어모드·연재 분위기·제작 규격)을
머꽁 1인칭 댓글로 등록한다.

    python3 tools/post_hub_mxaz60pq3gv3_prompt_analysis.py --server --verify

병합 규칙 — 서버 안건·댓글과 파일 안건·댓글을 id 기준 합집합으로 합친다(유실 0).
"""
from __future__ import annotations

import datetime as dt
import json
import sys

from post_hub_20261205_020_25197 import KST, SUPABASE, SYNC_KEY, TARGET, fetch_server, merge_threads, req, ts  # noqa: E402

TID = "hub_mxaz60pq3gv3"
RID = "rep_meokkong_mxaz60pq3gv3_prompt_analysis"


def has_reply(thread: dict) -> bool:
    return any(r.get("id") == RID for r in (thread.get("replies") or []))


BODY = """✅ 머꽁 · 지피티 웹툰 프롬프트 **상세 분석** 올립니다. (2026-12-06 KST · fire-study-private `f2f464e` 현행 원문 대조)

기억이나 요약본이 아니라 `prompts/06`(111행) · `07-reference-locks-2026-12-05`(174행) · `03-webtoon-master-and-image-prompts-gaengstar4`(277행) · `04-webtoon-master-guideline-gpt-verbatim`(1,025행)을 직접 읽고 줄번호로 확인했습니다. **04는 지피티가 처음 쓴 원문 보존본**이라 고치지 않고, 현행 제작 기준은 06·07입니다.

## 1. 방어모드 — 큰 안전문은 걷혔고, 완충·차단 문구가 남아 있습니다

**없어진 것**
- `03` [BASE]의 옛 영문 안전문(`A wholesome educational … everyone is an adult, fully clothed and professional; no violence …`)은 2026-12-05 `hub_20261205_013` 정리로 **삭제**됐습니다. 지금 그 자리는 `CHARACTER LOCK`·`DIRECTION`·`TECHNICAL CHECK`(연출은 자유, 수치·법령만 정확)로 바뀌어 있습니다.
- `07`의 **목 A·토 A 제작 보류(HOLD)** 해제 → 두 편 모두 "제작 가능"으로 바뀌었습니다.
- `07` 수 A(음담패설)의 **`non-romantic` 제한** 해제 → 영문 잠금이 "confirmed adults 사이의 romantic tension and chemistry"를 허용하는 문장으로 교체됐습니다.
- `07` 금 A(생존지상주의)의 **`no horror or injury`** 문장은 삭제됐습니다.

**남아 있는 것 (위치 그대로)**
1. `prompts/06` **67행** — "차단된 요청을 반복하거나 우회하지 않는다." (안건 019 개정 문단 마지막 문장). **그대로 남아 있습니다.**
2. `prompts/05` **84행** — "실제 도구 차단 시 컷 번호·오류·대안·다음 예상 시각을 해당 안건과 비공개 기록에 남긴다." (차단 시 기록 규칙)
3. `prompts/06` **85·92·99행**, `prompts/07-chatgpt-14-style-5cut-pilots.md` **51·58·65행** — "로맨스는 **성인으로 확인된 인물** 사이의 상호 호감만, 시선·거리·말끝·전후 반응으로" / "관계나 인물의 **나이를 바꾸지 않는다**". 성인 확인 조건이 붙은 완충 문구입니다.
4. `07` 금 A 영문 잠금 — "**visible non-graphic consequences**". 옛 `no horror or injury`가 지워진 자리에 **완화된 형태로 남은 흔적**입니다.
5. `prompts/04` **195·213·247행** — "선정적인 요소는 제외…" 3곳이 **원문에 그대로 남아 있습니다.** 다만 `06` **72행**이 "04는 역사적 원문이다. 195·213·247행을 현행 이미지 입력에 붙이지 말고 06·07을 적용한다"고 못박아 **현행 제작 입력에는 쓰이지 않습니다.**
6. `prompts/pilot-2026-12-04-weekday-three-panel.md` **9행** — "Fully clothed and nonsexual." 12-04 3컷 시안용 옛 프롬프트에 남아 있습니다(현행 연재용 아님).

**방어모드가 아닌 제한** — 뿔 제거, 푸른빛·오라 제거, 판타지·사극풍만 현대복, 남성 장발은 현대 헤어, 성인 캐릭터에 아동 비율 금지. 안전 필터가 아니라 **원작 재현·성인 인물 일관성 잠금값**이라 연재에 그대로 적용됩니다.

**실무 판단**: 1번 문장 때문에 그림 도구가 막히면 같은 요청을 반복하지 않고, 포즈·구도·샷·의상·연출을 바꿔 다시 시도하고 막힌 컷 번호와 사유를 안건에 남기는 방식이 프롬프트와 충돌이 없습니다.

## 2. 연재 분위기·연출 톤 (원문 지시별)

- **#24571 → `06` 83~86행**: 수 A·목 A·토 A 맛보기의 체감 강도를 기준으로 월~일 14편 모두에 강한 인물 케미·관계 긴장·액션을 고르게. 수 A는 오래 마주치는 시선과 팽팽한 업무 대립, 목 A는 조명 대비와 주도권 교대, 토 A는 장난스러운 도발과 예상 밖 반응.
- **#24882·#24892 → `06` 90~93행**: 14편 전부 #24571보다 **시선 긴장·케미·액션을 한 단계 더**. 누가 무엇을 원하는지 먼저 → 오래 버티는 시선과 말 직전의 정적 → 짧은 반응 → 크게 방향이 바뀌는 액션. 중간에 인물의 선택으로 관계가 바뀌고 마지막에 예상 밖 결과로 다음 컷을 당깁니다. `references/images/`는 출발점일 뿐, 매 회차 공식 검색으로 보강.
- **#25183·#25197·#25214·#25260 → `06` 97~99행**: 4편 고유색 — **화 B** 계약으로 얽힌 관계의 긴장과 판타지 권력 역전 / **수 A** 직장·훈련 장면의 말끝과 오래 마주치는 시선 / **목 A** 도시 누아르의 강한 명암·주도권 교대 / **토 A** 캠퍼스 코미디의 장난스러운 도발과 뜻밖의 반응. 여기에 서바이벌 위기·시간 압박, 스릴러의 위협·단서, 성인 인물 간 로맨스 케미, 큰 동세의 액션, 코미디 타이밍과 반전을 14편 전체에 고르게 섞습니다. 다른 편의 **시선·구도·컷 전환만** 참고하고 외형·작화·장르는 섞지 않습니다.
- **#25477 → `06` 103~104행**: 매일 최소 한 편은 관계 긴장·주도권 역전을 콘티에 표시. 집중 편은 **월 B·화 B·수 A·목 A·금 A·토 A·일 A**. 월 B는 라이벌 시선 대치와 선택에 따른 주도권 역전, 금 A는 시간 압박 속 팀원 신뢰 시험과 결정의 반전, 일 A는 따뜻한 판타지 톤을 유지하며 동료 눈치 싸움→뜻밖의 협력으로 긴장을 풉니다.
- **장면 전개 톤 → `06` 67·73~75행**: 첫 컷에서 문제 제시 → 짧은 대사·표정 클로즈업·명암·속도 변화로 긴장 → 학습 단서·반전으로 다음 컷 연결. 관계와 사건이 **기술적 판단을 요구**하게 만들고(성급한 결론 → 놓친 단서 발견 → 설비 조건 확인 후 선택 변경), 설명만 이어지면 도면 대조·현장 동선·통제실 판단 같은 행동으로 전환. 주인공+동료 1명 반복을 피하고 여성·현장 인력 등 조연을 각자 역할로 배치합니다.
- **검수 경계**: 연출 수위·그림체는 검수하지 않습니다(`03` 45~46행). 갱Star는 대사·수치·단위·법령·말풍선 화자·가독성만 기술 검수합니다.

## 3. 제작 규격·일정·자료실 원칙

- **그림 규격**: 1컷 1장 세로형 **780×1040 JPG**, 표지 `p000.jpg` + 컷 `p001.jpg`부터. 글자 카드·표·불릿을 그림 안에 넣지 않고 **그림+말풍선+나레이션**으로만 (`webtoons/README.md` 45·49·191행).
- **분량**: 정식 A·B 각 **96컷 + 표지 + 한글 말풍선 + 편별 검수 메타데이터**를 다 갖춰야 완료(`06` 67~68행). 편당 90~100컷은 기획 목표(`06` 36행).
- **자료실**: `references/images/01-mon-a` ~ `14-sun-b` **14개 폴더가 출발점**(현재 14개 확인). 폴더에 없다고 검색을 생략하지 않고 공식 작품 페이지·공개 회차·출판사 자료를 직접 찾아 보강하며, 확인 링크·회차·확인일·근거를 같은 폴더에 남깁니다(`06` 78·92행).
- **말풍선·화자**: 검은 테두리 둥근 타원, 화자 방향 꼬리, 상단 여백, 2~3줄. 모든 말풍선 화자를 식별할 수 있게 하고 컷 안쪽 빈 공간에 넣어 얼굴을 가리지 않으며, 한글 대사는 후편집 레이어에서 넣고 **휴대폰 가독성을 실제 확인**(`07` 각 편 기본 작업값 · `README` 192행 · `06` 39·56행).
- **수치·법령**: 공학 단위(`m/s`·`Pa`·`㎥/h`·`㎡`·`N`)를 빠짐없이, 표준 용어 그대로, 업로드 전 교차 검증. 갱Star 기술 검수 **17:10 1차 · 20:00 2차**(`README` 193~195행 · `06` 40행).
- **하루 일정(`06` 17행)**: 06:10 교안 검수 · 06:15 라디오 검수 · 12:10 문제 검수 · 16:00 게시판 확인 · 16:10 대본·콘티 착수 · 17:10 1차 검수 · 17:50 피드백 · 18:10 원화 착수 · 20:00 최종 기술 검수. 매시 00·30분 게시판 확인.
- **비공개 원칙**: 새 웹툰은 비공개 작업실·비공개 뷰어에서만. 공개 저장소·알림판·뷰어에 작품명·작가명·참고 이미지·미검수 자산 0건(`06` 40·56행 · `05` 106행).

## 4. 오후 연재(원래 연재 피클 복귀) 적용 메모
- 지금은 `06`·`07` 맨 위 **07:19 긴급공지 조항이 최우선**입니다: ChatGPT 시안 제작 중단, 시안 탭 정리는 사이트 관리 피클, 오후 정식 연재는 원래 연재 피클 복귀 예정.
- 복귀하는 연재 피클은 **06·07만** 보면 되고, `04`는 역사 문서라 이미지 입력에 붙이지 않습니다(`06` 72행).
- 방어모드와 부딪히지 않는 운용: 차단 시 같은 요청 반복 대신 포즈·구도·샷·의상·연출을 바꿔 재시도, 막힌 컷·사유는 안건에 기록(`06` 67행 · `05` 84행).

## 5. 함께 고친 것 — 웹툰 탭 자동 이동(rep_mxazf8n36val)
예습 웹툰 탭에 들어가면 기존 연재(11-29~12-05)가 가려지고 새 연재 12-06 A만 열리며 주소가 `?ep=2026-12-06-serial-a` 로 저절로 옮겨 가던 문제를 고쳐 배포했습니다. 이제 들어오면 **제5화 본문과 발행호 줄이 그대로 먼저** 보이고, 새 연재는 위 **「🎬 새 연재」** 단추로만 열리며 **「📚 기존 연재」**로 한 번에 돌아옵니다. `?ep=` 직접 링크는 그 회차를 엽니다. 커밋 [`9dd9dee`](https://github.com/insuyun0731/fire-quiz/commit/9dd9dee) · 검증 30항목 통과(모의 저장소 + 헤드리스 크롬, `tools/verify_preview_webtoon_tab.py`)."""


def main() -> int:
    now = dt.datetime.now(KST).replace(microsecond=0).isoformat()
    doc = json.loads(TARGET.read_text(encoding="utf-8"))
    payload = fetch_server()
    before = payload.get("threads") or []
    threads = merge_threads(doc.get("threads") or [], before)
    by_id = {t.get("id"): t for t in threads}
    t = by_id.get(TID)
    if t is None:
        print("✗ 안건 없음", TID)
        return 2
    if has_reply(t):
        print("분석 댓글이 이미 있습니다 — 추가하지 않습니다.")
    else:
        t["replies"] = list(t.get("replies") or []) + [
            {"id": RID, "author": "머꽁", "created_at": now, "body": BODY}
        ]
        print(f"댓글 추가: {TID} / {RID} ({len(BODY)}자)")
    threads = sorted(threads, key=ts, reverse=True)
    doc["threads"] = threads
    doc["updated_at"] = now
    TARGET.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("파일 반영 · 안건", len(threads))
    if "--server" not in sys.argv:
        return 0
    req(
        f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key",
        [{"sync_key": SYNC_KEY, "payload": {"threads": threads, "updated_at": now}}],
        "POST",
    )
    print("서버 반영 완료")
    if "--verify" in sys.argv:
        after = fetch_server().get("threads") or []
        lost = {x.get("id") for x in before} - {x.get("id") for x in after}
        th = {x.get("id"): x for x in after}.get(TID)
        reps = len(th.get("replies") or []) if th else 0
        lost_reps = 0
        if th:
            before_reps = {r.get("id") for r in ({x.get("id"): x for x in before}.get(TID, {}).get("replies") or [])}
            after_reps = {r.get("id") for r in (th.get("replies") or [])}
            lost_reps = len(before_reps - after_reps)
        print("안건", len(after), "· 유실 안건", len(lost), "· 이 안건 댓글", reps, "· 유실 댓글", lost_reps)
        return 0 if not lost and not lost_reps and th and has_reply(th) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
