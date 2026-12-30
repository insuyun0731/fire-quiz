/* =====================================================   fire-quiz 서비스 워커 — 홈 화면 앱 설치 + 오프라인 열람
   ------------------------------------------------------------
   · HTML · JS · CSS · JSON : Network-First
       온라인일 때는 항상 서버의 최신본을 받아 화면에 쓰고(HTTP 캐시도
       우회: cache:'no-store') 받은 사본으로 캐시를 갱신한다.
       네트워크가 없거나 5초 안에 응답이 없을 때만 캐시를 쓴다.
       → 교안·문제·라디오·웹툰이 하루에도 여러 번 바뀌어도
         열면 항상 최신 내용이 뜬다.
   · MP3 : 최근 2회차는 Network-First (그날 고쳐 올린 음원이 바로 들리게),
       그 이전 회차는 Cache-First (한 번 들은 회차는 오프라인에서도 재생)
       Range 요청은 캐시된 본문을 잘라 206으로 응답 → 탐색(seek) 가능.
   · 이미지 · 아이콘 : Stale-While-Revalidate
   · Supabase 등 외부 API : 가로채지 않고 그대로 네트워크로 통과.
   · 캐시 용량 관리 : 오디오는 최근 3회차, 웹툰 컷은 최근 3일치만 남긴다.
   ============================================================ */
"use strict";

const VERSION = "2026-12-21-lesson-touch-55";   // 12-20-quiz — 🔥 화안기 30문제(12-20 오후·V5-L001 연소의 성질 + 특별편 SP-01 화재성장) 게시 · 이전: 2026-12-20-study-record-32
                                  //         · 이전: 12-18b 🎧 라디오 20편(제1장 연소의 성질) 게시 · 24분 22초 + 암기송 「다섯과 열다섯」(윤슬)
                                  //         · 이전: 12-18a 📚 아침 교안 제1장 「연소의 성질」(삽화 6컷) + 단독 시뮬레이터 『보이지 않는 증거』
                                  //         · 이전: 12-17j ✏️ 필기탭(접어도 필기 유지)·필기 패널 메뉴(계산기·수치 가리기)·꾹 눌러 탭/메뉴 자리 이동
                                  //         · 이전: 12-17i 🔥 화안기 30문제(12-17 오후·간이·ESFR 스프링클러설비) 게시
                                  //         · 이전: 12-17f 라디오 19편 본편 재합성(호목 번호 정리·구간 음량 통일), 마당 점프 시각 갱신
                                  //         · 이전: 12-17d 라디오 19편 암기송 커버·가수 온새미 아바타 연동 + 회차 게스트 배지, MC 성별에 맞춰 사진·이름 정정(임지현·서지연·차수현), 편성 시각 06:00
                                  //         · 이전: 12-17c 아침 교안 제21장 간이·ESFR(NFTC 103A·103B) + 단독 시뮬레이터 『천장이 기울어진 밤』
                                  //         · 이전: 12-17b 라디오 19편(간이·ESFR) 음원·회차 카드·수치 암기송 「두 개와 열둘」
                                  //         · 이전: 12-16x 웹툰 대표 그림 라이트박스
                                  //         · 이전: 12-16w 요일 A·B 카드 잠금 해제
const CORE = "fq-core-" + VERSION;   // 앱 껍데기(오프라인 첫 화면)
const PAGE = "fq-page-" + VERSION;   // HTML 문서
const ASSET = "fq-asset-" + VERSION; // CSS · JS · JSON
const MEDIA = "fq-media-" + VERSION; // MP3
const IMG = "fq-img-" + VERSION;     // 이미지 · 아이콘
/* 사용자가 '오프라인 다운로드'로 직접 고른 항목 — 버전이 바뀌어도 지우지 않는다 */
const DL = "fq-dl";
/* 집중 배경음(연주 BGM) — 라디오 회차처럼 날짜가 바뀌어도 지우지 않도록 따로 둔다.
   한 번 들은 곡은 오프라인에서도 바로 나오게 Cache-First. (2026-12-10) */
const BGM = "fq-bgm";
// Only the reusable UI assets use a warm fast path. Content keeps network-first.
const SHELL_REV = "2026-12-30-objective-scratch-01";
const SHELL = "fq-shell-" + SHELL_REV;
const KEEP = [CORE, PAGE, ASSET, MEDIA, IMG, DL, BGM, SHELL];

const SCOPE = self.registration.scope; // https://insuyun0731.github.io/fire-quiz/
const abs = (p) => new URL(p, SCOPE).href;

