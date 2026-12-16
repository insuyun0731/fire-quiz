# 집중 배경음(연주 BGM) 음원 출처·라이선스

공부사이트 머리말 `🎧 집중 배경음` 패널의 **연주 BGM** 채널에서 쓰는 MP3 24곡입니다.
(2026-12-10 4곡 → 2026-12-11 8곡 → 2026-12-12 16곡 → 2026-12-16 24곡)
1~4번 곡은 **Pixabay Content License** 로 배포되는 곡을 2026-12-10 에 내려받아 그대로 두었고
(가공·변형 없음, 256 kbps 스테레오 MP3), 5~8번 곡은 2026-12-11 에 **AI 로 새로 만든 오리지널**입니다.

## 라이선스 요약 — Pixabay Content License

- 출처: <https://pixabay.com/service/license-summary/>
- 상업·비상업 모두 무료로 사용할 수 있고, **출처 표기를 요구하지 않습니다**.
- 가공·편집·재배포도 허용됩니다.
- 금지: 다른 사이트에서 원본 그대로 재판매·재배포(스톡 사이트 형태), 상표·인물 초상 등 다른 권리 침해.
- 네 곡 모두 "YouTube Content ID 등록" 표시가 있습니다. 이는 **유튜브에 그대로 올릴 때
  Content ID 통지가 갈 수 있다**는 뜻이고, 이 사이트에서 스트리밍 재생하는 데는 아무 제약이 없습니다.
  (사이트는 유튜브 업로드가 아니며, 필요하면 각 곡의 Pixabay 라이선스 증명서를 내려받아 두면 됩니다.)

## 2026-12-16 추가 — AI 생성 오리지널 8곡 (갱 님 "bgm 좀 많이 추가해줘 공부용")

가사 없는 순수 연주곡으로 새로 만든 8곡입니다. 세 분위기 묶음마다 8곡씩 맞췄습니다.
앞뒤 무음은 잘라 두었고, 음량은 기존 곡과 같게 맞췄습니다(평균 −14.3 dB, 기존 −14.4 dB).

| 파일 | 분위기 묶음 | 화면 이름 | 길이 | 크기(비트레이트) |
|---|---|---|---|---|
| `rain-lofi.mp3` | ☕ 로파이 · 카페 감성 | ☔ 빗소리 로파이 | 2:26 | 3.5 MB (192 kbps) |
| `cafe-guitar.mp3` | ☕ 로파이 · 카페 감성 | 🎸 아침 카페 기타 | 2:22 | 3.4 MB (192 kbps) |
| `bossa-study.mp3` | ☕ 로파이 · 카페 감성 | 🌴 보사노바 | 2:31 | 3.6 MB (192 kbps) |
| `felt-piano.mp3` | 🎹 클래식 · 어쿠스틱 | ☁️ 펠트 피아노 | 2:23 | 3.4 MB (192 kbps) |
| `harp-strings.mp3` | 🎹 클래식 · 어쿠스틱 | 🎵 하프 현악 | 2:29 | 3.6 MB (192 kbps) |
| `space-ambient.mp3` | 🌙 딥 포커스 · 앰비언트 | 🌌 우주 앰비언트 | 2:31 | 3.6 MB (192 kbps) |
| `alpha-rhodes.mp3` | 🌙 딥 포커스 · 앰비언트 | 🎛️ 알파 로즈 | 2:24 | 3.5 MB (192 kbps) |
| `vinyl-dawn.mp3` | 🌙 딥 포커스 · 앰비언트 | 🌅 새벽 도서관 | 2:26 | 3.5 MB (192 kbps) |

- 길이·비트레이트는 `ffprobe` 로 직접 확인한 값입니다.

## 2026-12-11 추가 — AI 생성 오리지널 4곡

윤인수 님 지시("사운드트랙을 좀 더 추가하자 곡들을 / 공부 집중 잘되는 곡!", "곡이 근데 안끊겨야지")로
아래 4곡을 새로 넣었습니다. **전부 이 프로젝트를 위해 AI 로 만든 오리지널 트랙**이라
외부 저작권·출처 표기 의무가 없습니다. 앞뒤 무음은 잘라 두어 곡이 바로 시작·종료됩니다.

