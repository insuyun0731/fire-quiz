/* ============================================================
   집중 배경음 (fx-ambient.js) — 공부 페이지 상단 칩 · 2채널 믹서
   ------------------------------------------------------------
   2026-12-10 2채널 개편 (갑 님 지시: "공부 집중 잘 되는, BGM과 백색소음
   혼합 가능하도록 켜고 끄기")

   · 채널은 둘이고, 서로 끊지 않고 **동시에** 켜서 섞어 들을 수 있다.
       채널 1 — 연주 BGM : MP3 60곡 + 별도 DJ 믹스 — ☕ 로파이·카페 / 🎹 클래식·어쿠스틱 / 🌙 딥 포커스·앰비언트
       채널 2 — 환경음 : 빗소리·모닥불·백색·핑크·브라운·도서관 (Web Audio 합성, 파일 없음)
                           두 대의 덱을 4초 크로스페이드로 이어 DJ 처럼 넘긴다(이어듣기) / 한 곡 반복
                           받아 둔 파일을 <audio> 로 틀고, Web Audio 게인으로 볼륨을 잡는다.
       채널 2 — 환경음   : 빗소리 · 모닥불 · 백색소음 (Web Audio 실시간 합성, 파일 없음)
     각 채널에 독립 켜기/끄기 스위치와 독립 볼륨 슬라이더가 있다.

   · 상단 칩 [🎧 ▶ | ▾]
       본체 = 지금 켜져 있는 소리를 모두 끄기 / 끄면 마지막 조합을 다시 켠다.
       ▾    = 채널별 스위치·곡 선택·볼륨 패널
   · 페이지 안의 라디오·영상(<audio>/<video>)이 재생되면 배경음은 자동으로 멈춘다.
     (우리가 트는 BGM <audio> 는 이 규칙에서 뺀다 — 스스로를 멈추면 안 되니까)
   · 고른 곡·환경음·볼륨은 localStorage(fx_ambient_v2) 에 남는다.

   2026-12-11 (윤인수 님 지시: "사이트 배경음도 듣다가 다른탭 넘어가도 계속
   이어지게 해") — 켜 둔 상태까지 저장해, 페이지·탭을 옮겨도 같은 소리가
   이어지게 했다.
     · 듣던 중에 다른 페이지로 넘어가면 새 페이지가 저장된 재생 상태를 읽어
       스스로 켠다. 곡은 같은 자리에서 이어 붙인다(위치 저장).
     · 브라우저가 자동 재생을 막으면(제스처 없음) 화면을 한 번 누르는 순간
       이어지고, 그 전까지는 조용히 기다린다.
     · 탭을 두 개 열면 먼저 듣던 탭이 양보한다(fx_ambient_owner_v1) —
       같은 곡이 두 번 겹쳐 나지 않는다.
     · 라디오·영상이 시작되면 예전처럼 배경음만 잠시 멈춘다.
   · 음원: Pixabay Content License(출처 표기 의무 없음).
     출처·라이선스 전문은 audio/bgm/LICENSES.md.

   2026-12-16 (갱 님 "bgm좀 많이 추가해줘 공부용") — 연주 BGM 16곡 → 24곡.
     · 칩이 머리말 윗줄, 7탭 줄이 그 아래라 칩 바로 아래에 펼치면 탭을 덮었다.
       이제 머리말(.topbar) 아래에서 펼치고, 새 버전 안내 배너가 있으면 그만큼 비켜
       패널 맨 아래가 가리지 않는다.
   ------------------------------------------------------------ */