const CORE_URLS = [
  "./",
  "./home.html",
  "./records.html",
  "./assets/records/styles.css",
  "./assets/records/dark.css",
  "./assets/records/unify.css",
  "./assets/records/native.css",
  "./assets/records/study-core.js",
  "./assets/records/study-charts.js",
  "./assets/records/study-app.js",
  "./assets/records/study-sync.js",
  "./assets/records/study-log.json",
  "./assets/records/study-log.embed.js",

  "./index.html",
  "./objective.html",
  "./assets/study/12w-d01/lesson-check-v1.js",
  "./assets/objective-v1.css",
  "./assets/objective-v1.js",
  "./assets/objective-v1.js?v=5",
  "./assets/objective-v1.js?v=6",
  "./assets/objective-v1.js?v=10",
  "./assets/objective-notation-v1.js",
  "./assets/date-navigation.css?v=1",
  "./assets/date-navigation.css?v=2",
  "./assets/date-navigation.css?v=3",
  "./assets/date-navigation.css?v=4",
  "./assets/fx-media-router.js?v=1",
  "./fx5-radio.js?v=6",
  "./fx5-radio.js?v=7",
  "./fx.js?v=89",
  "./fx.js?v=77",
  "./fx.js?v=76",
  "./assets/route-nav-compact-v1.css?v=8",
  "./fx.js?v=75",
  "./fx.js?v=74",
  "./fx.js?v=73",
  "./assets/objective-route-v1.js",
  "./data/objective-2026-12-20-v1.json",
  "./pe.html",
  "./essay.html",
  "./study.html",
  "./sim.html",                 // 🎮 시뮬레이터 허브 — 교안 속·단독 시뮬레이터 모아보기 (2026-12-15)
  "./sims/index.json",          // 허브가 읽는 시뮬레이터 목록 (오프라인에서도 카드가 뜨게)
  "./radio.html",
  "./preview.html",
  "./preview-private.html",   // 🎨 예습 웹툰(비공개 미리보기) — 2026-12-12 오프라인 목록에 추가
  "./preview-1205.html",
  "./review.html",
  "./offline.html",
  "./ai-hub.html",
  "./team-guide.html",
  "./manifest.json",
  "./media-manifest.json",
  "./archives/manifest.json",
  "./data/study-sections.json",   // 📚 문제 해설 → 교안 절 모달 (2차 패치)
  "./data/nftc-clauses.json",     // § 조문 뱃지 → NFTC 원문 팝업 (3차 패치 · 오프라인에서도 열린다)
  "./data/study-units.json",      // 단원 메타 — 3줄 골격·숫자 짝·계산·개정 뱃지 (5차)
  "./assets/study/12w-d01/methane-tetra-v7.svg",
  "./assets/study/12w-d01/hrr-compare-v7.svg",
  "./data/home-lesson.json",      // Verified published lesson card only
  "./data/study-days.json",       // 홈 3·7일 복습·오답 노트 단원 이름 — 가벼운 회차 목록 (2026-12-16)
  "./data/study-rounds/2026-12-08.html",   // 지난 회차 교안 조각 — 교안이 그 회차를 열 때 fetch 로 채운다(2026-12-10 경량화)
  "./data/study-rounds/2026-12-07.html",
  "./data/study-rounds/2026-12-06.html",
  "./data/study-rounds/2026-12-05.html",
  "./data/study-rounds/2026-12-04.html",
  "./data/study-rounds/2026-12-03.html",
  "./data/study-rounds/2026-12-02.html",
  "./data/study-rounds/2026-12-01.html",
  "./data/study-rounds/2026-11-30.html",
  "./data/study-rounds/2026-11-29.html",
  "./data/sim-presets.json",      // 시뮬레이터 단골 오답·합격 기준 프리셋 (2026-12-10 분리)
  "./data/radio/index.json",      // 라디오 회차 목록 — 이 목록에 날짜가 있어야 회차 메타를 읽는다
  "./data/radio/programs.json",   // 🎙 요일별 편성표 정본 (radio.html 요일 탭) — 2026-12-16
  "./data/radio/radio-2026-12-21.meta.json",
  "./data/radio/radio-2026-12-22.meta.json",
  "./data/radio/radio-2026-12-23.meta.json",
  "./data/radio/radio-2026-12-24.meta.json",
  "./fx5-radio.js",               // 라디오 플레이어 부품 (5차)
  "./assets/fx-icons.js",          // 공통 SVG 아이콘 스프라이트 · 이모지 치환 (2026-12-17)
  "./assets/fx-ambient.js",        // 집중 배경음 위젯 (2026-12-10)
  "./assets/fx-readability.js",     // 글자 크기 3단계 손잡이 (2026-12-11)
  "./assets/fx-readability.css",    // 읽기 편한 글자 크기 규칙 (2026-12-11)
  "./assets/fx-flashcard.js",       // ⚡ 3분 컷 핵심 수치 플래시카드 (2026-12-16)
  "./fx5-study.js",               // 교안 부품 (5차)
  "./fx5-quiz-search.js",         // 60문제 검색 (5차)
  "./fx.css",
  "./assets/editorial-ui.css",
  "./assets/editorial-ui.css?v=18",
  "./assets/sobang-field.svg",
  "./fx.js",
  "./icons/sobang-v8-192.png",
  "./icons/sobang-v8-512.png",
  "./icons/sobang-v8-512-mask.png",
  "./icons/sobang-v8-touch.png",
  "./auth-gate.js",
  "./fx-offline.js",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/apple-touch-icon.png",
  "./icons/study-pass-v5-192.png",
  "./icons/study-pass-v5-512.png",
  "./icons/study-pass-v5-touch.png",
];

