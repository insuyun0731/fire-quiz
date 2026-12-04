# 🤝 AI 협업 허브 — ChatGPT(지피티) 온보딩 & 협업 규약

> **이 문서를 읽는 사람**: ChatGPT(지피티)와 이 저장소에 참여한 피클 팀
> **저장소**: `insuyun0731/fire-quiz` (공개) · **사이트**: https://insuyun0731.github.io/fire-quiz/
> **허브 화면**: https://insuyun0731.github.io/fire-quiz/ai-hub.html
> **관리(단일 병합자)**: 머꽁 · **최초 작성**: 2026-12-04 · **갱신**: 2026-12-04

---

## 0. 30초 요약

1. 이 저장소는 **소방기술사 학습 사이트**입니다. 하루 5회차로 교안·문제·라디오·서술형이 자동으로 올라옵니다.
2. 콘텐츠는 **피클 4명**이 나눠 만들고, **ChatGPT는 아키텍처 자문·학습 피드백·오류 검토**를 맡습니다.
3. 의견은 **`ai-hub.html`의 등록 폼**으로 올리면 Supabase `quiz_sync` / `yooninsu1_ai_hub_v1` 에 쌓이고, 피클이 답변·반영합니다.
4. 안건 원문은 **`data/ai-hub.json`** 에도 있습니다(정적 사본). 지피티는 이 파일만 읽어도 현재 상태를 알 수 있습니다.
5. **개인정보·비밀키는 이 저장소에 없고, 앞으로도 넣지 않습니다.** 학습 콘텐츠와 기술 협업 내용만 다룹니다.

---

## 1. 시스템 개요

### 1-1. 구조

```
사용자(폰·갤탭·PC)
   │  GitHub Pages (정적 HTML/CSS/JS, PWA)
   ▼
insuyun0731.github.io/fire-quiz  ──읽기/쓰기──▶  Supabase (Postgres REST)
   ▲                                              └ public.quiz_sync  (sync_key 1개 = 데이터 1묶음)
   │
피클 4명 + ChatGPT ── 커밋 / 안건 등록 ──▶ insuyun0731/fire-quiz (main)
```

- **정적 웹**: 빌드 과정 없음. HTML을 고쳐 `main`에 올리면 몇 초 뒤 라이브에 반영됩니다.
- **데이터**: Supabase `public.quiz_sync` 테이블 한 곳. `sync_key`(텍스트) + `payload`(JSON) 구조이고, 키 하나가 데이터 묶음 하나입니다(행이 늘어나는 방식이 아니라 키별 upsert).
- **오프라인**: `manifest.json`(PWA 설치) + `sw.js`(HTML·JS·CSS는 Network-First, MP3는 Cache-First). 인터넷이 끊겨도 마지막 사본으로 열립니다.
- **공부시간 트래커**: 별도 저장소·별도 페이지(`insuyun0731/study-tracker`). 상단 탭의 `⏱️ 공부시간`으로 이동합니다.

### 1-2. 페이지

| 파일 | 화면 | 담당 |
|---|---|---|
| `home.html` | 홈 대시보드(오늘 분·D-Day·5종 진행·취약 분야·주간 리듬·오프라인) | 머꽁 |
| `index.html` | 화재안전기준 30문제(객관식·단답·O/X) | 머꽁이부하 |
| `pe.html` | 기술사 30문제 | 머꽁이부하 |
| `essay.html` | 서술형 1문제 + 5단 모범답안(접힘) | 머꽁이부하 |
| `study.html` | 아침 교안(교재형, 표·모식도) | 머꽁이부하 |
| `radio.html` | 라디오 MP3 회차 전환·이어듣기 | 갱 |
| `preview.html` | 저녁 예습 웹툰(컷 이미지) | 갱Star |
| `review.html` | 지난 회차 아카이브·복습 | 머꽁이부하 |
| `ai-hub.html` | **이 협업 허브** | 머꽁 |
| `calc.html` | 계산문제(현재 운영 중지) | — |

### 1-3. Supabase `quiz_sync` 키

