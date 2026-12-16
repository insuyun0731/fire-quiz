# 수치 암기송 파일 (`audio/songs/`)

매일 아침 라디오 마지막 코너 「오늘의 수치 암기송」을 따로 저장하는 폴더입니다.
방송 본편(`audio/YYYY-MM-DD.mp3`)에서 그 코너 구간만 떼어 낸 파일이고, `radio.html`의
`🎵 수치 암기송` 탭이 이 폴더와 `data/radio/songs.json`만 보고 카드를 그립니다.

## 파일 규칙

- 이름: `audio/songs/YYYY-MM-DD.mp3` (방송 날짜와 같은 날짜)
- 규격: 본편과 같게 **24 kHz · 48 kbps 모노**
- 분량: **40~70초** — 그날 외우기 어려운 핵심 수치 2~4개만 담는다
- 시작: `2026-12-17` 방송부터 매일 한 곡

## 배포할 때

1. `audio/songs/YYYY-MM-DD.mp3` 커밋
2. `data/radio/songs.json`의 `songs` 배열에 한 줄 추가(`fields` 설명 참고), `updated` 갱신
3. `radio.html`은 고치지 않는다 — 페이지가 `songs.json`을 읽어 목록을 그린다
4. `sw.js`의 `VERSION`만 올려 캐시를 갱신한다

`data/radio/songs.json`이 `radio.html`의 유일한 목록 정본입니다. 파일은 있는데 목록에 없으면
화면에 나오지 않습니다.