const NET_TIMEOUT = 5000;    // 이 시간 안에 응답이 없으면 캐시로 넘어간다
const LIMITS = { asset: 120, img: 400, media: 3, webtoonDays: 3 };

/* ── 캐시 키 정규화 ──────────────────────────────────────────────
   ?v=27 같은 버전 쿼리·해시를 떼고, /fire-quiz/ 는 index.html로 통일한다.
   같은 파일이 버전만 달라 여러 벌 쌓이는 것을 막는다. */
function norm(href) {
  const u = new URL(href);
  u.hash = "";
  u.search = "";
  if (u.pathname.endsWith("/")) u.pathname += "index.html";
  return u.href;
}

const SHELL_FILES = new Set(["fx.css", "fx.js","assets/fx-media-router.js","fx5-radio.js", "assets/editorial-ui.css", "assets/route-nav-compact-v1.css", "assets/fx-readability.css", "assets/fx-readability.js", "assets/fx-ambient.js", "assets/fx-flashcard.js", "assets/objective-v1.js", "assets/objective-v1.css", "assets/essay-writing-v1.js", "assets/records/native.css", "fx-offline.js"]);
const LEGACY_ICONS = Object.freeze(Object.assign(Object.create(null), {
  "icons/icon-192.png":"sobang-v8-192.png", "icons/icon-512.png":"sobang-v8-512.png",
  "icons/icon-maskable-512.png":"sobang-v8-512-mask.png", "icons/apple-touch-icon.png":"sobang-v8-touch.png",
  "icons/study-pass-v5-192.png":"sobang-v8-192.png", "icons/study-pass-v5-512.png":"sobang-v8-512.png",
  "icons/study-pass-v5-touch.png":"sobang-v8-touch.png", "icons/sobang-v6-192.png":"sobang-v8-192.png",
  "icons/sobang-v6-512.png":"sobang-v8-512.png", "icons/sobang-v6-512-mask.png":"sobang-v8-512-mask.png",
  "icons/sobang-v6-touch.png":"sobang-v8-touch.png"
}));
const BACK_PATHS = new Set(["home.html","records.html","study.html","radio.html","objective.html","index.html","pe.html","essay.html"]);
const BACK_GRACE_MS = 275;
const ENTRY_REV = "11";
const ENTRY_PATHS = new Set(["home.html", "study.html", "records.html"]);
function entryRequestUrl(url) {
  const updated = new URL(url);
  const relative = updated.pathname.slice(new URL(SCOPE).pathname.length);
  if (updated.href.startsWith(SCOPE) && ENTRY_PATHS.has(relative)) {
    updated.searchParams.set("__fq_entry", ENTRY_REV);
  }
  return updated.href;
}
async function warmEntryDocuments(core) {
  const pages = await caches.open(PAGE);
  await Promise.all([...ENTRY_PATHS].map(async path => {
    const key = abs(path);
    try {
      const res = await fetchWithTimeout(new Request(entryRequestUrl(key), {cache:"no-store"}), 4500);
      if (!res || !res.ok) return;
      const reader = res.clone().body.getReader();
      const first = await reader.read();
      reader.cancel().catch(() => {});
      const prefix = first.value ? new TextDecoder().decode(first.value) : "";
      if (!prefix.includes('name="fq-entry-revision" content="' + ENTRY_REV + '"')) return;
      await Promise.all([core.put(key,res.clone()),pages.put(key,res)]);
    } catch (_) {}
  }));
}
const shellChecked = new Map();
const shellPending = new Map();
function fillShell(cache, key) {
  if (shellPending.has(key)) return shellPending.get(key);
  shellChecked.set(key, Date.now());
  const url = new URL(key);
  url.searchParams.set("shell", SHELL_REV);
  const pending = fetchWithTimeout(new Request(url, { cache: "no-cache" }), 4500)
    .then(async (res) => {
      if (!res || !res.ok) return null;
      try { await cache.put(key, res.clone()); } catch (_) {}
      return res;
    }).catch(() => null).finally(() => shellPending.delete(key));
  shellPending.set(key, pending);
  return pending;
}
async function shellResponse(event, url) {
  const cache = await caches.open(SHELL);
  const key = norm(url);
  const hit = await cache.match(key);
  if (hit) {
    if (Date.now() - (shellChecked.get(key) || 0) > 60000) event.waitUntil(fillShell(cache, key));
    return hit;
  }
  const result = await fillShell(cache, key);
  return result ? result.clone() : networkFirstResponse(event.request, url);
}