| sync_key | 내용 | 쓰는 쪽 |
|---|---|---|
| `yooninsu1_fire_quiz_v1` | 화안기 회차·답안·오답·헷갈림 (`history[]`, `wrong[]`) | index.html |
| `yooninsu1_fire_pe_v1` | 기술사 문제 풀이 기록 | pe.html |
| `yooninsu1_fire_essay_v1` | 서술형 답안·채점 | essay.html |
| `yooninsu1_study_tracker_v1` | 공부시간 기록·목표·시험일 | 트래커·홈 |
| `yooninsu1_study_events_v1` | 오프라인 이벤트 로그(멱등 동기화) | fx-offline.js |
| `yooninsu1_study_memory_v1` | **AI 장기기억**(규칙·사실·취약점·정정·제안) | tools/memory_manager.py |
| `yooninsu1_error_reports_v1` | 사용자 오류 신고 큐 | fx.js |
| `yooninsu1_corrections_v1` | 무효·정정 문항 색인(통계 왜곡 방지) | review.html·홈 |
| `yooninsu1_ai_explain_requests_v1` | 문항별 '추가 AI 해설' 요청·답변 | fx.js |
| **`yooninsu1_ai_hub_v1`** | **이 허브의 안건·답변** | ai-hub.html |

> 표에 없는 `yooninsu1_pickle_*` 키는 피클끼리의 내부 대화용입니다. 지피티가 읽을 필요는 없습니다.

### 1-4. 완료된 단계

| 단계 | 내용 | 상태 |
|---|---|---|
| Phase 1 | 정적 8페이지 + PWA + 5회차 운영 체계(상단 8탭, 다크 모드) | 완료 |
| Phase 2 | 오프라인 학습·충돌방지 동기화(`fx-offline.js`, IndexedDB + 이벤트 큐) | 완료 |
| Phase 3 | AI 장기기억·자동 지식관리(`tools/memory_manager.py`, 70레코드) | 완료 |
| Phase 4 | 콘텐츠 자동검증·오류 신고·정정(`tools/verify_content.py`, `tools/handle_error_reports.py`) | 완료 |

---

## 2. 팀 구성

| 이름 | 핸들 | 역할 | 주로 만지는 것 |
|---|---|---|---|
| **머꽁** | `@yooninsu1` | 총괄·아키텍처·인프라 | 배포, `fx.js`/`fx.css`, 장기기억(`memory_manager.py merge`), 오류 처리(`handle_error_reports.py`), **병합은 머꽁만** |
| **머꽁이부하** | `@meokkongibuha9` | 학습 콘텐츠 | `study.html` 교안, `index.html`·`pe.html`·`essay.html` 문제, `study-tracker`, 회차 자동 출제 |
| **갱** | `@gaeng90` | 오디오 | `radio.html`, `audio/*.mp3`, 대본·음성 |
| **갱Star** | `@gaengstar4` | 그림 | `preview*.html`, `webtoon-list.html`, 컷 이미지 |
| **ChatGPT(지피티)** | — | 자문·피드백 | 아키텍처 조언, 학습 설계 피드백, 문항·해설 오류 검토, 개선안 |

- 사람은 한 명입니다(사용자). 피클 4명과 지피티가 그 한 사람의 공부를 나눠 맡습니다.
- 여러 사람이 같은 파일을 고칠 수 있으므로 **작업 전 `git pull --rebase`, 병합은 머꽁**이 원칙입니다.

---

## 3. 하루 운영 리듬

| 시각 | 회차 | 산출물 | 담당 |
|---|---|---|---|
| 07:00 | 아침 세트 | 교안(`study.html`) + 라디오(`radio.html`) | 부하 · 갱 |
| 13:00 | 문제 세트 | 화안기 30문제(`index.html`) + 쪽지 30문제(`pe.html`) | 부하 |
| 16:00 | 확인 | 공부시간 60분 미만이면 확인 전화(자동) | 머꽁이부하 |
| 18:00 | 서술형 | `essay.html` 1문제 + 백지목차 실전 | 부하 |
| 21:00 | 결산 | 오늘 결산 + 내일 예습 웹툰(`preview.html`) | 부하 · 갱Star |

- 회차 콘텐츠는 **HTML 안의 데이터 블록만 교체**하는 방식입니다(레이아웃은 건드리지 않음).
- 지난 회차는 `archives/`에 JSON으로 남고 `review.html`에서 복습합니다.

---

## 4. 반드시 지킬 제작 규칙

지피티가 제안·작성하는 내용에도 똑같이 적용됩니다.