| 파일 | 분위기 묶음 | 화면 이름 | 길이 | 크기(비트레이트) | 비고 |
|---|---|---|---|---|---|
| `night-lofi.mp3` | ☕ 로파이 · 카페 감성 | 🌃 심야 로파이 | 2:24 | 3.4 MB (192 kbps) | AI 생성 오리지널 |
| `deep-focus.mp3` | 🌙 딥 포커스 · 앰비언트 | 🧠 딥 포커스 | 2:23 | 3.4 MB (192 kbps) | AI 생성 오리지널 |
| `library-guitar.mp3` | 🎹 클래식 · 어쿠스틱 | 🎸 도서관 기타 | 2:23 | 3.4 MB (192 kbps) | AI 생성 오리지널 |
| `dawn-cello.mp3` | 🎹 클래식 · 어쿠스틱 | 🎻 새벽 첼로 | 2:23 | 3.4 MB (192 kbps) | AI 생성 오리지널 |

- 8곡 모두 두 대의 `<audio>` 덱 + Web Audio 게인으로 **4초 크로스페이드**하며 넘어갑니다
  (`assets/fx-ambient.js` 의 `XFADE`). 패널에서 "🎚 이어듣기"(기본) / "🔂 한 곡 반복"을 고를 수 있습니다.

## 곡 목록 (2026-12-10 들여온 4곡)

| 파일 | 곡 / 아티스트 | 길이 | 크기(비트레이트) | 받은 곳 | 원본 통계(2026-12-10 기준) |
|---|---|---|---|---|---|
| `lofi-study.mp3` | Lofi Study - Calm Peaceful Chill Hop / **FASSounds** | 2:27 | 4.7 MB (256 kbps) | <https://pixabay.com/music/beats-lofi-study-calm-peaceful-chill-hop-112191/> | 다운로드 285,000+ · Pixabay Editor's Choice |
| `calm-piano.mp3` | Piano Beauty / **Twisterium** | 1:48 | 3.5 MB (256 kbps) | <https://pixabay.com/music/classical-piano-piano-beauty-645793/> | 다운로드 8,431 · Editor's Choice · 잔잔한 솔로 피아노 |
| `cafe-jazz.mp3` | Jazz Coffee Cozy Soothing Relaxing Atmosphere / **Denis-Pavlov-Music** | 5:57 | 11.4 MB (256 kbps) | <https://pixabay.com/music/traditional-jazz-jazz-coffee-cozy-soothing-relaxing-atmosphere-642377/> | 다운로드 1,505 · Editor's Choice · 밤 카페 재즈 피아노 |
| `ambient-piano.mp3` | Meditative (drawing circles) - ambient version / **fugu_vibes (Anton Kochergin)** | 2:55 | 5.6 MB (256 kbps) | <https://pixabay.com/music/meditationspiritual-meditative-drawing-circles-ambient-version-646315/> | 다운로드 707 · Editor's Choice · 앰비언트 피아노 |

> 화면 패널에서는 위 4곡을 분위기에 맞춰 묶어 보여 줍니다 — ☕ 로파이 · 카페 감성(로파이·심야 로파이·카페 재즈) /
> 🎹 클래식 · 어쿠스틱(피아노·도서관 기타·새벽 첼로) / 🌙 딥 포커스 · 앰비언트(앰비언트·딥 포커스).
> (카페 재즈는 아래 표의 `cafe-jazz.mp3`.)

- 길이·비트레이트·채널 수는 내려받은 파일을 `ffprobe` 로 직접 확인한 값입니다.
- 화면에는 `음원 1~4: Pixabay Content License (FASSounds · Twisterium · Denis-Pavlov-Music · fugu_vibes) / 5~24: AI 생성 오리지널`
  한 줄을 패널 맨 아래에 적어 두었습니다(표기 의무는 아니고 예의).

## 바꿀 때

- 파일 이름을 그대로 두고 내용만 바꾸면 브라우저·서비스워커 캐시(fq-bgm)가 옛 파일을 계속 씁니다.
  **이름을 바꾸거나**(예: `lofi-study-2.mp3`) `assets/fx-ambient.js` 의 `TRACKS` 경로를 새 이름으로 고치세요.
- 곡을 더 넣으려면 `assets/fx-ambient.js` 의 `TRACKS` 배열에 한 줄 추가하면 패널에 칸이 하나 늘어납니다.