/* On an update, keep the already downloaded lessons and media. On a fresh
   install retain the previous offline coverage, but warm it in small batches. */
self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const shell = await caches.open(SHELL);
    const core = await caches.open(CORE);
    await Promise.all([
      ...[...SHELL_FILES].map(p => fillShell(shell, abs(p))),
      warmEntryDocuments(core)
    ]);
    if (!(await core.match(abs("offline.html"))) || !(await core.match(abs("home.html")))) {
      const paths = CORE_URLS.filter(p => !SHELL_FILES.has(p.slice(2)));
      for (let i=0;i<paths.length;i+=8) {
        await Promise.all(paths.slice(i,i+8).map(async p => {
          const key = norm(abs(p));
          try {
            if (await core.match(key)) return;
            const res = await fetchWithTimeout(new Request(abs(p), {cache:"default"}), NET_TIMEOUT);
            if (res && res.ok) await core.put(key,res);
          } catch (_) {}
        }));
      }
    }
    await self.skipWaiting();
  })());
});

/* ── 활성화: 옛 버전 캐시 정리 + 용량 관리 ────────────────────── */
self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const names = await caches.keys();
      await Promise.all(
        names
          .filter((n) => n.startsWith("fq-") && !KEEP.includes(n))
          .map((n) => caches.delete(n))
      );
      await trimByCount(ASSET, LIMITS.asset);
      await trimWebtoon(IMG);
      await trimMedia();
      await self.clients.claim();
    })()
  );
});

self.addEventListener("message", (event) => {
  if (event.data === "SKIP_WAITING") self.skipWaiting();
});

/* ── 사용자가 고른 다운로드(fq-dl) 먼저 확인 ─────────────────── */
async function fromDownloads(url, range) {
  try {
    const cache = await caches.open(DL);
    const hit = await cache.match(norm(url));
    if (!hit) return null;
    return range ? rangeResponse(hit, range) : hit;
  } catch (_) {
    return null;
  }
}

/* ── 요청 가로채기 ───────────────────────────────────────────── */
self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;                       // POST·PUT 등은 그대로

  let url;
  try { url = new URL(req.url); } catch (_) { return; }
  if (url.protocol !== "http:" && url.protocol !== "https:") return;
  if (url.origin !== self.location.origin) return;        // Supabase·외부 CDN 통과

  const path = url.pathname.toLowerCase();
  // Flashcards verify the live source and must not fall back to a withdrawn
  // or mismatched edition, even if the other study pages work offline.
  if (url.href.startsWith(SCOPE) && req.headers.get("X-FQ-Flash-Live") === "1" &&
      /^(?:data\/home-lesson\.json|data\/flashcards\/[a-z0-9-]+\.json|(?:regular|special)\/[a-z0-9-]+\.html)$/
        .test(url.pathname.slice(new URL(SCOPE).pathname.length))) return;

  if (url.href.startsWith(SCOPE)) {
    const iconPath = url.pathname.slice(new URL(SCOPE).pathname.length);
    const icon = LEGACY_ICONS[iconPath];
    if (icon && req.destination === "image") {
      const modern = new URL(abs("icons/" + icon));
      event.respondWith(staleWhileRevalidate(new Request(modern), modern));
      return;
    }
  }
  const scoped = url.href.startsWith(SCOPE) &&
    SHELL_FILES.has(url.pathname.slice(new URL(SCOPE).pathname.length));
  if (scoped && (req.destination === "script" || req.destination === "style")) {
    event.respondWith(shellResponse(event, url));
    return;
  }


  // 집중 배경음(audio/bgm/*.mp3) — 회차 MP3 와 달리 날짜가 없고 잘 바뀌지 않는다.
  //   회차용 mediaResponse 로 보내면 trimMedia 가 '날짜 없는 파일'로 보고 지워 버리므로
  //   전용 캐시(fq-bgm)에서 Cache-First 로 처리한다.
  if (/\/audio\/bgm\/[^/]+\.(mp3|m4a|aac|ogg|wav)$/.test(path)) {
    event.respondWith(bgmResponse(req, url, event));
    return;
  }

  // 오디오 — 오프라인 재생·탐색 지원
  if (/\.(mp3|m4a|aac|ogg|wav)$/.test(path)) {
    event.respondWith(mediaResponse(req, url));
    return;
  }

  // 이미지·아이콘
  if (/\.(png|jpe?g|gif|webp|avif|ico|svg)$/.test(path)) {
    event.respondWith(staleWhileRevalidate(req, url));
    return;
  }

  // Review is no longer a user-facing route; discard query-only and old offline snapshots.
  if (req.mode === "navigate" && path === new URL("./review.html", SCOPE).pathname) {
    event.respondWith(Promise.resolve(Response.redirect(abs("./objective.html"), 302)));
    return;
  }

  // Only ordinary main-page history traversals may reuse the previously visited document.
  // Reloads, first opens, private viewers and query-based routes keep the normal strategy.
  if (req.mode === "navigate" && req.isHistoryNavigation === true && !url.search &&
      url.href.startsWith(SCOPE) && BACK_PATHS.has(url.pathname.slice(new URL(SCOPE).pathname.length))) {
    const fast = historyDocument(req, url);
    event.respondWith(fast.then(x => x.response));
    event.waitUntil(fast.then(x => x.refresh).catch(() => {}));
    return;
  }

  // HTML·JS·CSS·JSON — 온라인이면 항상 최신
  const networkFirst =
    req.mode === "navigate" ||
    req.destination === "document" ||
    req.destination === "script" ||
    req.destination === "style" ||
    /\.(html?|js|css|json|webmanifest|txt|md|xml)$/.test(path);
  if (networkFirst) {
    event.respondWith(networkFirstResponse(req, url));
    return;
  }

  // 그 밖의 같은 사이트 요청도 최신 우선으로
  event.respondWith(networkFirstResponse(req, url));
});