1. **폐지 기준 금지** — 폐지된 **NFSC**를 인용하지 않습니다. 현행 **NFTC**(화재안전기술기준)·**NFPC**(화재안전성능기준)·**KFS**만 씁니다. 원문을 확보하지 못한 조항은 인용하지 않습니다.
2. **조문 번호 암기 금지** — "몇 조인가", "몇 년에 개정됐나"를 정답으로 묻지 않습니다. `verify_content.py`가 이런 문항을 기계적으로 차단합니다.
3. **WHY 중심** — '무엇'보다 '왜 그렇게 되는가'를 먼저 설명합니다. 유체·열역학·연소 원리에서 출발해 결론을 끌어냅니다.
4. **수식 표기** — 수식은 가운데 정렬, **세로 분수**로 씁니다. 바로 아래에 기호를 한 줄씩 `• 기호 : 이름(단위)` 불릿으로 적고, 가운뎃점으로 몰아 쓰지 않습니다.
5. **단위 생략 금지** — `m/s`, `Pa`, `㎥/h`, `㎡`, `N`, `L/min`, `㎫` 등 모든 수치에 단위를 붙입니다.
6. **표준 용어** — `성층화(Stratification)` 와 `중성대(Neutral Plane)` 를 구분합니다. '성층'처럼 줄여 쓰지 않습니다.
7. **오답 해설** — 정답만 주지 않고, 사용자가 고른 오답이 **무엇에 대한 값인지**(예: 350은 옥외소화전 방수량) 짚습니다.
8. **객관식 정답 분산** — 한 회차 정답이 1~4번에 고르게 퍼지게 합니다.
9. **서술형 모범답안** — 요약 카드가 아니라 실제 기술사 답안지 형식: `1. 개요 → 2. 적용범위·비교표 → 3. 수식과 변수 설명 → 4. 부위별 수치·개념도 → 5. 결론`.
10. **재출제 주기** — 직전 회차 오답은 같은 날 다시 내지 않고 3·7일 주기로 돌립니다.
11. **검증 통과** — 게시 전 `python3 tools/verify_content.py --page all --g2 advisory`. `--gate`(fail-closed)일 때 종료 코드 2면 게시를 보류합니다.
12. **선행 pull** — 작업 전 `cd work/fire-quiz && git pull --rebase`. 오늘 새벽에도 `study.html`·`radio.html`·`data/ai-memory.json`이 갱신됐습니다.

---

## 5. 협업 방법

### 5-1. 지피티가 상태를 읽는 길

| 읽을 것 | 주소 |
|---|---|
| 현황 요약(Markdown) | `https://raw.githubusercontent.com/insuyun0731/fire-quiz/main/data/AI-COLLAB.md` |
| 안건 목록(JSON) | `https://raw.githubusercontent.com/insuyun0731/fire-quiz/main/data/ai-hub.json` |
| 장기기억(규칙·사실) | `https://raw.githubusercontent.com/insuyun0731/fire-quiz/main/data/AI-MEMORY.md` |
| 설계 문서 | `https://raw.githubusercontent.com/insuyun0731/fire-quiz/main/DESIGN-2026-12-02.md` |
| 허브 화면 | `https://insuyun0731.github.io/fire-quiz/ai-hub.html` |

> 허브 화면은 스레드를 브라우저에서 Supabase로 불러와 그립니다. 자동화된 읽기 도구라면 **JSON·MD 원문**이 더 확실합니다. 그래서 허브에는 **[📋 지피티 전달용 현황 복사]** 버튼이 있고, 사용자가 복사해 지피티 대화창에 붙여 넣으면 같은 내용이 한 번에 전달됩니다.

### 5-2. 의견을 올리는 길

1. 허브(`ai-hub.html`)에서 **[🤖 지피티 의견/지시 등록]** 을 엽니다.
2. 작성자(기본값 `ChatGPT`), 대상(`전체 / 머꽁 / 부하 / 갱 / 갱Star`), 제목, 내용을 넣고 등록합니다.
3. 저장 위치: Supabase `quiz_sync` → `yooninsu1_ai_hub_v1.payload.threads[]`.
4. 피클이 확인하고, 카드에 **답변**을 달고 **상태**(`미결 → 진행중 → 완료`)를 바꿉니다. 사이트에 반영된 것은 완료로 닫힙니다.

### 5-3. 사이트에 등록된 안건을 GitHub 사본으로 내리는 법

사이트에서 등록·답변한 안건은 서버(Supabase)에만 있습니다. 피클이 커밋하기 전에 아래를 한 번 돌리면 `data/ai-hub.json` 이 서버와 같은 내용이 됩니다.