(function () {
  "use strict";
  if (window.FXAmbient) return;                 /* 두 번 불러도 한 번만 */

  var LS_KEY = "fx_ambient_v2";
  var LS_OLD = "fx_ambient_v1";
  var POS_KEY = "fx_ambient_pos_v1";      /* 곡 재생 위치 — 페이지를 옮겨도 이어 붙인다 */
  var OWN_KEY = "fx_ambient_owner_v1";    /* 지금 소리를 내는 탭 하나 */
  var BGM_DIR = "audio/bgm/";
  try { if(document.currentScript?.src) BGM_DIR = new URL("../audio/bgm/",document.currentScript.src).href; } catch(e) {}

  /* ── 채널 1: 연주 BGM ───────────────────────────────────────
     file 은 저장소 기준 상대 경로. 길이·비트레이트는 ffprobe 로 확인한 값. */
  /* 2026-12-11 (윤인수 님 "분위기별로 딱 구분해 주고") — 8곡을 세 분위기로 묶는다.
     패널은 이 순서·이 묶음 그대로 그린다. */
  var GROUPS = [
    { id: "cafe",    emoji: "☕", label: "로파이 · 카페 감성",   note: "집중이 막 시작될 때, 배경이 필요한 순간" },
    { id: "classic", emoji: "🎹", label: "클래식 · 어쿠스틱",    note: "손이 가벼워지는 연주곡" },
    { id: "focus",   emoji: "🌙", label: "딥 포커스 · 앰비언트", note: "깊이 파고들 때, 가사·멜로디 없이" }
  ];
  /* 2026-12-12 (윤인수 님 "공부음악 많이좀 추가해") — 8곡 → 16곡.
     새 8곡은 모두 이 프로젝트를 위해 AI 로 만든 오리지널(무음 제거 완료).
     이어듣기(mix)는 이 배열 순서대로 16곡을 돌고, 같은 분위기 안에서 자연스럽게
     섞이도록 세 묶음(cafe → classic → focus) 순서로 배치했다.
     2026-12-16 (갱 님 "거기 사이트 bgm좀 많이 추가해줘 공부용") — 16곡 → 24곡.
     새 8곡도 같은 방식으로 AI 로 만든 가사 없는 연주곡(앞뒤 무음 제거 · 192 kbps).
     묶음마다 8곡씩 맞춰 세 줄이 고르게 찬다. */
  var TRACKS = [
    /* ☕ 로파이 · 카페 감성 (5) */
    { id: "lofi",      group: "cafe",    label: "로파이",       emoji: "🎧", file: BGM_DIR + "lofi-study.mp3",     note: "Lofi Study · 2:27" },
    { id: "nightlofi", group: "cafe",    label: "심야 로파이",  emoji: "🌃", file: BGM_DIR + "night-lofi.mp3",     note: "Night Lofi · 2:27" },
    { id: "cafe",      group: "cafe",    label: "카페 재즈",    emoji: "☕", file: BGM_DIR + "cafe-jazz.mp3",      note: "Jazz Coffee · 5:57" },
    { id: "warmjazz",  group: "cafe",    label: "밤 재즈",      emoji: "🎷", file: BGM_DIR + "warm-jazz.mp3",      note: "Warm Jazz · 2:27" },
    { id: "rhodes",    group: "cafe",    label: "미드나잇 로즈", emoji: "🌜", file: BGM_DIR + "midnight-rhodes.mp3", note: "Midnight Rhodes · 2:27" },
    { id: "rainlofi",  group: "cafe",    label: "빗소리 로파이", emoji: "☔", file: BGM_DIR + "rain-lofi.mp3",      note: "Rain Lofi · 2:26" },
    { id: "cafegtr",   group: "cafe",    label: "아침 카페 기타", emoji: "🎸", file: BGM_DIR + "cafe-guitar.mp3",    note: "Morning Cafe Guitar · 2:22" },
    { id: "bossa",     group: "cafe",    label: "보사노바",     emoji: "🌴", file: BGM_DIR + "bossa-study.mp3",    note: "Bossa Study · 2:31" },
    { id: "maple-window", group: "cafe", label: "빗방울 창가", emoji: "☕", file: BGM_DIR + "maple-window.mp3", note: "빗방울 창가 · 1:24", fresh: true },
    { id: "warm-margin", group: "cafe", label: "따뜻한 책갈피", emoji: "☕", file: BGM_DIR + "warm-margin.mp3", note: "따뜻한 책갈피 · 1:16", fresh: true },
    { id: "cafe-afterglow", group: "cafe", label: "해 질 녘 카페", emoji: "☕", file: BGM_DIR + "cafe-afterglow.mp3", note: "해 질 녘 카페 · 1:19", fresh: true },
    { id: "terrace-letters", group: "cafe", label: "테라스에 쓴 편지", emoji: "☕", file: BGM_DIR + "terrace-letters.mp3", note: "테라스에 쓴 편지 · 1:11", fresh: true },
    /* 🎹 클래식 · 어쿠스틱 (6) */
    { id: "piano",     group: "classic", label: "피아노",       emoji: "🎹", file: BGM_DIR + "calm-piano.mp3",     note: "Piano Beauty · 1:48" },
    { id: "guitar",    group: "classic", label: "도서관 기타",  emoji: "🎸", file: BGM_DIR + "library-guitar.mp3", note: "Library Guitar · 2:26" },
    { id: "cello",     group: "classic", label: "새벽 첼로",    emoji: "🎻", file: BGM_DIR + "dawn-cello.mp3",     note: "Dawn Cello · 2:24" },
    { id: "strings",   group: "classic", label: "실내악 현악",  emoji: "🎼", file: BGM_DIR + "soft-strings.mp3",   note: "Soft Strings · 2:25" },
    { id: "libpiano",  group: "classic", label: "도서관 피아노", emoji: "📖", file: BGM_DIR + "library-piano.mp3",  note: "Library Piano · 2:29" },
    { id: "flute",     group: "classic", label: "숲 플루트",    emoji: "🌿", file: BGM_DIR + "forest-flute.mp3",   note: "Forest Flute · 2:27" },
    { id: "feltpiano", group: "classic", label: "펠트 피아노",  emoji: "☁️", file: BGM_DIR + "felt-piano.mp3",     note: "Felt Piano · 2:23" },
    { id: "harp",      group: "classic", label: "하프 현악",    emoji: "🎵", file: BGM_DIR + "harp-strings.mp3",   note: "Harp Strings · 2:29" },
    { id: "cedar-path", group: "classic", label: "삼나무 오솔길", emoji: "🌿", file: BGM_DIR + "cedar-path.mp3", note: "삼나무 오솔길 · 1:21", fresh: true },
    { id: "paper-boat", group: "classic", label: "종이배의 산책", emoji: "🌿", file: BGM_DIR + "paper-boat.mp3", note: "종이배의 산책 · 1:23", fresh: true },
    { id: "lamplit-room", group: "classic", label: "스탠드 아래 작은 방", emoji: "🌿", file: BGM_DIR + "lamplit-room.mp3", note: "스탠드 아래 작은 방 · 1:28", fresh: true },
    { id: "wind-over-bridge", group: "classic", label: "다리를 건너는 바람", emoji: "🌿", file: BGM_DIR + "wind-over-bridge.mp3", note: "다리를 건너는 바람 · 1:22", fresh: true },
    /* 🌙 딥 포커스 · 앰비언트 (5) */
    { id: "ambient",   group: "focus",   label: "앰비언트",     emoji: "🌙", file: BGM_DIR + "ambient-piano.mp3",  note: "Meditative · 2:55" },
    { id: "deepfocus", group: "focus",   label: "딥 포커스",    emoji: "🧠", file: BGM_DIR + "deep-focus.mp3",     note: "Deep Focus · 2:27" },
    { id: "ocean",     group: "focus",   label: "딥 오션",      emoji: "🌊", file: BGM_DIR + "ocean-synth.mp3",    note: "Ocean Synth · 2:22" },
    { id: "gamma",     group: "focus",   label: "감마 파동",    emoji: "🧘", file: BGM_DIR + "gamma-waves.mp3",    note: "Gamma Waves · 2:25" },
    { id: "rainpiano", group: "focus",   label: "빗소리 피아노", emoji: "🌧️", file: BGM_DIR + "rain-piano.mp3",     note: "Rain Piano · 2:27" },
    { id: "space",     group: "focus",   label: "우주 앰비언트", emoji: "🌌", file: BGM_DIR + "space-ambient.mp3",  note: "Space Ambient · 2:31" },
    { id: "alpha",     group: "focus",   label: "알파 로즈",    emoji: "🎛️", file: BGM_DIR + "alpha-rhodes.mp3",   note: "Alpha Rhodes · 2:24" },
    { id: "vinyldawn", group: "focus",   label: "새벽 도서관",  emoji: "🌅", file: BGM_DIR + "vinyl-dawn.mp3",    note: "Dawn Library · 2:26" },
    { id: "faint-constellation", group: "focus", label: "희미한 별자리", emoji: "🌙", file: BGM_DIR + "faint-constellation.mp3", note: "희미한 별자리 · 1:37", fresh: true },
    { id: "blue-depth", group: "focus", label: "푸른 수심", emoji: "🌙", file: BGM_DIR + "blue-depth.mp3", note: "푸른 수심 · 1:41", fresh: true },
    { id: "first-light", group: "focus", label: "첫 빛의 결", emoji: "🌙", file: BGM_DIR + "first-light.mp3", note: "첫 빛의 결 · 1:33", fresh: true },
    { id: "empty-reading-room", group: "focus", label: "고요한 열람실", emoji: "🌙", file: BGM_DIR + "empty-reading-room.mp3", note: "고요한 열람실 · 1:32", fresh: true }
  ];

  /* 2026-12-25: 4팀 신규 24곡(승인파일 SHA 대조), 기존 36곡 유지.
     장르별 기존 순서 보존. DJ 믹스는 별도 목록/순환, 일반 60곡에 포함하지 않는다. */
  var NEW_TRACKS = [
    { id: "bgm-a01", group: "cafe", label: "창턱의 크림빛 로즈", emoji: "☕", file: BGM_DIR + "a01-cream-rhodes-window.mp3", note: "크림 노트 · 2:40", artist: "크림 노트", fresh: true },
    { id: "bgm-a02", group: "cafe", label: "오후의 카페 벨벳", emoji: "☕", file: BGM_DIR + "a02-afternoon-cafe-velvet.mp3", note: "라운지 모카 · 2:50", artist: "라운지 모카", fresh: true },
    { id: "bgm-a03", group: "classic", label: "펠트 건반 위의 고요", emoji: "🎹", file: BGM_DIR + "a03-sunlight-on-felt-keys.mp3", note: "여린 건반 · 2:37", artist: "여린 건반", fresh: true },
    { id: "bgm-a04", group: "classic", label: "나무 상자 안의 왈츠", emoji: "🎹", file: BGM_DIR + "a04-woodbox-waltz.mp3", note: "소목 공방 삼중주 · 2:48", artist: "소목 공방 삼중주", fresh: true },
    { id: "bgm-a05", group: "focus", label: "잔향 속 오래된 방", emoji: "🌙", file: BGM_DIR + "a05-old-room-in-reverb.mp3", note: "느린 공기 · 2:52", artist: "느린 공기", fresh: true },
    { id: "bgm-a06", group: "focus", label: "은은한 패드의 새벽", emoji: "🌙", file: BGM_DIR + "a06-three-am-quiet-pad.mp3", note: "새벽 창가 · 3:09", artist: "새벽 창가", fresh: true },
    { id: "bgm-b-lofi-01", group: "cafe", label: "자정의 필사 노트", emoji: "☕", file: BGM_DIR + "b_lofi_01.mp3", note: "미드나잇 페이퍼 · 2:25", artist: "미드나잇 페이퍼", fresh: true },
    { id: "bgm-b-lofi-02", group: "cafe", label: "새벽 세 시의 옥상", emoji: "☕", file: BGM_DIR + "b_lofi_02.mp3", note: "달빛 서랍 · 2:27", artist: "달빛 서랍", fresh: true },
    { id: "bgm-b-acoustic-01", group: "classic", label: "느린 왈츠, 빈 교실", emoji: "🎹", file: BGM_DIR + "b_acoustic_01.mp3", note: "하얀 활 · 2:44", artist: "하얀 활", fresh: true },
    { id: "bgm-b-acoustic-02", group: "classic", label: "마루 끝의 어쿠스틱", emoji: "🎹", file: BGM_DIR + "b_acoustic_02.mp3", note: "느린 현 · 2:30", artist: "느린 현", fresh: true },
    { id: "bgm-b-ambient-01", group: "focus", label: "백지의 호흡", emoji: "🌙", file: BGM_DIR + "b_ambient_01.mp3", note: "고요 공방 · 2:45", artist: "고요 공방", fresh: true },
    { id: "bgm-b-ambient-02", group: "focus", label: "고요의 온도", emoji: "🌙", file: BGM_DIR + "b_ambient_02.mp3", note: "안개 공기 · 2:40", artist: "안개 공기", fresh: true },
    { id: "bgm-c01", group: "cafe", label: "비 개인 골목의 나일론 기타", emoji: "☕", file: BGM_DIR + "c-01-rainy-alley-nylon-guitar.mp3", note: "서재의 오후 · 2:47", artist: "서재의 오후", fresh: true },
    { id: "bgm-c02", group: "cafe", label: "창가 커피와 뮤트 트럼펫", emoji: "☕", file: BGM_DIR + "c-02-window-coffee-muted-trumpet.mp3", note: "라디오 벨벳 · 2:58", artist: "라디오 벨벳", fresh: true },
    { id: "bgm-c03", group: "classic", label: "오후 세 시의 핑거스타일", emoji: "🎹", file: BGM_DIR + "c-03-3pm-fingerstyle.mp3", note: "나무결 트리오 · 2:51", artist: "나무결 트리오", fresh: true },
    { id: "bgm-c04", group: "classic", label: "종이 위의 보사 스케치", emoji: "🎹", file: BGM_DIR + "c-04-bossa-sketch-on-paper.mp3", note: "이서율 퀄텟 · 2:44", artist: "이서율 퀄텟", fresh: true },
    { id: "bgm-c05", group: "focus", label: "별빛 테라스의 앰비언트 기타", emoji: "🌙", file: BGM_DIR + "c-05-starlight-terrace-ambient-guitar.mp3", note: "고요한 항구 · 3:07", artist: "고요한 항구", fresh: true },
    { id: "bgm-c06", group: "focus", label: "새벽 서재의 느린 여백", emoji: "🌙", file: BGM_DIR + "c-06-dawn-study-slow-space.mp3", note: "먼지빛 피아노 · 3:13", artist: "먼지빛 피아노", fresh: true },
    { id: "bgm-d-cafe-01", group: "cafe", label: "아침 창가의 에스프레소", emoji: "☕", file: BGM_DIR + "d-cafe-01-morning-espresso.mp3", note: "머꽁 스튜디오 · 2:47", artist: "머꽁 스튜디오", fresh: true },
    { id: "bgm-d-cafe-02", group: "cafe", label: "햇살 든 로스터리", emoji: "☕", file: BGM_DIR + "d-cafe-02-sunlit-roastery.mp3", note: "머꽁 스튜디오 · 2:48", artist: "머꽁 스튜디오", fresh: true },
    { id: "bgm-d-classic-01", group: "classic", label: "새벽 이슬 하프", emoji: "🎹", file: BGM_DIR + "d-classic-01-dawn-harp.mp3", note: "머꽁 앙상블 · 2:49", artist: "머꽁 앙상블", fresh: true },
    { id: "bgm-d-classic-02", group: "classic", label: "맑은 건반의 노트", emoji: "🎹", file: BGM_DIR + "d-classic-02-clear-keys.mp3", note: "머꽁 앙상블 · 2:49", artist: "머꽁 앙상블", fresh: true },
    { id: "bgm-d-focus-01", group: "focus", label: "고요한 몰입의 층", emoji: "🌙", file: BGM_DIR + "d-focus-01-still-study-depth.mp3", note: "머꽁 앰비언트 · 2:46", artist: "머꽁 앰비언트", fresh: true },
    { id: "bgm-d-focus-02", group: "focus", label: "밤샘의 잔향", emoji: "🌙", file: BGM_DIR + "d-focus-02-obsidian-silence.mp3", note: "머꽁 앰비언트 · 2:44", artist: "머꽁 앰비언트", fresh: true }
  ];
  TRACKS = GROUPS.reduce(function(list,g){return list.concat(TRACKS.filter(function(t){return t.group===g.id;}),NEW_TRACKS.filter(function(t){return t.group===g.id;}));},[]);
  var DJ_TRACKS = [
    { id: "bgm-dj-a", group: "dj", label: "A팀 연속 DJ 믹스", emoji: "🎚", file: BGM_DIR + "a-dj-mix-2026-12-24.mp3", note: "카페·펠트 피아노·공간음 · 15:27", fresh: true },
    { id: "bgm-dj-b", group: "dj", label: "B팀 연속 DJ 믹스", emoji: "🎚", file: BGM_DIR + "b_dj_mix_01.mp3", note: "로파이·어쿠스틱·앰비언트 · 14:41", fresh: true },
    { id: "bgm-dj-c", group: "dj", label: "C팀 연속 DJ 믹스", emoji: "🎚", file: BGM_DIR + "c-team-dj-mix-2026-12-24.mp3", note: "재즈·보사·기타·공간음 · 16:39", fresh: true },
    { id: "bgm-dj-d", group: "dj", label: "D팀 연속 DJ 믹스", emoji: "🎚", file: BGM_DIR + "d-mix-01-continuous-focus.mp3", note: "카페·클래식·딥 포커스 · 15:34", fresh: true }
  ];
  var ALL_TRACKS = TRACKS.concat(DJ_TRACKS);
  var DJ_GROUP = {id:"dj",emoji:"🎚",label:"연속 DJ 믹스 · 4개",note:"곡 사이가 미리 믹싱된 긴 음악"};

  /* ── 채널 2: 환경음·백색소음 ────────────────────────────────────
     2026-12-12 (윤인수 님 "백색소음도 하고") — 빗소리·모닥불·백색소음 3종에
     핑크 노이즈 · 브라운 노이즈 · 도서관 소음 3종을 더해 6종으로 넓혔다.
     모두 Web Audio 로 그 자리에서 합성하므로 내려받는 파일이 없다. */
  var ENVS = [
    { id: "rain",   label: "빗소리",    emoji: "🌧️" },
    { id: "fire",   label: "모닥불",    emoji: "🔥" },
    { id: "white",  label: "백색소음",  emoji: "⚪" },
    { id: "pink",   label: "핑크 노이즈", emoji: "🌸" },
    { id: "brown",  label: "브라운 노이즈", emoji: "🟤" },
    { id: "library", label: "도서관",   emoji: "📚" }
  ];

  var state = {
    bgm: { on: false, track: "lofi", vol: 0.5, mode: "mix" },   /* mode: mix(이어듣기·기본) | loop(한 곡 반복) */
    env: { on: false, kind: "rain", vol: 0.35 },
    last: { bgm: true, env: false },     /* 칩을 눌러 다시 켤 때의 조합 */
    /* want = 사용자가 켜 두려는 상태. autoPaused(라디오)·다른 탭 양보 때는
       on 만 내리고 want 는 그대로 둔다 — 다음 페이지에서 이어지도록. */
    want: { bgm: false, env: false },
    autoPaused: false,
    blocked: false,                      /* 자동 재생이 막혀 첫 터치를 기다리는 중 */
    error: ""
  };

  var NOTE_IDLE = "두 소리를 함께 켜서 섞어 들을 수 있어요.";
  var NOTE_AUTO = "라디오가 재생 중이라 배경음을 멈춰 두었어요.";
  var NOTE_BLOCK = "듣던 소리를 이어 놓았어요. 화면을 한 번 누르면 바로 나옵니다.";
  var NOTE_ERROR = "음원을 불러오지 못했어요. 잠시 뒤 다시 눌러 주세요.";

  function oneOf(list, id) {
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return list[0];
  }
  function trackMeta(id) { return oneOf(ALL_TRACKS, id); }
  function envMeta(id) { return oneOf(ENVS, id); }
  function clamp01(v) { v = Number(v); return isFinite(v) ? Math.min(1, Math.max(0, v)) : 0; }

  /* ── 저장된 설정 ─────────────────────────────────────────── */
  (function load() {
    function apply(o, legacy) {
      if (!o || typeof o !== "object") return;
      if (o.bgm && typeof o.bgm === "object") {
        if (o.bgm.track && oneOf(ALL_TRACKS, o.bgm.track).id === o.bgm.track) state.bgm.track = o.bgm.track;
        if (o.bgm.vol != null) state.bgm.vol = clamp01(o.bgm.vol);
        if (o.bgm.mode === "mix" || o.bgm.mode === "loop") state.bgm.mode = o.bgm.mode;
      }
      if (o.env && typeof o.env === "object") {
        if (o.env.kind && oneOf(ENVS, o.env.kind).id === o.env.kind) state.env.kind = o.env.kind;
        if (o.env.vol != null) state.env.vol = clamp01(o.env.vol);
      } else if (legacy) {
        /* 옛 판(v1): kind 하나·vol 하나. 로파이였으면 빗소리로 옮긴다. */
        if (o.kind && oneOf(ENVS, o.kind).id === o.kind) state.env.kind = o.kind;
        if (o.vol != null) state.env.vol = clamp01(o.vol);
      }
      if (o.last && typeof o.last === "object") {
        state.last.bgm = !!o.last.bgm;
        state.last.env = !!o.last.env;
      }
      if (o.play && typeof o.play === "object") {
        state.want.bgm = !!o.play.bgm;
        state.want.env = !!o.play.env;
      }
    }
    try { apply(JSON.parse(localStorage.getItem(LS_KEY) || "null"), false); } catch (e) {}
    try {
      var old = JSON.parse(localStorage.getItem(LS_OLD) || "null");
      if (old && !localStorage.getItem(LS_KEY)) apply(old, true);
    } catch (e) {}
  })();

  function save() {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify({
        bgm: { track: state.bgm.track, vol: state.bgm.vol, mode: state.bgm.mode },
        env: { kind: state.env.kind, vol: state.env.vol },
        last: { bgm: !!state.last.bgm, env: !!state.last.env },
        play: { bgm: !!state.want.bgm, env: !!state.want.env }
      }));
    } catch (e) {}
  }

  /* ── 오디오 엔진 ───────────────────────────────────────────
     analyser 하나에 두 채널(연주 BGM·환경음)의 게인을 모아 섞는다.
     채널마다 게인이 따로라 한쪽을 줄여도 다른 쪽이 따라 죽지 않는다. */
  var engine = {
    ctx: null, analyser: null,
    bgmGain: null, envGain: null,
    /* 2026-12-11 — 한 곡 끝에서 뚝 끊기지 않도록 <audio> 를 두 대(덱 A·B) 둔다.
       지금 소리 나는 덱(active)이 끝나기 4초 전에 다른 덱에서 다음 곡을 켜고,
       두 덱의 게인을 4초에 걸쳐 서로 바꾼다(DJ 크로스페이드). */
    decks: [null, null], active: 0, xfading: false, watch: null,
    el: null, elTrack: "",            /* 호환용 — active 덱의 element/곡 id 를 가리킨다 */
    scene: null, buffers: {}
  };
  /* 모바일에서는 교차 덱의 두 번째 play()가 제한되거나 멈출 수 있다.
     사용자가 시작한 동일 audio 요소를 유지하고 종료 이벤트에서 다음 곡을 재생한다. */
  var IOS = /iPhone|iPad|iPod/i.test(navigator.userAgent || "") ||
    (/Mac/i.test(navigator.platform || "") && Number(navigator.maxTouchPoints || 0) > 1);
  var SINGLE_DECK = IOS || /Android/i.test(navigator.userAgent || "") || Number(navigator.maxTouchPoints || 0) > 0;
  // Android native media volume works independently from Web Audio context suspension.
  var NATIVE_BGM = SINGLE_DECK && !IOS;
  var ADVANCE_REV = "2026-12-25-60tracks-dj4-isolated";
  var XFADE = 4.0;                    /* 초 — 곡 끝 4초 전부터 겹쳐 넘긴다 */
  var envToken = 0;
  var bgmToken = 0;

  /* ── 페이지·탭을 건너 이어 듣기 (2026-12-11) ───────────────
     · TAB_ID : 이 탭의 이름. OWN_KEY 에 적어 두고, 다른 탭이 적으면 양보한다.
     · 듣고 있던 곡의 위치를 POS_KEY 에 적어, 새 페이지가 같은 자리에서 이어 붙인다. */
  var TAB_ID = "t" + Math.random().toString(36).slice(2) + Date.now().toString(36);
  var beat = null;
  var seekFor = "";          /* 이번 재생에서 위치를 맞춰야 할 곡 id */

  function hasActivation() {
    try {
      if (!navigator.userActivation) return true;
      return !!navigator.userActivation.hasBeenActive;
    } catch (e) { return true; }
  }

  function claim() {
    try { localStorage.setItem(OWN_KEY, JSON.stringify({ id: TAB_ID, ts: Date.now() })); } catch (e) {}
  }

  function startBeat() {
    if (!isAudible()) return;
    claim();
    if (beat) return;
    beat = setInterval(function () {
      if (isAudible()) claim();
    }, 4000);
  }

  function activeDeck() { return engine.decks[engine.active]; }
  function isAudible(){return !!((state.bgm.on&&engine.el&&!engine.el.paused&&!engine.el.ended&&!state.starting)||(state.env.on&&engine.scene&&engine.ctx&&engine.ctx.state==="running"));}
  var bgmSession=false;
  function pauseOtherMedia(){
    document.querySelectorAll("audio,video").forEach(function(a){if(isMediaEl(a)&&!a.paused)try{a.pause();}catch(e){}});
    if(window.FXMediaRouter)window.FXMediaRouter.external();
  }
  function sessionBgm(){
    if(!navigator.mediaSession||!state.bgm.on)return;
    if(!bgmSession){if(window.FXMediaRouter)window.FXMediaRouter.external();bgmSession=true;}
    var ms=navigator.mediaSession,tr=trackMeta(state.bgm.track);
    try{if(window.MediaMetadata)ms.metadata=new MediaMetadata({title:tr.label||tr.id,artist:tr.artist||"소방패스 집중 BGM"});ms.playbackState="playing";}catch(e){}
    var actions={play:function(){setBgm(true);},pause:function(){setBgm(false);},stop:function(){setBgm(false);},previoustrack:function(){setTrack(stepTrackId(state.bgm.track,-1));},nexttrack:function(){setTrack(stepTrackId(state.bgm.track,1));}};
    Object.keys(actions).forEach(function(k){try{ms.setActionHandler(k,actions[k]);}catch(e){}});
    ["seekto","seekbackward","seekforward"].forEach(function(k){try{ms.setActionHandler(k,null);}catch(e){}});
  }
  function pauseSession(){if(bgmSession&&navigator.mediaSession)try{navigator.mediaSession.playbackState="paused";}catch(e){}}
  

  function savePos(force, paused) {
    var d = activeDeck();
    if (!d) return;
    if (!force && !state.bgm.on) return;
    var t = Number(d.el.currentTime || 0);
    if (force && !(t > 0.5)) return;      /* 아직 트지 않은 곡으로 저장된 자리를 지우지 않는다 */
    try {
      localStorage.setItem(POS_KEY, JSON.stringify({
        track: d.track,
        t: t,
        at: Date.now(), paused: !!paused
      }));
    } catch (e) {}
  }

  /* 저장된 자리 — 같은 곡을 듣고 있었을 때만. 페이지를 옮긴 시간만큼 앞으로 보낸다. */
  function savedPos(trackId) {
    var o = null;
    try { o = JSON.parse(localStorage.getItem(POS_KEY) || "null"); } catch (e) { o = null; }
    if (!o || o.track !== trackId) return 0;
    var t = Number(o.t) || 0;
    if (t < 1) return 0;
    var gap = o.paused ? 0 : Math.max(0, (Date.now() - (Number(o.at) || Date.now())) / 1000);
    return t + Math.min(gap, 2.5);       /* 페이지를 바꾸는 사이가 지나간 만큼 */
  }

  function applySavedPos(el, trackId) {
    var t = savedPos(trackId);
    if (!t) return;
    function put() {
      try {
        var d = Number(el.duration) || 0;
        var v = d > 0 ? (t % d) : t;
        if (v > 0.5) el.currentTime = v;
      } catch (e) {}
    }
    if (el.readyState >= 1) { put(); return; }
    var once = function () {
      el.removeEventListener("loadedmetadata", once);
      el.removeEventListener("canplay", once);
      put();
    };
    el.addEventListener("loadedmetadata", once);
    el.addEventListener("canplay", once);
  }

  /* 자동 재생이 막혔을 때 — 화면의 첫 터치에서 이어서 튼다 */
  var gestureArmed = false;
  function armGesture() {
    if (gestureArmed) return;
    gestureArmed = true;
    var fire = function (ev) {
      /* 칩·설정 패널 안을 누른 것은 그 버튼이 직접 처리한다 */
      var t = ev && ev.target;
      if (t && t.closest && t.closest("[data-fx-ambient],#fxAmbPop")) return;
      gestureArmed = false;
      ["pointerdown", "keydown", "touchstart"].forEach(function (k) {
        document.removeEventListener(k, fire, true);
      });
      state.blocked = false;
      if (state.want.bgm) state.bgm.on = true;
      if (state.want.env) state.env.on = true;
      if (engine.ctx && engine.ctx.state === "suspended") {
        try { engine.ctx.resume(); } catch (e) {}
      }
      paint();
      syncAll();
      startBeat();
    };
    ["pointerdown", "keydown", "touchstart"].forEach(function (k) {
      document.addEventListener(k, fire, true);
    });
  }

  /* 다른 탭이 소리를 내기 시작하면 이 탭은 조용히 양보한다(저장된 상태는 그대로) */
  function yieldTo(otherId) {
    if (!otherId || otherId === TAB_ID) return;
    if (!state.bgm.on && !state.env.on) return;
    bgmSession=false;
    if(beat){clearInterval(beat);beat=null;}
    state.autoPaused = false;
    state.bgm.on = false;
    state.env.on = false;
    paint();
    syncAll();
  }
  window.addEventListener("storage", function (ev) {
    if (ev.key !== OWN_KEY || !ev.newValue) return;
    var o = null;
    try { o = JSON.parse(ev.newValue); } catch (e) { o = null; }
    if (!o || !o.id) return;
    if (Date.now() - (Number(o.ts) || 0) > 8000) return;   /* 옛 흔적은 무시 */
    yieldTo(o.id);
  });

  function ensureCtx() {
    if (!engine.ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { engine.ctx = new AC(); } catch (e) { return null; }
      var ctx = engine.ctx;
      engine.bgmGain = ctx.createGain(); engine.bgmGain.gain.value = 0;
      engine.envGain = ctx.createGain(); engine.envGain.gain.value = 0;
      engine.analyser = ctx.createAnalyser();
      engine.analyser.fftSize = 2048;
      engine.bgmGain.connect(engine.analyser);
      engine.envGain.connect(engine.analyser);
      engine.analyser.connect(ctx.destination);
    }
    if (engine.ctx.state === "suspended") { try { engine.ctx.resume(); } catch (e) {} }
    return engine.ctx;
  }

  function gainForVol(v) {
    /* 0~1 → 체감 볼륨. 100% 도 과하지 않게(0.9) 두고, 작은 쪽은 급히 줄인다. */
    return Math.pow(clamp01(v), 1.5) * 0.9;
  }

  function rampTo(param, value, sec) {
    var ctx = engine.ctx;
    if (!ctx || !param) return;
    var t = ctx.currentTime;
    try {
      param.cancelScheduledValues(t);
      param.setValueAtTime(param.value, t);
      param.linearRampToValueAtTime(value, t + Math.max(0.01, sec));
    } catch (e) { param.value = value; }
  }

  /* ── 노이즈 버퍼(이음매 없이 반복) ───────────────────────────
     끝과 처음 값을 짧게 섞어 두어, 8초마다 '툭' 하는 이음매가 없다. */
  function noiseBuffer(ctx, seconds, channels) {
    var sr = ctx.sampleRate;
    var n = Math.max(1024, Math.floor(sr * seconds));
    var fade = Math.min(Math.floor(sr * 0.1), Math.floor(n / 4));
    var buf = ctx.createBuffer(channels || 1, n, sr);
    for (var ch = 0; ch < buf.numberOfChannels; ch++) {
      var d = buf.getChannelData(ch);
      var last = 0;
      for (var i = 0; i < n; i++) {
        var w = Math.random() * 2 - 1;
        last = (last + 0.02 * w) / 1.02;        /* 브라운 노이즈 */
        d[i] = last * 3.4;
      }
      for (var j = 0; j < fade; j++) {
        var t = j / fade;
        d[j] = d[j] * t + d[n - fade + j] * (1 - t);
      }
    }
    return buf;
  }

  function whiteBuffer(ctx, seconds) {
    var sr = ctx.sampleRate;
    var n = Math.floor(sr * seconds);
    var fade = Math.min(Math.floor(sr * 0.1), Math.floor(n / 4));
    var buf = ctx.createBuffer(2, n, sr);
    for (var ch = 0; ch < 2; ch++) {
      var d = buf.getChannelData(ch);
      for (var i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
      for (var j = 0; j < fade; j++) {
        var t = j / fade;
        d[j] = d[j] * t + d[n - fade + j] * (1 - t);
      }
    }
    return buf;
  }

  function brown(ctx) {
    if (!engine.buffers.brown) engine.buffers.brown = noiseBuffer(ctx, 8, 2);
    return engine.buffers.brown;
  }
  function white(ctx) {
    if (!engine.buffers.white) engine.buffers.white = whiteBuffer(ctx, 1);
    return engine.buffers.white;
  }

  /* 핑크 노이즈 — 옥타브마다 에너지가 절반(1/f). 백색보다 귀가 편하고,
     빗소리·바람 같은 '자연스러운' 바탕이 된다. (Paul Kellet 방식) */
  function pinkBuffer(ctx, seconds) {
    var sr = ctx.sampleRate;
    var n = Math.max(1024, Math.floor(sr * (seconds || 8)));
    var fade = Math.min(Math.floor(sr * 0.1), Math.floor(n / 4));
    var buf = ctx.createBuffer(2, n, sr);
    for (var ch = 0; ch < 2; ch++) {
      var d = buf.getChannelData(ch);
      var b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (var i = 0; i < n; i++) {
        var w = Math.random() * 2 - 1;
        b0 = 0.99886 * b0 + w * 0.0555179;
        b1 = 0.99332 * b1 + w * 0.0750759;
        b2 = 0.96900 * b2 + w * 0.1538520;
        b3 = 0.86650 * b3 + w * 0.3104856;
        b4 = 0.55000 * b4 + w * 0.5329522;
        b5 = -0.7616 * b6 - w * 0.0168980;
        d[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11;
        b6 = w * 0.115926;
      }
      for (var j = 0; j < fade; j++) {
        var t = j / fade;
        d[j] = d[j] * t + d[n - fade + j] * (1 - t);
      }
    }
    return buf;
  }

  function pink(ctx) {
    if (!engine.buffers.pink) engine.buffers.pink = pinkBuffer(ctx, 8);
    return engine.buffers.pink;
  }

  /* 노이즈 한 겹을 만들어 out 에 붙이는 공통 틀
     kind, buffer, 필터 설정만 다르고 정지 처리는 같다. */
  function noiseScene(kind, ctx, build) {
    var out = ctx.createGain();
    out.gain.value = 0;
    var nodes = [];
    var timers = [];
    build(out, nodes, timers);
    return {
      kind: kind, out: out,
      stop: function () {
        for (var i = 0; i < timers.length; i++) clearInterval(timers[i]);
        for (var j = 0; j < nodes.length; j++) { try { nodes[j].stop(); } catch (e) {} }
        try { out.disconnect(); } catch (e) {}
      }
    };
  }

  function panner(ctx, pan) {
    if (!ctx.createStereoPanner) return null;
    var p = ctx.createStereoPanner();
    p.pan.value = Math.max(-1, Math.min(1, pan));
    return p;
  }

  /* ── 🌧️ 빗소리 ───────────────────────────────────────────── */
  function buildRain(ctx) {
    var out = ctx.createGain();
    out.gain.value = 0;
    var nodes = [];
    var timers = [];

    var src = ctx.createBufferSource();
    src.buffer = brown(ctx); src.loop = true;
    var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 1750; lp.Q.value = 0.7;
    var body = ctx.createGain(); body.gain.value = 0.62;
    src.connect(lp); lp.connect(body); body.connect(out);

    /* 살짝 다른 속도의 층 — 같은 버퍼를 겹쳐 두면 비가 '지나가는' 느낌이 난다 */
    var src2 = ctx.createBufferSource(); src2.buffer = src.buffer; src2.loop = true; src2.playbackRate.value = 1.27;
    var bp = ctx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 860; bp.Q.value = 0.65;
    var mid = ctx.createGain(); mid.gain.value = 0.34;
    src2.connect(bp); bp.connect(mid); mid.connect(out);

    /* 아주 느린 숨결 — 필터가 천천히 열렸다 닫힌다 */
    var lfo = ctx.createOscillator(); lfo.frequency.value = 0.06;
    var lfoAmt = ctx.createGain(); lfoAmt.gain.value = 340;
    lfo.connect(lfoAmt); lfoAmt.connect(lp.frequency);

    src.start(0); src2.start(0); lfo.start();
    nodes.push(src, src2, lfo);

    function drop() {
      var t = ctx.currentTime + 0.01;
      var o = ctx.createOscillator(); o.type = "sine";
      var f = 760 + Math.random() * 1500;
      o.frequency.setValueAtTime(f, t);
      o.frequency.exponentialRampToValueAtTime(f * 0.58, t + 0.09);
      var g = ctx.createGain();
      var peak = 0.012 + Math.random() * 0.032;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(peak, t + 0.004);
      g.gain.exponentialRampToValueAtTime(0.00005, t + 0.1 + Math.random() * 0.09);
      var p = panner(ctx, Math.random() * 1.4 - 0.7);
      o.connect(g);
      if (p) { g.connect(p); p.connect(out); } else g.connect(out);
      o.start(t); o.stop(t + 0.32);
    }
    timers.push(setInterval(function () {
      if (Math.random() < 0.58) drop();
    }, 210));

    return {
      kind: "rain", out: out,
      stop: function () {
        for (var i = 0; i < timers.length; i++) clearInterval(timers[i]);
        for (var j = 0; j < nodes.length; j++) { try { nodes[j].stop(); } catch (e) {} }
        try { out.disconnect(); } catch (e) {}
      }
    };
  }

  /* ── 🔥 모닥불 ───────────────────────────────────────────── */
  function buildFire(ctx) {
    var out = ctx.createGain();
    out.gain.value = 0;
    var nodes = [];
    var timers = [];

    var buf = brown(ctx);
    var rumble = ctx.createBufferSource(); rumble.buffer = buf; rumble.loop = true;
    var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 300; lp.Q.value = 0.9;
    var rg = ctx.createGain(); rg.gain.value = 0.72;
    rumble.connect(lp); lp.connect(rg); rg.connect(out);

    var air = ctx.createBufferSource(); air.buffer = buf; air.loop = true; air.playbackRate.value = 0.71;
    var lp2 = ctx.createBiquadFilter(); lp2.type = "lowpass"; lp2.frequency.value = 150;
    var ag = ctx.createGain(); ag.gain.value = 0.5;
    air.connect(lp2); lp2.connect(ag); ag.connect(out);

    rumble.start(0); air.start(0);
    nodes.push(rumble, air);

    function crackle(big) {
      var t = ctx.currentTime + 0.005;
      var s = ctx.createBufferSource();
      s.buffer = white(ctx);
      var band = ctx.createBiquadFilter();
      band.type = "bandpass";
      band.frequency.value = big ? 380 + Math.random() * 420 : 900 + Math.random() * 2300;
      band.Q.value = big ? 1.0 : 1.5;
      var g = ctx.createGain();
      var dur = big ? 0.09 + Math.random() * 0.08 : 0.018 + Math.random() * 0.05;
      var peak = big ? 0.05 + Math.random() * 0.1 : 0.025 + Math.random() * 0.11;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(peak, t + 0.003);
      g.gain.exponentialRampToValueAtTime(0.00004, t + dur);
      var p = panner(ctx, Math.random() * 1.2 - 0.6);
      s.connect(band); band.connect(g);
      if (p) { g.connect(p); p.connect(out); } else g.connect(out);
      s.start(t, Math.random() * 0.6, dur + 0.05);
      try { s.stop(t + dur + 0.06); } catch (e) {}
    }
    timers.push(setInterval(function () {
      var r = Math.random();
      if (r < 0.09) crackle(true);
      else if (r < 0.46) crackle(false);
    }, 170));

    return {
      kind: "fire", out: out,
      stop: function () {
        for (var i = 0; i < timers.length; i++) clearInterval(timers[i]);
        for (var j = 0; j < nodes.length; j++) { try { nodes[j].stop(); } catch (e) {} }
        try { out.disconnect(); } catch (e) {}
      }
    };
  }

  /* ── ⚪ 백색소음 ─────────────────────────────────────────────
     날 것의 화이트 노이즈는 귀가 아프다. 5.5kHz 위를 부드럽게 깎고
     아주 낮은 숨결(0.07Hz)을 얹어 '쉬이-' 하는 바람 같은 결로 만든다.
     잔잔한 배경음악과 섞어도 말소리·발소리를 덮어 주는 쪽이 목적. */
  function buildWhite(ctx) {
    var out = ctx.createGain();
    out.gain.value = 0;
    var nodes = [];

    var src = ctx.createBufferSource();
    src.buffer = white(ctx); src.loop = true;
    var hp = ctx.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 180; hp.Q.value = 0.6;
    var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 5500; lp.Q.value = 0.5;
    var body = ctx.createGain(); body.gain.value = 0.16;
    src.connect(hp); hp.connect(lp); lp.connect(body); body.connect(out);

    /* 아주 옅은 저역 바닥 — 고역만 있으면 '치직' 거려 오래 못 듣는다 */
    var src2 = ctx.createBufferSource();
    src2.buffer = brown(ctx); src2.loop = true; src2.playbackRate.value = 0.9;
    var lp2 = ctx.createBiquadFilter(); lp2.type = "lowpass"; lp2.frequency.value = 420;
    var low = ctx.createGain(); low.gain.value = 0.4;
    src2.connect(lp2); lp2.connect(low); low.connect(out);

    var lfo = ctx.createOscillator(); lfo.frequency.value = 0.07;
    var lfoAmt = ctx.createGain(); lfoAmt.gain.value = 0.06;
    lfo.connect(lfoAmt); lfoAmt.connect(body.gain);

    src.start(0); src2.start(0); lfo.start();
    nodes.push(src, src2, lfo);

    return {
      kind: "white", out: out,
      stop: function () {
        for (var j = 0; j < nodes.length; j++) { try { nodes[j].stop(); } catch (e) {} }
        try { out.disconnect(); } catch (e) {}
      }
    };
  }

  /* ── 🌸 핑크 노이즈 — 백색보다 부드러운 바탕 ───────────────── */
  function buildPink(ctx) {
    return noiseScene("pink", ctx, function (out, nodes, timers) {
      var src = ctx.createBufferSource();
      src.buffer = pink(ctx); src.loop = true;
      var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 7200; lp.Q.value = 0.4;
      var body = ctx.createGain(); body.gain.value = 0.5;
      src.connect(lp); lp.connect(body); body.connect(out);

      /* 아주 느린 숨결 — 0.05Hz 로 필터가 열렸다 닫힌다 */
      var lfo = ctx.createOscillator(); lfo.frequency.value = 0.05;
      var amt = ctx.createGain(); amt.gain.value = 900;
      lfo.connect(amt); amt.connect(lp.frequency);

      src.start(0); lfo.start();
      nodes.push(src, lfo);
    });
  }

  /* ── 🟤 브라운 노이즈 — 낮게 깔리는 진동(집중·수면) ─────────── */
  function buildBrown(ctx) {
    return noiseScene("brown", ctx, function (out, nodes, timers) {
      var src = ctx.createBufferSource();
      src.buffer = brown(ctx); src.loop = true;
      var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 620; lp.Q.value = 0.5;
      var g = ctx.createGain(); g.gain.value = 0.85;
      src.connect(lp); lp.connect(g); g.connect(out);

      /* 아주 옅은 고역 결 — 저역만 있으면 '먹먹'해서 */
      var air = ctx.createBufferSource();
      air.buffer = white(ctx); air.loop = true; air.playbackRate.value = 0.5;
      var hp = ctx.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 3200;
      var ag = ctx.createGain(); ag.gain.value = 0.035;
      air.connect(hp); hp.connect(ag); ag.connect(out);

      src.start(0); air.start(0);
      nodes.push(src, air);
    });
  }

  /* ── 📚 도서관 — 낮은 방 안 울림 + 드문드문 책장 넘기는 소리 ── */
  function buildLibrary(ctx) {
    return noiseScene("library", ctx, function (out, nodes, timers) {
      var src = ctx.createBufferSource();
      src.buffer = brown(ctx); src.loop = true;
      var lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 380; lp.Q.value = 0.6;
      var g = ctx.createGain(); g.gain.value = 0.55;
      src.connect(lp); lp.connect(g); g.connect(out);

      var air = ctx.createBufferSource();
      air.buffer = pink(ctx); air.loop = true; air.playbackRate.value = 0.82;
      var bp = ctx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 1500; bp.Q.value = 0.5;
      var ag = ctx.createGain(); ag.gain.value = 0.05;
      air.connect(bp); bp.connect(ag); ag.connect(out);

      src.start(0); air.start(0);
      nodes.push(src, air);

      /* 책장 넘기는 '사락' — 아주 드물게, 아주 작게 */
      function turn() {
        var t = ctx.currentTime + 0.01;
        var s = ctx.createBufferSource();
        s.buffer = white(ctx);
        var band = ctx.createBiquadFilter();
        band.type = "bandpass";
        band.frequency.value = 2400 + Math.random() * 1800;
        band.Q.value = 0.8;
        var e = ctx.createGain();
        var peak = 0.012 + Math.random() * 0.02;
        var dur = 0.06 + Math.random() * 0.09;
        e.gain.setValueAtTime(0.0001, t);
        e.gain.exponentialRampToValueAtTime(peak, t + 0.012);
        e.gain.exponentialRampToValueAtTime(0.00004, t + dur);
        var p = panner(ctx, Math.random() * 1.2 - 0.6);
        s.connect(band); band.connect(e);
        if (p) { e.connect(p); p.connect(out); } else e.connect(out);
        s.start(t, Math.random() * 0.5, dur + 0.05);
        try { s.stop(t + dur + 0.06); } catch (err) {}
      }
      timers.push(setInterval(function () {
        if (Math.random() < 0.22) turn();
      }, 2400));
    });
  }

  function buildEnvScene(ctx, kind) {
    if (kind === "fire") return buildFire(ctx);
    if (kind === "white") return buildWhite(ctx);
    if (kind === "pink") return buildPink(ctx);
    if (kind === "brown") return buildBrown(ctx);
    if (kind === "library") return buildLibrary(ctx);
    return buildRain(ctx);
  }

  /* ── 환경음 채널 ─────────────────────────────────────────── */
  function ensureEnvScene(kind, cb) {
    if (engine.scene && engine.scene.kind === kind) { cb(); return; }
    var ctx = ensureCtx();
    if (!ctx) return;

    var old = engine.scene;
    engine.scene = null;
    if (old) {
      rampTo(old.out.gain, 0, 0.3);
      setTimeout(function () { try { old.stop(); } catch (e) {} }, 420);
    }

    var scene = buildEnvScene(ctx, kind);
    scene.out.connect(engine.envGain);
    engine.scene = scene;
    cb();
  }

  function syncEnv() {
    envToken++;
    var my = envToken;
    if (!state.env.on) {
      if (engine.ctx) rampTo(engine.envGain.gain, 0, 0.28);
      setTimeout(function () {
        if (my !== envToken || state.env.on) return;
        if (engine.scene) { try { engine.scene.stop(); } catch (e) {} engine.scene = null; }
      }, 420);
      return;
    }
    if (!ensureCtx()) { state.env.on = false; paint(); return; }
    ensureEnvScene(state.env.kind, function () {
      if (my !== envToken || !state.env.on) return;
      if (engine.scene) rampTo(engine.scene.out.gain, 1, 0.45);
      startBeat();
      rampTo(engine.envGain.gain, gainForVol(state.env.vol), 0.7);
    });
  }

  /* ── 연주 BGM 채널 ───────────────────────────────────────────
     MP3 를 <audio> 로 틀고, 그 소리를 MediaElementSource 로 Web Audio 에
     물려 게인(bgmGain)으로 볼륨을 잡는다. 이렇게 해야 아이폰처럼
     element.volume 이 먹지 않는 브라우저에서도 슬라이더가 동작한다. */
  function ensureEl() {
    /* 호환용 이름 — 지금 소리 나는 덱의 <audio> 를 돌려준다 */
    var d = activeDeck() || ensureDeck(engine.active);
    return d.el;
  }

  /* ── 덱(Deck) ─────────────────────────────────────────────
     덱 하나 = <audio> 하나 + 그 앞의 GainNode 하나. */
  function ensureDeck(i) {
    var d = engine.decks[i];
    if (d) return d;
    var a = document.createElement("audio");
    a.preload = "auto";
    a.loop = false;                       /* 겹쳐 넘기는 일은 우리가 한다 */
    a.setAttribute("playsinline", "");
    a.setAttribute("aria-hidden", "true");
    a.dataset.fxAmbient = "bgm";
    a.style.display = "none";
    document.body.appendChild(a);
    d = { el: a, srcNode: null, gain: null, track: "", volT: null };
    engine.decks[i] = d;
    attachDeck(d);
    a.addEventListener("ended", function () { if (activeDeck() === d && a.ended) autoAdvance(d, true); });
    // On some Android playback paths ended may arrive late or not at all.
    ["timeupdate", "pause", "stalled", "waiting"].forEach(function(eventName) {
      a.addEventListener(eventName, function(){ checkAdvance(d); });
    });
    // A timed-out play request can resolve late after user stop.
    a.addEventListener("playing",function(){if(!state.bgm.on){try{a.pause();}catch(e){}}});
    return d;
  }

  function attachDeck(d) {
    if (NATIVE_BGM || d.srcNode || !engine.ctx) return true;
    try {
      d.srcNode = engine.ctx.createMediaElementSource(d.el);
      d.gain = engine.ctx.createGain();
      d.gain.gain.value = 0;
      d.srcNode.connect(d.gain);
      d.gain.connect(engine.bgmGain);
      return true;
    } catch (e) {
      d.srcNode = null; d.gain = null;
      try { d.el.volume = 0; } catch (e2) {}
      return false;
    }
  }

  /* 덱 게인 0~1 을 sec 초에 걸쳐 옮긴다.
     Web Audio 가 없으면(구형 iOS 등) element.volume 을 20fps 로 부드럽게 흉내 낸다. */
  function deckVol(d, v, sec) {
    v = Math.min(1, Math.max(0, v));
    if (d.gain && engine.ctx) { rampTo(d.gain.gain, v, sec); return; }
    if (NATIVE_BGM) v *= gainForVol(state.bgm.vol);
    if (d.volT) { clearInterval(d.volT); d.volT = null; }
    var from = Number(d.el.volume);
    if (!isFinite(from)) from = 0;
    var ms = Math.max(60, sec * 1000), t0 = Date.now();
    d.volT = setInterval(function () {
      var k = Math.min(1, (Date.now() - t0) / ms);
      try { d.el.volume = Math.min(1, Math.max(0, from + (v - from) * k)); } catch (e) {}
      if (k >= 1) { clearInterval(d.volT); d.volT = null; }
    }, 50);
  }

  function trackPool(id) { return DJ_TRACKS.some(function(t){return t.id===id;}) ? DJ_TRACKS : TRACKS; }
  function stepTrackId(id,dir) {
    var list=trackPool(id),i=list.findIndex(function(t){return t.id===id;});
    return list[(Math.max(0,i)+(dir||1)+list.length)%list.length].id;
  }
  function nextTrackId(id) {
    if (state.bgm.mode === "loop") return id;
    return stepTrackId(id,1);
  }

  /* 다음 곡을 놀고 있는 덱에 미리 받아 둔다 (2026-12-12)
     — 4초 크로스페이드가 '받는 시간'에 먹히지 않게. src 만 걸고 load() 하고 재생은 안 한다. */
  function preloadDeck(i, trackId) {
    var tr = trackMeta(trackId);
    var d = ensureDeck(i);
    var el = d.el;
    if (d.preloaded === tr.id) return;
    if (!el.paused) return;            /* 아직 소리 나는 덱(페이드아웃 중)은 건드리지 않는다 */
    d.preloaded = tr.id;
    d.track = tr.id;
    try { el.preload = "auto"; } catch (e) {}
    try { el.src = tr.file; el.load(); } catch (e) {}
  }

  /* 지금 곡이 끝나면 이어질 곡을 미리 준비해 둔다 */
  function primeNext() {
    if (SINGLE_DECK || !state.bgm.on || state.bgm.mode === "loop") return;
    var cur = activeDeck();
    if (!cur) return;
    var nid = nextTrackId(cur.track || state.bgm.track);
    var otherI = engine.active === 0 ? 1 : 0;
    if (engine.decks[otherI] && engine.decks[otherI].el === cur.el) return;
    preloadDeck(otherI, nid);
  }

  /* 덱에 곡을 올려 재생한다. at: 저장된 자리(초) */
  function deckStart(d, trackId, at) {
    var tr = trackMeta(trackId);
    var el = d.el;
    /* 이미 같은 곡이 이 덱에 올라와 있으면(미리 받아 둔 경우) src 를 다시 걸지 않는다
       — 다시 걸면 처음부터 새로 받느라 크로스페이드에 구멍이 생긴다. */
    var same = d.track === tr.id && d.preloaded === tr.id && el.src;
    d.track = tr.id;
    d.startedAt = Date.now();
    d.autoFallback = false;
    d.preloaded = "";
    el.loop = SINGLE_DECK && state.bgm.mode === "loop";
    if (!same) { try { el.src = tr.file; } catch (e) {} }
    else { try { if (el.currentTime > 0.05) el.currentTime = 0; } catch (e) {} }
    if (at > 0) {
      var put = function () {
        try {
          var dur = Number(el.duration) || 0;
          el.currentTime = dur > 0 ? Math.min(at, Math.max(0, dur - 1.5)) : at;
        } catch (e) {}
      };
      if (el.readyState >= 1) put();
      else el.addEventListener("loadedmetadata", put, { once: true });
    }
    return el.play();
  }

  /* 지금 덱에서 다른 덱으로 넘긴다 — 페이드 길이만큼 겹쳐서 */
  function deckSwitch(trackId, opts) {
    opts = opts || {};
    var fade = opts.fade != null ? opts.fade : 0.8;
    engine.xfading = false;
    state.recovering = false;
    var fromI = engine.active;
    var from = engine.decks[fromI];
    var toI = SINGLE_DECK ? fromI : (fromI === 0 ? 1 : 0);
    var to = ensureDeck(toI);

    if (SINGLE_DECK) {
      engine.el = to.el;
      engine.elTrack = trackId;
      if (from && from.track === trackId && !from.el.paused && !from.el.ended && !opts.force) {
        deckVol(from, 1, fade);
        return null;
      }
      if(NATIVE_BGM) { try { to.el.volume=gainForVol(state.bgm.vol); } catch(e){} }
      deckVol(to, 1, 0.05);
      return deckStart(to, trackId, opts.seek || 0);
    }

    if (from && from.track === trackId && !from.el.paused && !opts.force) {
      deckVol(from, 1, fade);          /* 같은 곡이면 그대로 두고 볼륨만 */
      return null;
    }
    deckVol(to, 0, 0.01);
    var p = deckStart(to, trackId, opts.seek || 0);
    deckVol(to, 1, fade);
    if (from) {
      deckVol(from, 0, fade);
      setTimeout(function () {
        if (engine.decks[fromI] !== from) return;
        if (engine.active === fromI) return;
        try { from.el.pause(); } catch (e) {}
      }, Math.round(fade * 1000) + 150);
    }
    engine.active = toI;
    engine.el = to.el;
    engine.elTrack = trackId;
    /* 방금 넘긴 덱(옛 곡)이 페이드를 마치고 멈춘 뒤에 다음 곡을 미리 받는다 —
       일찍 받으면 페이드아웃 도중에 소스가 바뀌어 4초 겹침이 뚝 끊긴다. */
    setTimeout(primeNext, Math.round(fade * 1000) + 400);
    return p;
  }

  function stopDecks(fade) {
    var f = fade != null ? fade : 0.25;
    for (var i = 0; i < engine.decks.length; i++) {
      var d = engine.decks[i];
      if (!d) continue;
      deckVol(d, 0, f);
      (function (dd) {
        setTimeout(function () {
          if (Number(dd.gain ? dd.gain.gain.value : dd.el.volume) > 0.001) return;
          try { dd.el.pause(); } catch (e) {}
        }, Math.round(f * 1000) + 120);
      })(d);
    }
  }

  /* Bounded continuation: a missing ended event or a hung play() must never
     leave the playlist in a forever-pending state. Native/desktop share token guards. */
  function playDeadline(d,id,at,guard) {
    return new Promise(function(resolve,reject){
      var settled=false, timer=setTimeout(function(){finish(new Error("PlayTimeout"));},8000);
      function finish(error) { if(settled)return; settled=true; clearTimeout(timer); error?reject(error):resolve(); }
      try {
        Promise.resolve(deckStart(d,id,at)).then(function(){
          if(!guard()) { finish(new Error("StalePlayback")); return; }
          if(d.el.paused) { finish(new Error("PlaybackPaused")); return; }
          finish();
        },finish);
      } catch(e) { finish(e); }
    });
  }
  function checkAdvance(d) {
    if(!state.bgm.on || activeDeck()!==d || engine.xfading || state.starting || !d || d.el.seeking)return;
    var el=d.el,dur=Number(el.duration),t=Number(el.currentTime)||0;
    if(el.ended){ autoAdvance(d,true); return; }
    if(!Number.isFinite(dur)||dur<=1||Date.now()-(d.startedAt||0)<600)return;
    var remaining=dur-t;
    if(SINGLE_DECK){
      if(state.bgm.mode==="loop")return; // native loop owns the repeat
      // Start just before the terminal frame, or recover a paused tail.
      if((!el.paused&&remaining<=0.24)||(el.paused&&remaining<=1.0&&t>0))autoAdvance(d,true);
      return;
    }
    if(state.bgm.mode!=="loop"&&!el.paused&&!d.autoFallback&&dur>=XFADE+6&&remaining<=XFADE)autoAdvance(d,false);
    else if(el.paused&&remaining<=1.0&&t>0)autoAdvance(d,true);
  }
  function autoAdvance(from, ended) {
    if(!state.bgm.on||activeDeck()!==from||engine.xfading)return;
    if(SINGLE_DECK && !ended)return;
    var token=bgmToken, id=nextTrackId(from.track||state.bgm.track), to=SINGLE_DECK?from:ensureDeck(engine.active===0?1:0);
    var fade=ended?0.18:XFADE;
    var valid=function(){return token===bgmToken&&state.bgm.on&&activeDeck()===from;};
    function publish(d,trackId){
      engine.el=d.el;engine.elTrack=trackId;state.bgm.track=trackId;state.error="";state.blocked=false;
      state.recovering=false;engine.xfading=false;
      save();sessionBgm();startBeat();paint();
    }
    function stopWaiting(trackId,error){
      if(!valid())return;
      state.bgm.track=trackId;state.bgm.on=false;state.want.bgm=true;
      state.recovering=false;state.blocked=true;state.error=error&&error.name==="NotAllowedError"?"":"bgm";
      bgmToken++;
      try{from.el.pause();}catch(e){}
      engine.xfading=false;watchStop();save();armGesture();paint();
    }
    function attemptSame(trackId,retries,skipped){
      if(!valid())return;
      state.recovering=true;paint();
      if(engine.ctx&&engine.ctx.state==="suspended"&&!NATIVE_BGM){try{engine.ctx.resume().catch(function(){});}catch(e){}}
      deckVol(from,1,0.08);
      playDeadline(from,trackId,0,valid).then(function(){
        if(!valid())return;
        publish(from,trackId);watchStart();primeNext();
      },function(error){
        if(!valid())return;
        if(error&&error.name==="NotAllowedError"){stopWaiting(trackId,error);return;}
        if(retries<1){setTimeout(function(){attemptSame(trackId,retries+1,skipped);},400);return;}
        if(state.bgm.mode!=="loop"&&skipped<2){
          var next=stepTrackId(trackId,1);
          setTimeout(function(){attemptSame(next,0,skipped+1);},350);return;
        }
        stopWaiting(trackId,error);
      });
    }
    engine.xfading=true;
    if(ended&&(SINGLE_DECK||from.autoFallback)){
      from.autoFallback=false;attemptSame(id,0,0);return;
    }
    deckVol(to,0,0.01);
    playDeadline(to,id,0,valid).then(function(){
      if(!valid())return;
      engine.active=engine.active===0?1:0;
      from.autoFallback=false;
      deckVol(to,1,fade);deckVol(from,0,fade);
      setTimeout(function(){
        if(activeDeck()!==from)try{from.el.pause();}catch(e){}
        if(token===bgmToken)primeNext();
      },Math.round(fade*1000)+180);
      publish(to,id);
    },function(){
      if(!valid())return;
      try{to.el.pause();}catch(e){}
      engine.xfading=false;from.autoFallback=true;
      if(from.el.ended||(from.el.paused&&Number(from.el.duration)-Number(from.el.currentTime)<=1))autoAdvance(from,true);
    });
  }
  function watchStart() {
    if(engine.watch)return;
    setTimeout(primeNext,500);
    engine.watch=setInterval(function(){var d=activeDeck();if(d)checkAdvance(d);},200);
  }
  function watchStop() {
    if(engine.watch)clearInterval(engine.watch);
    engine.watch=null;engine.xfading=false;state.recovering=false;
  }

  function bgmPause() {
    bgmToken++;
    state.starting=false;
    pauseSession(); /* position saved before switching state off */
    if (engine.ctx) rampTo(engine.bgmGain.gain, 0, 0.25);
    stopDecks(0.25);
    watchStop();
  }

  function startWithDeadline(p,token) {
    return new Promise(function(resolve,reject){
      var done=false,timer=setTimeout(function(){finish(new Error("PlayTimeout"));},8000);
      function finish(error){if(done)return;done=true;clearTimeout(timer);error?reject(error):resolve();}
      Promise.resolve(p).then(function(){
        if(token!==bgmToken||!state.bgm.on){finish(new Error("StalePlayback"));return;}
        if(!engine.el||engine.el.paused){finish(new Error("PlaybackPaused"));return;}
        finish();
      },finish);
    });
  }
  function startFailure(error,token) {
    if(token!==bgmToken)return;
    state.starting=false;
    state.bgm.on=false;state.want.bgm=true;state.blocked=true;
    state.error=error?.name==="NotAllowedError"?"":"bgm";
    // Stop a load that might complete after the timeout; do not leave a
    // phantom playing deck whose watch was never installed.
    try { if(engine.el)engine.el.pause(); } catch(e){}
    watchStop();save();armGesture();paint();
  }
  function bgmPlay() {
    bgmToken++;
    var my=bgmToken,ctx=ensureCtx();
    if(!ctx&&!NATIVE_BGM){startFailure(new Error("AudioContextUnavailable"),my);return;}
    var tr=trackMeta(state.bgm.track),d=activeDeck();
    var resuming=!!(d&&d.track===tr.id&&!d.el.paused&&!d.el.ended);
    state.starting=true;
    function started(){
      if(my!==bgmToken||!state.bgm.on)return;
      state.starting=false;
      if(engine.bgmGain)rampTo(engine.bgmGain.gain,gainForVol(state.bgm.vol),0.6);
      if(NATIVE_BGM&&activeDeck())deckVol(activeDeck(),1,0.1);
      state.error="";state.blocked=false;startBeat();sessionBgm();watchStart();paint();
    }
    if(!resuming){
      var at=Math.max(0,savedPos(tr.id));seekFor="";
      try{var p=deckSwitch(tr.id,{fade:0.6,seek:at,force:false});startWithDeadline(p,my).then(started,function(e){startFailure(e,my);});}
      catch(e){startFailure(e,my);}
      return;
    }
    deckVol(d,1,0.4);started();
  }

  function syncBgm() {
    if (state.bgm.on) bgmPlay();
    else bgmPause();
  }

  function syncAll() {
    syncBgm();
    syncEnv();
  }

  /* ── 화면(칩 + 패널) ─────────────────────────────────────── */
  var wrap = null, pop = null, mainBtn = null, moreBtn = null, noteEl = null;
  /* 2026-12-14 · 스크롤을 따라내려오는 배경음 미니 바 */
  var dock = null, dockPw = null, dockNext = null, dockVol = null, dockName = null, dockSub = null;
  var dockSeen = false;                 /* 이 화면에서 배경음을 한 번이라도 틀었는가 */
  var bgmSwitch = null, envSwitch = null;
  var bgmVolInput = null, bgmVolOut = null;
  var envVolInput = null, envVolOut = null;
  var bgmBtns = [], envBtns = [];

  var CSS = [
    ".fxAmb{display:inline-flex;align-items:center;flex:0 0 auto;height:34px;border-radius:12px;",
    "background:linear-gradient(180deg,#FFFFFF,#F1F5FD);border:1.5px solid #DCE4F2;",
    "box-shadow:0 2px 0 #DCE4F2;overflow:hidden;transition:border-color .15s,background .15s,box-shadow .15s;vertical-align:middle}",
    ".fxAmb-main{appearance:none;-webkit-appearance:none;border:0;background:transparent;cursor:pointer;",
    "display:inline-flex;align-items:center;gap:4px;height:100%;padding:0 6px 0 8px;font:inherit;font-size:12px;line-height:1;color:#334155}",
    ".fxAmb-ico{font-size:14px;line-height:1;display:inline-block}",
    ".fxAmb-st{font-size:8.5px;line-height:1;color:#64748B;font-weight:700;letter-spacing:0}",
    ".fxAmb-cnt{font-size:9px;line-height:1;font-weight:800;color:#1D4ED8;background:#DBEAFE;border-radius:999px;padding:1.5px 4px;display:none}",
    ".fxAmb.on .fxAmb-cnt{display:inline-block}",
    ".fxAmb-more{appearance:none;-webkit-appearance:none;border:0;border-left:1px solid #E4EAF5;background:transparent;",
    "cursor:pointer;height:100%;padding:0 6px;font:inherit;font-size:10px;line-height:1;color:#64748B}",
    ".fxAmb-main:hover,.fxAmb-more:hover{background:rgba(37,99,235,.07)}",
    ".fxAmb-main:focus-visible,.fxAmb-more:focus-visible{outline:2px solid #2563EB;outline-offset:-2px}",
    ".fxAmb.on{background:linear-gradient(180deg,#EAF2FF,#DCE8FF);border-color:#93C5FD;box-shadow:0 2px 0 #BFD6FF}",
    ".fxAmb.on .fxAmb-st{color:#1D4ED8}",
    ".fxAmb.on .fxAmb-ico{animation:fxAmbBob 2.8s ease-in-out infinite}",
    "@keyframes fxAmbBob{0%,100%{transform:translateY(0)}50%{transform:translateY(-1.5px)}}",

    ".fxAmb-pop{position:fixed;z-index:120;box-sizing:border-box;padding:12px 13px 11px;border-radius:16px;",
    "background:#FFFFFF;border:1px solid #E4E9F2;color:#16181D;font-family:inherit;",
    "box-shadow:0 18px 42px -18px rgba(16,24,40,.45),0 2px 6px rgba(16,24,40,.08)}",
    ".fxAmb-pop[hidden]{display:none}",
    ".fxAmb-hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 8px}",
    ".fxAmb-hd b{font-size:12.5px;font-weight:800;letter-spacing:-.2px}",
    ".fxAmb-x{appearance:none;border:0;background:transparent;cursor:pointer;color:#94A3B8;font-size:12px;",
    "line-height:1;padding:2px 3px;border-radius:6px}",
    ".fxAmb-x:hover{background:#F1F5F9;color:#475569}",

    ".fxAmb-sec{padding:9px 0 2px;border-top:1px solid #EEF2F8}",
    ".fxAmb-sec:first-of-type{border-top:0;padding-top:0}",
    ".fxAmb-row{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 7px}",
    ".fxAmb-row b{font-size:11.5px;font-weight:800;color:#334155;letter-spacing:-.1px}",
    ".fxAmb-row b i{font-style:normal;font-weight:700;font-size:9.5px;color:#94A3B8;margin-left:4px}",
    ".fxAmb-sw{appearance:none;border:0;background:#E2E8F0;border-radius:999px;width:38px;height:22px;",
    "position:relative;cursor:pointer;flex:0 0 auto;transition:background .15s}",
    ".fxAmb-sw::after{content:\"\";position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;",
    "background:#fff;box-shadow:0 1px 2px rgba(16,24,40,.35);transition:transform .15s}",
    ".fxAmb-sw[aria-checked=true]{background:#2563EB}",
    ".fxAmb-sw[aria-checked=true]::after{transform:translateX(16px)}",
    ".fxAmb-sw:focus-visible{outline:2px solid #2563EB;outline-offset:2px}",

    ".fxAmb-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:6px}",
    ".fxAmb-grid.three{grid-template-columns:repeat(3,1fr)}",
    ".fxAmb-item{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;",
    "min-height:44px;padding:6px 3px;border:1.5px solid #E4E9F2;border-radius:11px;background:#FFFFFF;",
    "font:inherit;font-size:10.5px;font-weight:800;color:#475569;cursor:pointer;line-height:1.15;",
    "transition:border-color .12s,background .12s}",
    ".fxAmb-item em{font-style:normal;font-size:15px;line-height:1}",
    ".fxAmb-item svg{width:16px;height:16px}",
    ".fxAmb-item:hover{border-color:#BFDBFE}",
    ".fxAmb-grp{display:flex;align-items:center;gap:4px;margin:9px 0 5px;font-size:10px;font-weight:800;",
    "color:#64748B;letter-spacing:-.2px}",
    ".fxAmb-grp:first-of-type{margin-top:2px}",
    ".fxAmb-grp em{font-style:normal;font-size:11px;line-height:1}",
    ".fxAmb-mode{display:flex;gap:4px;margin-top:9px;padding:3px;background:#F1F5F9;border-radius:10px}",
    ".fxAmb-mode-btn{flex:1 1 0;min-width:0;appearance:none;border:0;background:transparent;cursor:pointer;",
    "font:inherit;font-size:10.5px;font-weight:800;color:#64748B;padding:6px 4px;border-radius:8px;line-height:1.1}",
    ".fxAmb-mode-btn[aria-pressed=true]{background:#FFFFFF;color:#1D4ED8;box-shadow:0 1px 3px rgba(16,24,40,.16)}",
    ".fxAmb-mode-btn:focus-visible{outline:2px solid #2563EB;outline-offset:1px}",
    ".fxAmb-item.on{border-color:#93C5FD;background:#EFF6FF;color:#1D4ED8;box-shadow:0 0 0 2px rgba(37,99,235,.08)}",
    ".fxAmb-item.on em{animation:fxAmbPulse 2.4s ease-in-out infinite}",
    "@keyframes fxAmbPulse{0%,100%{opacity:1}50%{opacity:.55}}",

    ".fxAmb-vol{display:flex;align-items:center;gap:8px;margin-top:8px}",
    ".fxAmb-vol i{font-style:normal;font-size:11px;line-height:1;color:#94A3B8}",
    ".fxAmb-vol input{flex:1;min-width:0;height:26px;accent-color:#2563EB;cursor:pointer}",
    ".fxAmb-vol output{font-size:10.5px;font-weight:800;color:#64748B;min-width:32px;text-align:right;font-variant-numeric:tabular-nums}",
    ".fxAmb-note{margin:9px 0 0;font-size:10px;line-height:1.55;color:#94A3B8}",
    ".fxAmb-note.err{color:#B45309}",
    ".fxAmb-cr{margin:5px 0 0;font-size:9px;line-height:1.5;color:#B6C0CF}",

    "html[data-theme=dark] .fxAmb{background:linear-gradient(180deg,#2A3B56,#1E293B);border-color:#3B4E6B;box-shadow:0 2px 0 #16233A}",
    "html[data-theme=dark] .fxAmb-main{color:#E2E8F0}",
    "html[data-theme=dark] .fxAmb-st{color:#94A3B8}",
    "html[data-theme=dark] .fxAmb-cnt{background:#1E3A8A;color:#DBEAFE}",
    "html[data-theme=dark] .fxAmb-more{border-left-color:#3B4E6B;color:#94A3B8}",
    "html[data-theme=dark] .fxAmb-main:hover,html[data-theme=dark] .fxAmb-more:hover{background:rgba(96,165,250,.16)}",
    "html[data-theme=dark] .fxAmb.on{background:linear-gradient(180deg,#1E3A8A,#1B326F);border-color:#3B82F6;box-shadow:0 2px 0 #12275C}",
    "html[data-theme=dark] .fxAmb.on .fxAmb-st{color:#BFDBFE}",
    "html[data-theme=dark] .fxAmb-pop{background:#111C2E;border-color:#26354B;color:#E2E8F0}",
    "html[data-theme=dark] .fxAmb-sec{border-top-color:#243247}",
    "html[data-theme=dark] .fxAmb-row b{color:#C9D6E8}",
    "html[data-theme=dark] .fxAmb-sw{background:#334155}",
    "html[data-theme=dark] .fxAmb-sw[aria-checked=true]{background:#3B82F6}",
    "html[data-theme=dark] .fxAmb-item{background:#16233A;border-color:#2C3E58;color:#B6C4D8}",
    "html[data-theme=dark] .fxAmb-item.on{background:#1E3A8A;border-color:#3B82F6;color:#DBEAFE}",
    "html[data-theme=dark] .fxAmb-grp{color:#8FA2BC}",
    "html[data-theme=dark] .fxAmb-mode{background:#0E1A2B}",
    "html[data-theme=dark] .fxAmb-mode-btn{color:#94A3B8}",
    "html[data-theme=dark] .fxAmb-mode-btn[aria-pressed=true]{background:#1E3A8A;color:#DBEAFE;box-shadow:none}",
    "html[data-theme=dark] .fxAmb-vol output,html[data-theme=dark] .fxAmb-note{color:#94A3B8}",
    "html[data-theme=dark] .fxAmb-note.err{color:#FBBF24}",
    "html[data-theme=dark] .fxAmb-cr{color:#64748B}",

    /* 스크롤로 머리말이 화면 밖으로 나가면 왼쪽 아래에 **배경음 미니 바**(fx-audio-dock) —
       2026-12-14 · 윤인수 님 "스크롤 할때 배경음도 같이 따라내려오면 좋을텐데"
       교안을 읽는 중에 위로 올라가지 않고도 재생/일시정지 · 다음 곡 · 볼륨을 만진다. */
    ".fx-audio-dock{position:fixed;left:12px;bottom:calc(14px + env(safe-area-inset-bottom,0px) + var(--fx-upd-h,0px));z-index:60;",
    "display:none;align-items:center;gap:6px;box-sizing:border-box;max-width:calc(100vw - 24px);",
    "padding:6px 8px;border-radius:14px;border:1.5px solid #93C5FD;background:#FFFFFF;color:#1D4ED8;",
    "font-family:inherit;box-shadow:0 8px 20px -10px rgba(37,99,235,.55),0 1px 3px rgba(16,24,40,.18)}",
    ".fx-audio-dock.on{display:flex}",
    ".fx-ad-btn{appearance:none;-webkit-appearance:none;border:0;background:transparent;cursor:pointer;",
    "width:34px;height:34px;border-radius:10px;display:inline-flex;align-items:center;justify-content:center;",
    "font:inherit;font-size:15px;line-height:1;color:#1D4ED8;flex:0 0 auto;-webkit-tap-highlight-color:transparent}",
    ".fx-ad-btn:hover,.fx-ad-btn:active{background:#EFF6FF}",
    ".fx-ad-btn:focus-visible{outline:2px solid #2563EB;outline-offset:1px}",
    ".fx-ad-info{display:flex;flex-direction:column;min-width:0;flex:0 1 auto;line-height:1.15;padding:0 1px}",
    ".fx-ad-info b{font-size:11.5px;font-weight:900;letter-spacing:-.3px;color:#1E3A8A;white-space:nowrap;",
    "overflow:hidden;text-overflow:ellipsis;max-width:104px}",
    ".fx-ad-info i{font-style:normal;font-size:9.5px;font-weight:700;color:#64748B;white-space:nowrap;",
    "overflow:hidden;text-overflow:ellipsis;max-width:104px}",
    ".fx-ad-vol{flex:1 1 54px;min-width:44px;max-width:96px;height:26px;accent-color:#2563EB;cursor:pointer;margin:0}",
    "html[data-theme=dark] .fx-audio-dock{background:#16233A;border-color:#3B82F6;color:#DBEAFE;",
    "box-shadow:0 8px 22px -12px rgba(0,0,0,.9),0 1px 3px rgba(0,0,0,.5)}",
    "html[data-theme=dark] .fx-ad-btn{color:#DBEAFE}",
    "html[data-theme=dark] .fx-ad-btn:hover,html[data-theme=dark] .fx-ad-btn:active{background:#1E3A8A}",
    "html[data-theme=dark] .fx-ad-info b{color:#DBEAFE}",
    "html[data-theme=dark] .fx-ad-info i{color:#94A3B8}",
    /* 2026-12-14 — 필기 모드가 켜지면 도구 바가 화면 아래 가운데에 선다.
       미니 바를 숨기는 대신 **도구 바 위로 올려** 계속 따라다니게 한다
       (숨기면 스크롤한 교안에서 배경음을 만질 길이 없어진다). */
    "html.fx-pen-on .fx-audio-dock{bottom:calc(var(--fx-pen-bar-h, 110px) + 26px + env(safe-area-inset-bottom,0px) + var(--fx-upd-h,0px))!important}",
    "@media (max-width:600px), (max-width:950px) and (max-height:510px) and (pointer:coarse){#fxAudioDock{display:none!important}}",
    "@media print{.fx-audio-dock{display:none!important}}",
    "@media (max-width:380px){.fxAmb-main{gap:2px;padding:0 5px 0 6px}.fxAmb-st{display:none}}",
    "@media (prefers-reduced-motion:reduce){.fxAmb.on .fxAmb-ico{animation:none}.fxAmb-item.on em{animation:none}}",
    "@media print{.fxAmb,.fxAmb-pop{display:none!important}}"
  ].join("");

  function injectCss() {
    if (document.getElementById("fxAmbientCss")) return;
    var st = document.createElement("style");
    st.id = "fxAmbientCss";
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function volRow(ico, label, onInput) {
    var row = el("div", "fxAmb-vol");
    var i = el("i", null, ico);
    i.setAttribute("aria-hidden", "true");
    var input = document.createElement("input");
    input.type = "range";
    input.min = "0"; input.max = "100"; input.step = "1";
    input.setAttribute("aria-label", label);
    var out = el("output");
    input.addEventListener("input", function () { onInput(Number(input.value) / 100, false); });
    input.addEventListener("change", function () { save(); });
    row.appendChild(i); row.appendChild(input); row.appendChild(out);
    return { row: row, input: input, out: out };
  }

  function buildPanel() {
    pop = el("div", "fxAmb-pop");
    pop.id = "fxAmbPop";
    pop.setAttribute("role", "dialog");
    pop.setAttribute("aria-label", "집중 배경음 설정");
    pop.hidden = true;

    var hd = el("div", "fxAmb-hd");
    hd.appendChild(el("b", null, "집중 배경음"));
    var x = el("button", "fxAmb-x", "✕");
    x.type = "button";
    x.setAttribute("aria-label", "설정 닫기");
    x.addEventListener("click", function () { closePanel(true); });
    hd.appendChild(x);

    /* ── 채널 1 ── */
    var s1 = el("div", "fxAmb-sec");
    var r1 = el("div", "fxAmb-row");
    var t1 = el("b", null, "연주 BGM · 60곡");
    t1.appendChild(el("i", null, "MP3"));
    bgmSwitch = el("button", "fxAmb-sw");
    bgmSwitch.type = "button";
    bgmSwitch.setAttribute("role", "switch");
    bgmSwitch.setAttribute("aria-checked", "false");
    bgmSwitch.setAttribute("aria-label", "연주 BGM 켜기/끄기");
    bgmSwitch.addEventListener("click", function () { setBgm(!state.bgm.on); });
    r1.appendChild(t1); r1.appendChild(bgmSwitch);

    bgmBtns = [];
    s1.appendChild(r1);
    /* 2026-12-11 — 8곡을 분위기별로 묶어 보여 준다(☕ 로파이·카페 / 🎹 클래식 / 🌙 딥 포커스) */
    GROUPS.concat([DJ_GROUP]).forEach(function (gr) {
      var gl = el("div", "fxAmb-grp");
      gl.setAttribute("role", "presentation");
      gl.appendChild(el("em", null, gr.emoji));
      gl.appendChild(document.createTextNode(gr.label + (gr.id === "dj" ? "" : " · 20곡")));
      s1.appendChild(gl);

      var g = el("div", "fxAmb-grid three");
      g.setAttribute("role", "group");
      g.setAttribute("aria-label", gr.label);
      ALL_TRACKS.forEach(function (k) {
        if (k.group !== gr.id) return;
        var b = el("button", "fxAmb-item");
        b.type = "button";
        b.setAttribute("data-track", k.id);
        b.setAttribute("aria-pressed", "false");
        b.title = k.note;
        if (k.fresh) b.classList.add("fxAmb-new");
        b.appendChild(el("em", null, k.emoji));
        b.appendChild(document.createTextNode(k.label));
        b.addEventListener("click", function () { setTrack(k.id); });
        g.appendChild(b);
        bgmBtns.push(b);
      });
      s1.appendChild(g);
    });

    /* 곡 넘김 방식 — 이어듣기(DJ 크로스페이드) / 한 곡 반복 */
    var mrow = el("div", "fxAmb-mode");
    mrow.setAttribute("role", "group");
    mrow.setAttribute("aria-label", "곡 넘김 방식");
    [["mix", "🎚 이어듣기"], ["loop", "🔂 한 곡 반복"]].forEach(function (m) {
      var b = el("button", "fxAmb-mode-btn", m[1]);
      b.type = "button";
      b.setAttribute("data-mode", m[0]);
      b.setAttribute("aria-pressed", "false");
      b.title = m[0] === "mix"
        ? (SINGLE_DECK ? "같은 재생기로 다음 곡을 자동 재생합니다. DJ 믹스는 파일 안에서 자연스럽게 이어집니다." : "곡이 끝나기 4초 전에 다음 곡을 겹쳐 넘깁니다. DJ 믹스는 별도 순환합니다.")
        : "고른 곡 하나를 처음부터 다시 이어 줍니다";
      b.addEventListener("click", function () { setBgmMode(m[0]); });
      mrow.appendChild(b);
    });
    s1.appendChild(mrow);

    var v1 = volRow("🔈", "연주 BGM 볼륨", function (v, persist) { setBgmVol(v, persist); });
    bgmVolInput = v1.input; bgmVolOut = v1.out;
    s1.appendChild(v1.row);

    /* ── 채널 2 ── */
    var s2 = el("div", "fxAmb-sec");
    var r2 = el("div", "fxAmb-row");
    var t2 = el("b", null, "환경음 · 백색소음");
    envSwitch = el("button", "fxAmb-sw");
    envSwitch.type = "button";
    envSwitch.setAttribute("role", "switch");
    envSwitch.setAttribute("aria-checked", "false");
    envSwitch.setAttribute("aria-label", "환경음 켜기/끄기");
    envSwitch.addEventListener("click", function () { setEnv(!state.env.on); });
    r2.appendChild(t2); r2.appendChild(envSwitch);

    var g2 = el("div", "fxAmb-grid three");
    envBtns = ENVS.map(function (k) {
      var b = el("button", "fxAmb-item");
      b.type = "button";
      b.setAttribute("data-env", k.id);
      b.setAttribute("aria-pressed", "false");
      b.appendChild(el("em", null, k.emoji));
      b.appendChild(document.createTextNode(k.label));
      b.addEventListener("click", function () { setEnvKind(k.id); });
      g2.appendChild(b);
      return b;
    });
    var v2 = volRow("🔈", "환경음 볼륨", function (v, persist) { setEnvVol(v, persist); });
    envVolInput = v2.input; envVolOut = v2.out;

    s2.appendChild(r2); s2.appendChild(g2); s2.appendChild(v2.row);

    noteEl = el("p", "fxAmb-note", NOTE_IDLE);

    var cr = el("p", "fxAmb-cr", "음원 1~4: Pixabay Content License (FASSounds · Twisterium · Denis-Pavlov-Music · fugu_vibes) / 5~24: AI 생성 오리지널 · 환경음 6종은 기기에서 합성");

    pop.appendChild(hd);
    pop.appendChild(s1);
    pop.appendChild(s2);
    pop.appendChild(noteEl);
    pop.appendChild(cr);
    document.body.appendChild(pop);
  }

  function placePanel() {
    if (!pop || !wrap) return;
    var r = wrap.getBoundingClientRect();
    var vw = window.innerWidth || document.documentElement.clientWidth;
    var vh = window.innerHeight || 640;
    var w = Math.min(322, Math.max(252, vw - 16));
    pop.style.width = w + "px";
    /* 2026-12-14 — 머리말 칩이 화면 밖으로 스크롤됐으면 미니 바 옅에 붙인다
       (예전에는 화면 밖 좌표에 패널이 떠 보이지 않았다) */
    var onDock = dock && dock.classList.contains("on");
    if (onDock) {
      var d = dock.getBoundingClientRect();
      var left = Math.min(Math.max(8, d.left), vw - w - 8);
      var bottom = vh - d.top + 8;
      pop.style.left = Math.round(left) + "px";
      pop.style.top = "auto";
      pop.style.bottom = Math.round(Math.max(8, bottom)) + "px";
      pop.style.maxHeight = Math.round(Math.max(220, vh - bottom - 12)) + "px";
      pop.style.overflowY = "auto";
      pop.style.overscrollBehavior = "contain";
      return;
    }
    var left = Math.min(Math.max(8, r.right - w), vw - w - 8);
    var top = r.bottom + 8;
    /* 2026-12-16 — 칩은 머리말 윗줄에 있는데 탭 줄(7탭)이 그 아래에 있어, 칩 바로 아래에서
       펼치면 탭을 덮었다(갤탭·폰 모두). 칩이 머리말 안에 있으면 머리말 아래에서 펼친다. */
    var bar = wrap && wrap.closest ? wrap.closest(".topbar") : null;
    if (bar) {
      var br = bar.getBoundingClientRect();
      if (br.bottom > top && br.bottom < vh * 0.62) top = br.bottom + 8;
    }
    pop.style.left = Math.round(left) + "px";
    pop.style.top = Math.round(top) + "px";
    pop.style.bottom = "auto";
    /* 2026-12-16 — 새 버전 안내 배너(#fxUpdBanner)가 화면 아래에 떠 있으면 그만큼 비켜
       패널 맨 아래(안내·출처)가 배너에 가리지 않게 한다. */
    var upd = document.getElementById("fxUpdBanner");
    var reserve = 0;
    if (upd) {
      var ur = upd.getBoundingClientRect();
      if (ur.top < vh) reserve = Math.round(vh - ur.top) + 8;
    }
    var maxH = Math.max(220, vh - top - 12 - reserve);
    pop.style.maxHeight = Math.round(maxH) + "px";
    pop.style.overflowY = "auto";
    pop.style.overscrollBehavior = "contain";
  }

  function openPanel() {
    if (!pop) return;
    pop.hidden = false;
    moreBtn.setAttribute("aria-expanded", "true");
    placePanel();
    if (bgmSwitch) { try { bgmSwitch.focus({ preventScroll: true }); } catch (e) {} }
  }
  function closePanel(refocus) {
    if (!pop || pop.hidden) return;
    pop.hidden = true;
    if (moreBtn) moreBtn.setAttribute("aria-expanded", "false");
    if (refocus && moreBtn) { try { moreBtn.focus({ preventScroll: true }); } catch (e) {} }
  }
  function togglePanel() { if (pop && !pop.hidden) closePanel(true); else openPanel(); }

  /* ── 그리기 ─────────────────────────────────────────────── */
  function paint() {
    if (!wrap) return;
    var any = state.bgm.on || state.env.on;
    var names = [];
    if (state.bgm.on) names.push(trackMeta(state.bgm.track).label);
    if (state.env.on) names.push(envMeta(state.env.kind).label);
    var cnt = (state.bgm.on ? 1 : 0) + (state.env.on ? 1 : 0);

    wrap.classList.toggle("on", any);
    mainBtn.setAttribute("aria-pressed", any ? "true" : "false");
    mainBtn.setAttribute("aria-label", any ? "집중 배경음 끄기 (" + names.join(" + ") + (state.starting||state.recovering?" 연결 중)":" 재생 중)") : (state.blocked?"집중 배경음 재생 대기 · 다시 켜기":"집중 배경음 켜기"));
    mainBtn.setAttribute("title", state.autoPaused && !any
      ? "라디오 재생으로 배경음을 멈췄어요"
      : (any ? "집중 배경음 끄기 — " + names.join(" + ")
        : (state.blocked ? "듣던 소리가 대기 중 — 화면을 한 번 누르면 이어집니다" : "집중 배경음 켜기")));
    var st = mainBtn.querySelector(".fxAmb-st");
    if (st) st.textContent = any ? "⏸" : "▶";
    var cEl = mainBtn.querySelector(".fxAmb-cnt");
    if (cEl) cEl.textContent = cnt > 1 ? "2" : (cnt ? "1" : "");

    for (var i = 0; i < bgmBtns.length; i++) {
      var on = bgmBtns[i].getAttribute("data-track") === state.bgm.track;
      bgmBtns[i].classList.toggle("on", on && state.bgm.on);
      bgmBtns[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
    for (var j = 0; j < envBtns.length; j++) {
      var on2 = envBtns[j].getAttribute("data-env") === state.env.kind;
      envBtns[j].classList.toggle("on", on2 && state.env.on);
      envBtns[j].setAttribute("aria-pressed", on2 ? "true" : "false");
    }
    if (bgmSwitch) bgmSwitch.setAttribute("aria-checked", state.bgm.on ? "true" : "false");
    if (envSwitch) envSwitch.setAttribute("aria-checked", state.env.on ? "true" : "false");
    if (pop) {
      var mbs = pop.querySelectorAll(".fxAmb-mode-btn");
      for (var m = 0; m < mbs.length; m++) {
        mbs[m].setAttribute("aria-pressed", mbs[m].getAttribute("data-mode") === state.bgm.mode ? "true" : "false");
      }
    }

    var p1 = Math.round(state.bgm.vol * 100);
    if (bgmVolInput && Number(bgmVolInput.value) !== p1) bgmVolInput.value = String(p1);
    if (bgmVolOut) bgmVolOut.textContent = p1 + "%";
    var p2 = Math.round(state.env.vol * 100);
    if (envVolInput && Number(envVolInput.value) !== p2) envVolInput.value = String(p2);
    if (envVolOut) envVolOut.textContent = p2 + "%";

    if (noteEl) {
      if (state.starting || state.recovering) { noteEl.textContent = state.recovering ? "다음 곡을 연결하고 있어요…" : "음원을 준비 중이에요…"; noteEl.classList.remove("err"); }
      else if (state.error) { noteEl.textContent = NOTE_ERROR; noteEl.classList.add("err"); }
      else if (state.blocked && !any && (state.want.bgm || state.want.env)) {
        noteEl.textContent = NOTE_BLOCK; noteEl.classList.remove("err");
      } else {
        noteEl.textContent = (state.autoPaused && !any) ? NOTE_AUTO : NOTE_IDLE;
        noteEl.classList.remove("err");
      }
    }
    if (any) dockSeen = true;
    paintDock();
    updateMini();
  }

  /* ── 미니 바를 화면 아래에 '정말로' 붙여 둔다 (2026-12-14) ─────────────
     윤인수 님: "스크롤 할 때 공부 BGM 이 안 따라 내려온다"(갤탭 삼성 인터넷).
     position:fixed 가 어떤 조상(transform·filter·backdrop-filter·contain)이나
     브라우저 구현 때문에 '페이지와 함께 스크롤되는 absolute' 처럼 동작하면,
     여기서 매 스크롤마다 실제 위치를 재서 어긋난 만큼만 translateY 로 되돌린다.
     정상 동작(=fixed 가 제대로 먹는 경우)이면 보정값이 늘 0 이라 아무 일도 없다. */
  var stickY = 0;
  function stickDock() {
    if (!dock || !dock.classList.contains("on")) {
      if (stickY) { dock.style.transform = ""; stickY = 0; }
      return;
    }
    var cs = window.getComputedStyle(dock);
    if (cs.display === "none") return;
    var gap = parseFloat(cs.bottom);
    if (!isFinite(gap)) gap = 14;
    var r = dock.getBoundingClientRect();
    if (!r.height) return;
    var base = r.top - stickY;
    var want = window.innerHeight - gap - r.height;
    var d = Math.round((want - base) * 10) / 10;
    if (Math.abs(d - stickY) > 0.6) {
      stickY = d;
      dock.style.transform = d ? "translateY(" + d + "px)" : "";
    }
  }

  /* 머리말 칩이 화면에서 사라졌으면 왼쪽 아래에 미니 바를 띄운다.
     (한 번이라도 틀었거나 지금 나오는 소리가 있으면 — 일시정지해도 다시 켜러 갈 수 있게) */
  var phoneNoDock = window.matchMedia("(max-width:600px), (max-width:950px) and (max-height:510px) and (pointer:coarse)");
  if(phoneNoDock.addEventListener) phoneNoDock.addEventListener("change",updateMini);
  function updateMini() {
    if (!dock) return;
    var show = false;
    if ((state.bgm.on || state.env.on || dockSeen) && wrap && wrap.getBoundingClientRect) {
      show = wrap.getBoundingClientRect().bottom <= 2;
    }
    if (phoneNoDock.matches || (pop && !pop.hidden)) show = false;          /* 설정 패널을 열었을 땐 겹치지 않게 */
    dock.classList.toggle("on", show);    dock.setAttribute("aria-hidden", show ? "false" : "true");
    stickDock();
    var btns = dock.querySelectorAll("button");
    for (var i = 0; i < btns.length; i++) btns[i].tabIndex = show ? 0 : -1;
    if (dockVol) dockVol.tabIndex = show ? 0 : -1;
  }

  /* 미니 바의 내용 — 지금 소리·곡·볼륨을 그대로 그린다 */
  function paintDock() {
    if (!dock) return;
    var any = state.bgm.on || state.env.on;
    var b = trackMeta(state.bgm.track).label;
    var sub = state.bgm.on ? (state.env.on ? "＋" + envMeta(state.env.kind).label : "연주 BGM")
                           : (state.env.on ? envMeta(state.env.kind).label + "만" : "멈춤");
    if (dockName) dockName.textContent = b;
    if (dockSub) dockSub.textContent = sub;
    if (dockPw) {
      dockPw.textContent = any ? "⏸" : "▶";
      dockPw.setAttribute("aria-label", any ? "배경음 일시정지" : "배경음 다시 재생");
      dockPw.title = any ? "배경음 일시정지" : "배경음 다시 재생";
    }
    if (dockVol) {
      var v = Math.round((state.bgm.on ? state.bgm.vol : (state.env.on ? state.env.vol : state.bgm.vol)) * 100);
      if (Number(dockVol.value) !== v) dockVol.value = String(v);
      dockVol.setAttribute("aria-label", state.bgm.on ? "연주 BGM 볼륨" : "배경음 볼륨");
    }
  }

  /* 다음 곡 — 일시정지 상태에서 누르면 그 곡부터 바로 나온다 */
  function skipTrack(dir) {
    var n = stepTrackId(state.bgm.track,dir||1);
    if (!state.bgm.on) { state.bgm.track = n; setBgm(true); }
    else setTrack(n);
  }

  /* ── 조작 ───────────────────────────────────────────────── */
  function remember() {
    state.last.bgm = !!state.bgm.on;
    state.last.env = !!state.env.on;
    save();
  }

  function setBgm(on) {
    on = !!on;
    if (state.bgm.on === on) { state.want.bgm = on; save(); paint(); return; }
    if(!on)savePos(true,true);else pauseOtherMedia();
    state.bgm.on = on;
    state.want.bgm = on;
    if (on) { state.autoPaused = false; state.error = ""; state.blocked = false; startBeat(); }
    remember();
    paint();
    syncBgm();
  }

  function setEnv(on) {
    on = !!on;
    if (state.env.on === on) { state.want.env = on; save(); paint(); return; }
    state.env.on = on;
    state.want.env = on;
    if (on) { state.autoPaused = false; state.blocked = false; startBeat(); }
    remember();
    paint();
    syncEnv();
  }

  function setTrack(id) {
    if (oneOf(ALL_TRACKS, id).id !== id) return;
    var changed = state.bgm.track !== id;
    state.bgm.track = id;
    state.error = "";
    seekFor = id;
    var d = activeDeck();
    if (d) delete d.el.dataset.fxSeeked;
    save();
    if (!state.bgm.on) {          /* 곡만 고르고 스위치는 그대로 — 고르면 바로 듣게 */
      setBgm(true);
      return;
    }
    /* 듣는 중에 곡을 고르면 짧게 겹쳐 갈아탄다(1.2초) — 뚝 끊기지 않게 */
    if (changed) {
      bgmToken++;
      var my = bgmToken;
      state.starting=true;
      try {
        var p = deckSwitch(id, { fade: 1.2, seek: 0, force: true });
        startWithDeadline(p,my).then(function () {
          if(my!==bgmToken||!state.bgm.on)return;
          state.starting=false;state.error="";state.blocked=false;startBeat();sessionBgm();
          if(engine.bgmGain)rampTo(engine.bgmGain.gain,gainForVol(state.bgm.vol),0.3);
          watchStart();paint();
        },function(error){startFailure(error,my);});
      }catch(e){startFailure(e,my);}
      paint();
    } else paint();
  }

  /* 이어듣기(DJ 믹스) ↔ 한 곡 반복 */
  function setBgmMode(mode) {
    if (mode !== "mix" && mode !== "loop") return;
    state.bgm.mode = mode;
    var d = activeDeck();
    if (SINGLE_DECK && d) d.el.loop = mode === "loop";
    save();
    paint();
  }

  function setEnvKind(id) {
    if (oneOf(ENVS, id).id !== id) return;
    var changed = state.env.kind !== id;
    state.env.kind = id;
    save();
    if (!state.env.on) { setEnv(true); return; }
    if (changed) { paint(); syncEnv(); }
    else paint();
  }

  function setBgmVol(v, persist) {
    state.bgm.vol = clamp01(v);
    if (state.bgm.on && NATIVE_BGM && activeDeck()) deckVol(activeDeck(),1,0.1);
    else if (state.bgm.on && engine.ctx) rampTo(engine.bgmGain.gain, gainForVol(state.bgm.vol), 0.1);
    paint();
    if (persist !== false) save();
  }

  function setEnvVol(v, persist) {
    state.env.vol = clamp01(v);
    if (state.env.on && engine.ctx) rampTo(engine.envGain.gain, gainForVol(state.env.vol), 0.1);
    paint();
    if (persist !== false) save();
  }

  /* 칩 본체 — 켜져 있으면 모두 끄고, 다 꺼져 있으면 마지막 조합을 다시 켠다 */
  function togglePower() {
    if (state.bgm.on || state.env.on) {
      if(state.bgm.on)savePos(true,true);
      remember();                 /* 끄기 직전 조합을 기억 */
      state.bgm.on = false;
      state.env.on = false;
      state.want.bgm = false;
      state.want.env = false;
      save();
      paint();
      syncAll();
      return;
    }
    var b = state.last.bgm, e = state.last.env;
    if (!b && !e) { b = true; e = false; }     /* 한 번도 켠 적 없으면 로파이부터 */
    if(b||e)pauseOtherMedia();
    state.bgm.on = b;
    state.env.on = e;
    state.want.bgm = b;
    state.want.env = e;
    state.autoPaused = false;
    state.blocked = false;
    startBeat();
    save();
    paint();
    syncAll();
  }

  function stopAll() {
    if (!state.bgm.on && !state.env.on) {
      state.want.bgm = false;
      state.want.env = false;
      save();
      return;
    }
    if(state.bgm.on)savePos(true,true);
    remember();
    state.bgm.on = false;
    state.env.on = false;
    state.want.bgm = false;
    state.want.env = false;
    save();
    paint();
    syncAll();
  }

  /* ── 다른 소리(라디오·영상)가 나오면 잠시 멈춤 ───────────────
     우리가 트는 BGM <audio>(data-fx-ambient="bgm")는 빼야 한다. */
  function isMediaEl(t) {
    if (!t) return false;
    if (t.tagName !== "AUDIO" && t.tagName !== "VIDEO") return false;
    if (t.dataset && t.dataset.fxAmbient === "bgm") return false;
    return true;
  }
  document.addEventListener("play", function (ev) {
    if (!isMediaEl(ev.target)) return;
    bgmSession=false;
    if(state.bgm.on)savePos(true,true);
    if (state.bgm.on || state.env.on) {
      /* 라디오·영상에 자리를 내준다 — want 는 그대로 두어 다음 페이지에서 이어진다 */
      state.autoPaused = true;
      state.bgm.on = false;
      state.env.on = false;
      paint();
      syncAll();
    }
  }, true);

  /* 다른 소리를 듣다 돌아왔을 때의 자동 재개는 두지 않는다 —
     라디오를 잠깐 멈출 때마다 배경음이 끼어들면 오히려 놀란다. */

  /* ── 설치 ───────────────────────────────────────────────── */
  function mount() {
    /* 2026-12-11: 머리말 오른쪽 도구 상자(.hub-tools)가 있으면 그 안에 넣는다
       (글자 크기 손잡이와 같은 묶음 — 폰에서는 둘이 함께 둘째 줄로 내려간다). */
    var tools = document.querySelector(".topbar .hub-tools") || document.querySelector(".hub-tools");
    var host = tools || document.querySelector(".topbar .hub-top") || document.querySelector(".hub-top") || document.querySelector(".topbar-inner");
    if (!host) return false;

    wrap = el("span", "fxAmb");
    wrap.setAttribute("data-fx-ambient", "");

    mainBtn = el("button", "fxAmb-main");
    mainBtn.type = "button";
    mainBtn.setAttribute("aria-pressed", "false");
    mainBtn.setAttribute("aria-label", "집중 배경음 켜기");
    mainBtn.innerHTML = '<span class="fxAmb-ico" aria-hidden="true">🎧</span><span class="fxAmb-st" aria-hidden="true">▶</span><span class="fxAmb-cnt" aria-hidden="true"></span>';
    mainBtn.addEventListener("click", function (ev) { ev.preventDefault(); togglePower(); });

    moreBtn = el("button", "fxAmb-more", "▾");
    moreBtn.type = "button";
    moreBtn.setAttribute("aria-label", "배경음 곡·환경음·볼륨 설정");
    moreBtn.setAttribute("aria-haspopup", "dialog");
    moreBtn.setAttribute("aria-expanded", "false");
    moreBtn.setAttribute("title", "곡·환경음·볼륨");
    moreBtn.addEventListener("click", function (ev) { ev.preventDefault(); togglePanel(); });

    wrap.appendChild(mainBtn);
    wrap.appendChild(moreBtn);

    var theme = host.querySelector("[data-theme-toggle]");
    if (theme && theme.parentNode && theme.parentNode === host) theme.parentNode.insertBefore(wrap, theme);
    else host.appendChild(wrap);

    /* ── 스크롤을 따라내려오는 배경음 미니 바 (fx-audio-dock) ─────────────── */
    dock = el("div", "fx-audio-dock");
    dock.id = "fxAudioDock";
    dock.setAttribute("role", "group");
    dock.setAttribute("aria-label", "배경음 미니 바");
    dock.setAttribute("aria-hidden", "true");

    dockPw = el("button", "fx-ad-btn", "⏸");
    dockPw.type = "button";
    dockPw.setAttribute("aria-label", "배경음 일시정지");
    dockPw.addEventListener("click", function (ev) { ev.preventDefault(); togglePower(); });

    var info = el("div", "fx-ad-info");
    dockName = el("b", null, "로파이");
    dockSub = el("i", null, "연주 BGM");
    info.appendChild(dockName); info.appendChild(dockSub);
    info.setAttribute("data-fx-ad-info", "");
    info.addEventListener("click", function (ev) { ev.preventDefault(); togglePanel(); });
    info.style.cursor = "pointer";
    info.title = "곡·환경음·볼륨 바꾸기";

    dockNext = el("button", "fx-ad-btn", "⏭");
    dockNext.type = "button";
    dockNext.setAttribute("aria-label", "다음 곡");
    dockNext.title = "다음 곡";
    dockNext.addEventListener("click", function (ev) { ev.preventDefault(); skipTrack(1); });

    dockVol = document.createElement("input");
    dockVol.type = "range";
    dockVol.className = "fx-ad-vol";
    dockVol.min = "0"; dockVol.max = "100"; dockVol.step = "1";
    dockVol.setAttribute("aria-label", "배경음 볼륨");
    dockVol.addEventListener("input", function () {
      var v = Number(dockVol.value) / 100;
      if (state.bgm.on || !state.env.on) setBgmVol(v, false);
      else setEnvVol(v, false);
    });
    dockVol.addEventListener("change", function () { save(); });

    var dockMore = el("button", "fx-ad-btn", "▾");
    dockMore.type = "button";
    dockMore.setAttribute("aria-label", "곡·환경음·볼륨 설정");
    dockMore.setAttribute("aria-haspopup", "dialog");
    dockMore.title = "곡·환경음·볼륨";
    dockMore.addEventListener("click", function (ev) { ev.preventDefault(); togglePanel(); });

    dock.appendChild(dockPw);
    dock.appendChild(info);
    dock.appendChild(dockNext);
    dock.appendChild(dockVol);
    dock.appendChild(dockMore);
    document.body.appendChild(dock);

    buildPanel();
    paint();
    return true;
  }

  document.addEventListener("pointerdown", function (ev) {
    if (!pop || pop.hidden) return;
    if (pop.contains(ev.target)) return;
    if (wrap && wrap.contains(ev.target)) return;
    closePanel(false);
  }, true);

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" || ev.key === "Esc") closePanel(true);
  });

  window.addEventListener("resize", function () {
    if (pop && !pop.hidden) placePanel();
    updateMini();
  });
  var stickTick = 0;
  window.addEventListener("scroll", function () {
    if (pop && !pop.hidden) closePanel(false);
    updateMini();
    if (stickTick) return;
    stickTick = (window.requestAnimationFrame || function (f) { return setTimeout(f, 40); })(function () {
      stickTick = 0;
      stickDock();
    });
  }, { passive: true });

  document.addEventListener("visibilitychange", function () {
    if (!engine.ctx) return;
    if (engine.ctx.state === "suspended") { try { engine.ctx.resume(); } catch (e) {} }
  });

  /* ── 바깥에서도 쓸 수 있는 손잡이 ───────────────────────── */
  window.FXAmbient = {
    /* 옛 이름 — 다른 화면이 부르던 것을 그대로 둔다 */
    play: function () { togglePower(); },
    pause: stopAll,
    toggle: togglePower,
    isPlaying: function () { return state.bgm.on || state.env.on; },
    /* 2채널 손잡이 */
    bgm: function (on) { setBgm(on); },
    env: function (on) { setEnv(on); },
    track: function (id) { setTrack(id); },
    envKind: function (id) { setEnvKind(id); },
    bgmVolume: function (v) { setBgmVol(v, true); },
    bgmMode: function (m) { setBgmMode(m); },
    envVolume: function (v) { setEnvVol(v, true); },
    state: function () {
      return {
        playing: state.bgm.on || state.env.on,
        bgm: { on: state.bgm.on, track: state.bgm.track, vol: state.bgm.vol },
        env: { on: state.env.on, kind: state.env.kind, vol: state.env.vol },
        last: { bgm: state.last.bgm, env: state.last.env },
        want: { bgm: state.want.bgm, env: state.want.env },
        blocked: state.blocked,
        owner: TAB_ID,
        autoPaused: state.autoPaused,
        error: state.error,
        ctx: engine.ctx ? engine.ctx.state : "none",
        mode: state.bgm.mode,
        engineRevision: ADVANCE_REV, nativeBgm: NATIVE_BGM, recovering: !!state.recovering, starting: !!state.starting,
        el: engine.el ? {
          src: engine.el.currentSrc || engine.el.src || "",
          paused: !!engine.el.paused,
          t: Number(engine.el.currentTime || 0),
          dur: Number(engine.el.duration || 0),
          loop: !!engine.el.loop,
          ready: Number(engine.el.readyState || 0)
        } : null,
        decks: engine.decks.map(function (d, i) {
          if (!d) return null;
          return {
            i: i, active: i === engine.active, track: d.track,
            paused: !!d.el.paused,
            t: Number(d.el.currentTime || 0),
            dur: Number(d.el.duration || 0),
            gain: d.gain ? Number(d.gain.gain.value.toFixed(3)) : Number(d.el.volume.toFixed(3))
          };
        }),
        scene: engine.scene ? engine.scene.kind : null,
        gains: engine.ctx ? {
          bgm: Number(engine.bgmGain.gain.value.toFixed(3)),
          env: Number(engine.envGain.gain.value.toFixed(3))
        } : null
      };
    },
    /* 지금 나오는 소리의 크기(RMS) — 검증·진단용 */
    level: function () {
      if (!engine.analyser) return 0;
      var a = new Float32Array(engine.analyser.fftSize);
      engine.analyser.getFloatTimeDomainData(a);
      var s = 0;
      for (var i = 0; i < a.length; i++) s += a[i] * a[i];
      return Math.sqrt(s / a.length);
    },
    /* 지금 나오는 소리의 순간 최고치 — 검증·진단용 */
    peak: function () {
      if (!engine.analyser) return 0;
      var a = new Float32Array(engine.analyser.fftSize);
      engine.analyser.getFloatTimeDomainData(a);
      var p = 0;
      for (var i = 0; i < a.length; i++) p = Math.max(p, Math.abs(a[i]));
      return p;
    },
    mounted: function () { return !!wrap; }
  };

  function boot() {
    injectCss();
    if (!mount()) document.addEventListener("DOMContentLoaded", mount, { once: true });

    /* 듣던 중에 넘어온 페이지면, 저장된 재생 상태를 그대로 이어서 켠다 */
    if (state.want.bgm || state.want.env) {
      state.bgm.on = !!state.want.bgm;
      state.env.on = !!state.want.env;
      startBeat();
      paint();
      syncAll();
      if (!hasActivation()) armGesture();
      /* 정말 소리가 나고 있는지 확인 — 막혔으면 첫 터치를 기다린다 */
      setTimeout(function () {
        var live = (state.bgm.on && engine.el && !engine.el.paused) ||
                   (state.env.on && engine.ctx && engine.ctx.state === "running");
        if (!live && !state.starting && !state.recovering && (state.want.bgm || state.want.env)) {
          state.blocked = true;
          state.bgm.on = false;
          state.env.on = false;
          paint();
          armGesture();
        }
      }, 700);
    }
  }

  /* 페이지를 떠나기 전에 곡 자리를 적어 둔다 — 다음 페이지가 그 자리에서 시작한다 */
  window.addEventListener("pagehide", function () { if(state.bgm.on)savePos(true); });
  /* 뒤로 가기로 돌아온 페이지(bfcache)는 소리가 끊겨 있으니 다시 이어 준다 */
  window.addEventListener("pageshow", function (ev) {
    if (!ev.persisted) return;
    if (!(state.want.bgm || state.want.env)) return;
    if (state.bgm.on || state.env.on) return;
    state.bgm.on = !!state.want.bgm;
    state.env.on = !!state.want.env;
    paint();
    syncAll();
  });
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden") savePos();
    else if (engine.ctx && engine.ctx.state === "suspended" && (state.bgm.on || state.env.on)) {
      try { engine.ctx.resume(); } catch (e) {}
    }
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
})();