async function historyDocument(req, url) {
  const cache = await caches.open(PAGE);
  const key = norm(url);
  const hit = await cache.match(key);
  const work = fetchWithTimeout(new Request(entryRequestUrl(url), {
    method:"GET", headers:req.headers, credentials:"same-origin", cache:"no-store", mode:"cors"
  }), NET_TIMEOUT);
  const refresh = work.then(async res => {
    if (res && res.ok && !res.redirected) {
      try { await cache.put(key, res.clone()); } catch (_) {}
    }
  });
  let timer;
  const res = hit ? await Promise.race([work,new Promise(resolve => {
    timer = setTimeout(() => resolve(null), BACK_GRACE_MS);
  })]) : await work;
  clearTimeout(timer);
  if (res && res.status !== 0) return {response:res, refresh};
  if (hit) return {response:hit, refresh};
  return {response:(await fromCore(key)) || (await fromDownloads(url)) || (await caches.match(abs("./offline.html"))) ||
    new Response("오프라인입니다. 연결 후 다시 시도해 주세요.", {status:503,headers:{"Content-Type":"text/plain; charset=utf-8"}}), refresh};
}

/* ── Network-First (HTML·JS·CSS·JSON) ─────────────────────────── */
async function networkFirstResponse(req, url) {
  const key = norm(url);
  const isDoc = req.mode === "navigate" || req.destination === "document";
  const dl = await fromDownloads(url);
  const cache = await caches.open(isDoc ? PAGE : ASSET);

  let res = null;
  try {
    const fresh = new Request(isDoc ? entryRequestUrl(url) : req.url, {
      method: "GET",
      headers: req.headers,
      credentials: "same-origin",
      cache: "no-store",        // 브라우저 HTTP 캐시(10분)도 건너뛰고 서버 최신본
      mode: "cors",
      redirect: "follow",
    });
    res = await fetchWithTimeout(fresh, NET_TIMEOUT);
    if (res && res.ok) {
      cache.put(key, res.clone()).then(() => trimByCount(ASSET, LIMITS.asset)).catch(() => {});
    }
  } catch (_) { res = null; }

  // 네트워크가 응답했으면 그대로 쓴다(404·500 포함 — 서버의 현재 상태가 맞다)
  if (res && res.status !== 0) return res;

  const hit = (await cache.match(key)) || (await fromCore(key));
  if (hit) return hit;

  // 사용자가 직접 내려받은 사본 → 네트워크가 없을 때 바로 쓴다
  if (dl) return dl;

  // 캐시에도 없고 네트워크도 실패한 문서 → 오프라인 안내 화면
  if (isDoc) {
    const off = await caches.match(abs("./offline.html"));
    if (off) return off;
    return new Response(
      "<!doctype html><meta charset=utf-8><title>오프라인</title>" +
      "<p style='font-family:sans-serif;padding:24px;line-height:1.6'>" +
      "지금은 오프라인이고 이 화면은 아직 저장되지 않았습니다.<br>" +
      "인터넷에 연결한 뒤 한 번 열어 두면 다음부터는 오프라인에서도 볼 수 있습니다.</p>",
      { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }
    );
  }
  return new Response("", { status: 504, statusText: "offline" });
}