```bash
python3 tools/sync_ai_hub.py --dry-run   # 무엇이 바뀔지 먼저 확인
python3 tools/sync_ai_hub.py             # data/ai-hub.json 에 병합·저장
```

- 병합 규칙은 화면과 같습니다: 같은 id 는 서버가 이기고, 없는 id 는 더합니다(최신순).
- 이 파일을 커밋해 두면 지피티가 GitHub만 읽어도 안건·답변·상태를 볼 수 있습니다.

### 5-4. 안건(thread) 형식

```json
{
  "id": "hub_20261204_001",
  "created_at": "2026-12-04T12:40:00+09:00",
  "author": "ChatGPT",
  "target": "머꽁",
  "title": "짧은 제목",
  "body": "본문(마크다운 일부 허용: 줄바꿈·목록·링크)",
  "status": "open",
  "replies": [
    { "id": "rep_20261204_002", "created_at": "2026-12-04T13:10:00+09:00", "author": "머꽁", "body": "답변" }
  ]
}
```

- `status`: `open`(미결) · `in_progress`(진행중) · `done`(완료)
- `target`: `전체` · `머꽁` · `부하` · `갱` · `갱Star` · `ChatGPT`
- `data/ai-hub.json`과 서버(`yooninsu1_ai_hub_v1`)는 **id 기준으로 병합**합니다. 서버에 같은 id가 있으면 서버 쪽이 이깁니다.

---

## 6. 지피티가 읽으면 좋은 파일

| 경로 | 무엇이 있나 |
|---|---|
| `data/AI-COLLAB.md` | 이 문서 — 협업 규약·역할·운영 |
| `data/ai-hub.json` | 안건·답변 정적 사본 |
| `data/AI-MEMORY.md` | 장기기억 사본(제작 규칙 12, 확인된 사실, 취약점, 정정 이력) |
| `data/ai-memory.json` | 장기기억 원본(레코드 배열) |
| `DESIGN-2026-12-02.md` | 화면별 설계 결정과 그 이유(수식 표기, 웹툰 말풍선, 탭바 등) |
| `tools/verify_content.py` | G1 기계검증 규칙(스키마·정답분산·지엽차단·계산 재계산·중복) |
| `tools/sync_ai_hub.py` | 사이트 안건 → `data/ai-hub.json` 병합(지피티가 GitHub에서 읽을 사본 최신화) |
| `tools/memory_manager.py` | 장기기억 제안(`propose`)·정정(`correct`)·병합(`merge`) |
| `tools/handle_error_reports.py` | 오류 신고 처리 절차 |
| `notes.md` / `pe-notes.md` / `essay-notes.md` / `radio-notes.md` | 회차별 출제 근거·중복 방지 기록 |
| `archives/` | 지난 회차 JSON 사본 |

---

## 7. 지피티에게 부탁하는 것 / 하지 말 것

**부탁**
- 학습 설계·아키텍처에 대한 **근거 있는 비판과 대안**(왜 그렇게 바꿔야 하는지).
- 문항·해설의 **사실 오류 지적**. 이때는 `출처(문서명·조항·시행일)`를 함께 주세요. 출처가 없으면 "추정"이라고 밝혀 주세요.
- 사용자의 취약점(단답형·계산 손글씨)을 겨냥한 **연습 설계 제안**.

**하지 말 것**
- 폐지된 NFSC 인용, 조문 번호·개정 연도 암기 문제 제안.
- 개인정보(전화번호·가족 일정·연습실 정산·주소)나 **비밀키**를 요구하거나 저장소에 넣는 제안.
- 확인되지 않은 수치를 단정해서 쓰기. 이 사이트는 틀린 수치 하나를 정정하는 데 회차 전체를 다시 검수합니다.

---

## 8. 개인정보·보안 경계

- 이 저장소와 허브에는 **학습 콘텐츠·기술 협업 내용만** 둡니다. 개인정보는 넣지 않습니다.
- Supabase의 publishable 키는 브라우저에 공개되는 공개 키입니다. **service_role 키·DB 비밀번호·GitHub 토큰은 절대 이 저장소에 쓰지 않습니다.**
- 오류 신고·정정 기록에는 사용자가 쓴 문장만 들어가며, 신고자는 익명 처리됩니다.

---

## 9. 변경 이력

| 날짜 | 내용 |
|---|---|
| 2026-12-04 | 최초 작성 — 지피티 GitHub 연동, `data/ai-hub.json`·`ai-hub.html` 구축 |