/* 앱 껍데기(CORE)에 미리 받아 둔 사본 — 설치 직후 오프라인 첫 화면이
   PAGE 캐시 공백 때문에 offline.html 로 떨어지지 않게 한다(2026-12-10). */
async function fromCore(key) {
  try {
    const c = await caches.open(CORE);
    return (await c.match(key)) || null;
  } catch (_) {
    return null;
  }
}

async function fetchWithTimeout(request, ms) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ms);
  try {
    return await fetch(request, { signal: ctrl.signal });
  } catch (_) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/* ── 이미지: Stale-While-Revalidate ──────────────────────────── */
async function staleWhileRevalidate(req, url) {
  const key = norm(url);
  const dl = await fromDownloads(url);
  if (dl) return dl;                 /* 직접 받아 둔 웹툰 컷은 그대로 */
  const cache = await caches.open(IMG);
  const hit = await cache.match(key);

  const network = fetch(req)
    .then((res) => {
      if (res && res.ok) {
        cache.put(key, res.clone()).then(() => trimWebtoon(IMG)).catch(() => {});
      }
      return res;
    })
    .catch(() => null);

  if (hit) return hit;
  const fresh = await network;
  if (fresh) return fresh;
  return new Response("", { status: 504, statusText: "offline image" });
}

/* ── MP3: Cache-First + Range 응답 ─────────────────────────────
   <audio> 는 재생을 시작할 때 Range(부분) 요청을 보내고, 그 응답(206)은
   파일 전체가 아니다. 그래서 부분 응답을 받은 경우에는 본문 전체를
   따로 한 번 받아 캐시에 채워 둔다(그래야 오프라인에서도 재생된다). */
const fetchingMedia = new Set();
const mediaHits = new Map();   // 파일별 부분 요청 횟수(재생 중인지 판단하는 힌트)
/* 2026-12-09 5차 (14번) — 재생 초반 2초 멈춤의 원인은 재생 스트리밍과
   통째 백그라운드 다운로드가 같은 대역폭을 나눠 쓰는 것이었다.
   이제 재생 중에는 통째로 받지 않고, 마지막 요청 뒤 15초가 조용하면
   requestIdleCallback 으로 한 번만 받아 둔다. */
const mediaActive = new Map();   // key → 마지막 미디어 요청 시각
const idleQueue = new Set();
let idleTimer = null;
/* 최근 2회차 MP3 는 Network-First — 파일 이름 날짜로 가린다 */
const RECENT_MEDIA_DAYS = 2;

/* 파일 이름의 날짜(audio/2026-12-10.mp3)로 최근 회차인지 본다 */
function mediaDate(url) {
  const m = /\/(\d{4})-(\d{2})-(\d{2})\.(?:mp3|m4a|aac|ogg|wav)$/i.exec(url.pathname);
  if (!m) return null;
  return Date.parse(`${m[1]}-${m[2]}-${m[3]}T00:00:00+09:00`);
}
function isRecentMedia(url) {
  const t = mediaDate(url);
  if (!t || Number.isNaN(t)) return false;
  return Date.now() - t <= RECENT_MEDIA_DAYS * 24 * 60 * 60 * 1000;
}

/* ── 집중 배경음(audio/bgm): Cache-First ─────────────────────────
   <audio> 는 Range 요청으로 조금씩 받아 간다. 캐시에 온전한 파일이 있으면
   그 사본을 잘라 206 으로 돌려주고(rangeResponse), 없으면 네트워크로 그대로
   넘기면서 재생이 잠잠해진 뒤(12초) 통째로 한 번 받아 캐시에 채운다.
   처음 한 번만 네트워크를 조금 더 쓰고, 그 뒤로는 오프라인에서도 바로 나온다. */
const bgmFetching = new Set();
const bgmTimers = new Map();

async function bgmResponse(req, url, event) {
  const key = norm(url);
  const range = req.headers.get("range");
  const cache = await caches.open(BGM);
  const hit = await cache.match(key);
  if (hit) return range ? rangeResponse(hit, range) : hit;

  const res = await fetch(req);
  if (!res) return res;
  if (res.status === 200) {
    const copy = res.clone();
    event.waitUntil(cache.put(key, copy).catch(() => {}));
  } else {
    clearTimeout(bgmTimers.get(key));
    bgmTimers.set(key, setTimeout(() => { fillBgmCache(key); }, 12000));
  }
  return res;
}

async function fillBgmCache(key) {
  bgmTimers.delete(key);
  if (bgmFetching.has(key)) return;
  bgmFetching.add(key);
  try {
    const cache = await caches.open(BGM);
    if (await cache.match(key)) return;
    const conn = navigator.connection;
    if (conn && conn.saveData) return;      // 데이터 절약 모드면 받지 않는다
    const res = await fetch(new Request(key, { cache: "no-cache" }));
    if (res && res.status === 200) await cache.put(key, res.clone());
  } catch (_) {
    /* 다음 재생 때 다시 시도한다 */
  } finally {
    bgmFetching.delete(key);
  }
}

async function mediaResponse(req, url) {
  const key = norm(url);
  const range = req.headers.get("range");
  const recent=isRecentMedia(url);
  const picked = await fromDownloads(url, range); /* 최근 개정본은 온라인 우선, 오프라인은 보존된 다운로드 */
  if (picked&&!recent) return picked;
  const cache = await caches.open(MEDIA);

  /* 최근 2회차 — 서버의 지금 음원이 먼저. 서버가 없거나 느리면 캐시로 넘어간다 */
  if (recent) {
    let fresh = null;
    try {
      fresh = await fetchWithTimeout(new Request(req, { cache: "no-store" }), NET_TIMEOUT);
    } catch (_) { fresh = null; }
    if (fresh && fresh.ok) {
      if (fresh.status === 206) {
        noteMedia(key);
      } else if (!range) {
        storeMedia(cache, key, fresh.clone(), Number(fresh.headers.get("Content-Length") || 0));
      }
      return fresh;
    }
    const saved = await cache.match(key);
    if (saved) return range ? rangeResponse(saved, range) : saved;
    if(picked)return picked;
    // No complete cached copy: allow a normal browser media request instead of
    // manufacturing a terminal 504 when the five-second network-first probe times out.
    if(fresh) return fresh;
    try { return await fetch(req); } catch (_) {}
    return new Response("", { status: 504, statusText: "offline media" });
  }

  const cached = await cache.match(key);

  if (cached && range) return rangeResponse(cached, range);
  if (cached) return cached;

  const res = await fetch(req);
  if (!res) return res;

  if (res.status === 200 && !range) {
    // 통째로 온 응답 — 플레이어가 도중에 끊으면 잘린 사본이 남으므로 길이를 확인해서 저장
    storeMedia(cache, key, res, Number(res.headers.get("Content-Length") || 0));
  } else if (res.status === 206) {
    const m = /^bytes\s+(\d+)-(\d+)\/(\d+)$/i.exec((res.headers.get("content-range") || "").trim());
    if (m && m[1] === "0" && Number(m[2]) === Number(m[3]) - 1) {
      // 첫 바이트부터 끝까지 한 번에 온 206 = 파일 전체다. 다시 받지 않고 그대로 저장
      storeMedia(cache, key, res, Number(m[3]));
    } else {
      // 앞부분만 여러 번 잘라 오는 중 = 실제 재생 중.
      // 지금 통째로 받으면 스트리밍과 경합하므로, 조용해진 뒤로 미룬다.
      noteMedia(key);
    }
  }
  if (range) noteMedia(key);
  return res;
}

/* 재생 중 표시 + 유휴 캐시 예약 (5차 14번) */
function noteMedia(key) {
  mediaActive.set(key, Date.now());
  if (mediaActive.size > 40) mediaActive.delete(mediaActive.keys().next().value);
  idleQueue.add(key);
  scheduleIdle();
}
function scheduleIdle() {
  clearTimeout(idleTimer);
  idleTimer = setTimeout(runIdleCache, 15000);
}
function runIdleCache() {
  const run = async () => {
    const now = Date.now();
    for (const key of Array.from(idleQueue)) {
      // 최근 4초 안에 요청이 있었으면 아직 재생 중 — 다음 유휴에 다시 본다
      if (now - (mediaActive.get(key) || 0) < 4000) continue;
      idleQueue.delete(key);
      await cacheFullMedia(key);
    }
    if (idleQueue.size) scheduleIdle();
  };
  if (typeof requestIdleCallback === "function") requestIdleCallback(run, { timeout: 20000 });
  else run();
}

function bumpMediaHits(key) {
  const n = (mediaHits.get(key) || 0) + 1;
  mediaHits.set(key, n);
  if (mediaHits.size > 40) mediaHits.delete(mediaHits.keys().next().value);
  return n;
}

/* 본문을 끝까지 읽어 길이를 확인한 뒤에만 저장한다.
   플레이어가 중간에 연결을 끊어 잘린 사본이 저장되면 오프라인 재생이
   중간에서 끊기므로, 그때는 버리고 뒤에서 전체를 다시 받는다. */
function storeMedia(cache, key, res, expectedLength) {
  res.clone().arrayBuffer()
    .then((buf) => {
      if (expectedLength && buf.byteLength !== expectedLength) {
        noteMedia(key);   // 잘린 사본 — 조용해진 뒤 전체를 다시 받는다
        return;
      }
      const full = new Response(buf, {
        status: 200,
        statusText: "OK",
        headers: {
          "Content-Type": res.headers.get("Content-Type") || "audio/mpeg",
          "Content-Length": String(buf.byteLength),
        },
      });
      return cache.put(key, full);
    })
    .then(() => trimMedia())
    .catch(() => { noteMedia(key); });
}

const mediaRefreshedAt=new Map();
async function cacheFullMedia(key) {
  if (fetchingMedia.has(key)) return;
  // 아직 재생 중이면 받지 않는다(대역폭 경합 = 초반 멈춤)
  if (Date.now() - (mediaActive.get(key) || 0) < 4000) { idleQueue.add(key); scheduleIdle(); return; }
  // 데이터 절약 모드면 굳이 통째로 받지 않는다
  const conn = navigator.connection;
  if (conn && conn.saveData) return;

  fetchingMedia.add(key);
  try {
    if (await caches.match(key) && (!isRecentMedia(new URL(key))||Date.now()-(mediaRefreshedAt.get(key)||0)<300000)) return;
    const res = await fetch(new Request(key, { cache: "no-cache" }));
    if (res && res.status === 200) {
      const cache = await caches.open(MEDIA);
      await cache.put(key, res.clone());
      mediaRefreshedAt.set(key,Date.now());
      if(mediaRefreshedAt.size>40)mediaRefreshedAt.delete(mediaRefreshedAt.keys().next().value);
      await trimMedia();
    }
  } catch (_) {
    /* 다음 재생 때 다시 시도한다 */
  } finally {
    fetchingMedia.delete(key);
  }
}

async function rangeResponse(cachedRes, rangeHeader) {
  try {
    const buf = await cachedRes.clone().arrayBuffer();
    const size = buf.byteLength;
    const m = /^bytes=(\d*)-(\d*)$/.exec(String(rangeHeader).trim());
    if (!m) return cachedRes;

    let start, end;
    if (m[1] === "") {
      const suffix = parseInt(m[2] || "0", 10);
      start = Math.max(0, size - suffix);
      end = size - 1;
    } else {
      start = parseInt(m[1], 10);
      end = m[2] ? parseInt(m[2], 10) : size - 1;
    }
    if (isNaN(start) || isNaN(end) || start >= size) {
      return new Response(null, { status: 416, headers: { "Content-Range": "bytes */" + size } });
    }
    end = Math.min(end, size - 1);
    const body = buf.slice(start, end + 1);
    const headers = {
      "Content-Type": cachedRes.headers.get("Content-Type") || "audio/mpeg",
      "Content-Length": String(body.byteLength),
      "Content-Range": "bytes " + start + "-" + end + "/" + size,
      "Accept-Ranges": "bytes",
    };
    return new Response(body, { status: 206, statusText: "Partial Content", headers });
  } catch (_) {
    return cachedRes;
  }
}

/* ── 캐시 용량 관리 ──────────────────────────────────────────── */
async function trimByCount(name, max) {
  const cache = await caches.open(name);
  const keys = await cache.keys();
  if (keys.length <= max) return;
  for (let i = 0; i < keys.length - max; i++) await cache.delete(keys[i]);
}

/* 웹툰 컷은 최근 3일치 날짜 폴더만 남긴다(images/webtoon/YYYY-MM-DD/…).
   그 밖의 이미지는 최대 400장까지. */
async function trimWebtoon(name) {
  const cache = await caches.open(name);
  const keys = await cache.keys();
  const stamp = /\/images\/webtoon\/(\d{4}-\d{2}-\d{2})\//;
  const byDate = new Map();

  for (const k of keys) {
    const m = stamp.exec(new URL(k.url).pathname);
    if (!m) continue;
    if (!byDate.has(m[1])) byDate.set(m[1], []);
    byDate.get(m[1]).push(k);
  }
  const dates = [...byDate.keys()].sort().reverse();
  for (const d of dates.slice(LIMITS.webtoonDays)) {
    for (const k of byDate.get(d)) await cache.delete(k);
  }
  await trimByCount(name, LIMITS.img);
}

/* 오디오는 파일명 날짜(audio/2026-12-03.mp3) 기준 최근 3회차만 남긴다. */
async function trimMedia() {
  const cache = await caches.open(MEDIA);
  const keys = await cache.keys();
  const named = keys
    .map((k) => {
      const path = new URL(k.url).pathname;
      const m = /audio\/(songs\/)?(\d{4}-\d{2}-\d{2})\.mp3$/.exec(path);
      return { k, d: m ? m[2] : "", kind:m&&m[1]?"song":"radio" };
    })
    .sort((a, b) => (a.d < b.d ? 1 : a.d > b.d ? -1 : 0));

  for (const type of ["radio","song"]) {for (const item of named.filter(x=>x.kind===type).slice(LIMITS.media)) await cache.delete(item.k);}
}
