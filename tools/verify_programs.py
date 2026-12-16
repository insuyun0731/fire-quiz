#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""라디오 안내(요일별 편성표 + 수치 암기송 음원 앱) 실화면 검증.
1480x925 / 925x1480 / 390x844 — 빈 상태(프리뷰)와 곡이 쌓인 상태를 모두 본다."""
import json
import shutil
import pathlib
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8790/"
PASS = "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199"
INIT = "localStorage.setItem('fxAuth.v1', JSON.stringify({v:1,h:'%s',exp:Date.now()+2592000000}));" % PASS
ROOT = pathlib.Path("/workspace/work/radio-tabs-wt")
OUT = ROOT / "_shots"
SONGS = ROOT / "data" / "radio" / "songs.json"
FIXTURE = ROOT / "tools" / "_songs_fixture.json"
EMPTY = ROOT / "tools" / "_songs_empty.json"
OUT.mkdir(exist_ok=True)

VIEWPORTS = [("tab-land", 1480, 925), ("tab-port", 925, 1480), ("mobile", 390, 844)]
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
report = {"empty": {}, "filled": {}}

with sync_playwright() as p:
    b = p.chromium.launch()
    for mode in ("empty", "filled"):
        shutil.copyfile(FIXTURE if mode == "filled" else EMPTY, SONGS)
        for tag, w, h in VIEWPORTS:
            ctx = b.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script(INIT)
            pg = ctx.new_page()
            errs, bad = [], []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("pageerror: %s" % e))
            pg.on("response", lambda r: bad.append("%s %s" % (r.status, r.url))
                  if r.status >= 400 and "supabase" not in r.url else None)
            pg.goto(BASE + "radio.html", wait_until="load")
            pg.wait_for_timeout(1000)

            info = {"viewport": [w, h]}
            info["switch"] = pg.evaluate("""() => [...document.querySelectorAll('.prog-switch .psw')].map(b => b.innerText.replace(/\\n/g,' '))""")
            info["progPane"] = pg.evaluate("""() => {
              const on = [...document.querySelectorAll('#paneProg [role=tab].is-today')].map(t => t.dataset.day);
              return {today: on, chip: document.getElementById('progToday').textContent,
                      visible: [...document.querySelectorAll('#paneProg .prog-card')].filter(c=>!c.hidden).length};
            }""")
            days = {}
            for d in DAYS:
                pg.click(f"#prog-tab-{d}")
                pg.wait_for_timeout(60)
                days[d] = pg.evaluate("""() => {
                  const v = [...document.querySelectorAll('#paneProg .prog-card')].filter(p => !p.hidden);
                  return v.length === 1 ? v[0].dataset.day : 'BAD' + v.length;
                }""")
            info["days"] = days
            pg.click("#prog-tab-wed")
            pg.wait_for_timeout(80)
            pg.screenshot(path=str(OUT / f"{tag}-{mode}-top.png"))

            # 암기송 탭
            pg.click("#psw-song")
            pg.wait_for_timeout(500)
            info["song"] = pg.evaluate("""() => {
              const q = s => document.querySelector(s);
              const art = q('#saArt');
              const seek = q('#saSeek');
              return {
                paneHidden: q('#paneSong').hidden,
                preview: q('#saPlayer').classList.contains('is-preview'),
                artImg: (art.style.backgroundImage || '').slice(0, 40),
                title: q('#saTitle').textContent,
                artist: q('#saArtist').textContent,
                genre: q('#saGenre').textContent,
                len: q('#saLen').textContent,
                seekDisabled: seek.disabled,
                seekValue: seek.value,
                cur: q('#saCur').textContent, dur: q('#saDur').textContent,
                lyrLines: document.querySelectorAll('#saLyrics .sa-lyr-line').length,
                lyrFirst: (q('#saLyrics .sa-lyr-line') || {}).textContent || null,
                emptyHidden: q('#songEmpty').hidden,
                emptyText: q('#songEmpty').hidden ? null : q('#songEmpty').innerText.replace(/\\n/g, ' / ').slice(0, 220),
                listHidden: q('#songList').hidden,
                nItems: document.querySelectorAll('#songList .song-item').length,
                count1: q('#songCount').textContent, count2: q('#songCount2').textContent,
                paneH: Math.round(q('#paneSong').getBoundingClientRect().height),
                overflowW: q('#paneSong').scrollWidth - q('#paneSong').clientWidth,
                docOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
              };
            }""")

            if mode == "filled":
                acts = {}
                acts["cards"] = pg.evaluate("""() => [...document.querySelectorAll('#songList .song-item')].map(li => ({
                  t: li.querySelector('.si-t').textContent,
                  who: li.querySelector('.si-who').textContent,
                  g: (li.querySelector('.si-g')||{}).textContent || '',
                  len: (li.querySelector('.si-len')||{}).textContent || '',
                  art: (li.querySelector('.si-art').style.backgroundImage || '').slice(0, 30),
                  meta: li.querySelector('.si-m').textContent,
                  lyr: !!li.querySelector('details'),
                  play: !!li.querySelector('.si-play')}))""")
                # 카드 재생 → 플레이어 상태
                pg.click("#songList .song-item:nth-child(2) .si-play")
                pg.wait_for_timeout(600)
                acts["play"] = pg.evaluate("""() => {
                  const a = document.getElementById('songAudio');
                  return {src: a.getAttribute('src'), paused: a.paused,
                          title: document.getElementById('saTitle').textContent,
                          artist: document.getElementById('saArtist').textContent,
                          art: document.getElementById('saArt').style.backgroundImage.slice(0, 30),
                          dur: document.getElementById('saDur').textContent,
                          playing: document.getElementById('spPlay').textContent,
                          on: document.querySelectorAll('#songList .song-item.is-on').length};
                }""")
                # 싱크 가사: 첫 곡으로 돌아가 metadata 로딩을 기다린 뒤 시간 이동
                pg.evaluate("""() => { document.querySelectorAll('#songList .si-play')[0].click(); }""")
                pg.wait_for_function("() => { const a=document.getElementById('songAudio'); return a.readyState >= 1 && a.duration > 1; }", timeout=15000)
                pg.wait_for_timeout(200)
                acts["sync0"] = pg.evaluate("""() => {
                  const a = document.getElementById('songAudio');
                  a.currentTime = 0.2; a.dispatchEvent(new Event('timeupdate'));
                  return {t: a.currentTime, on: [...document.querySelectorAll('#saLyrics .sa-lyr-line')].findIndex(p => p.classList.contains('on'))};
                }""")
                acts["sync13"] = pg.evaluate("""() => {
                  const a = document.getElementById('songAudio');
                  a.currentTime = 13; a.dispatchEvent(new Event('timeupdate'));
                  return {t: a.currentTime, on: [...document.querySelectorAll('#saLyrics .sa-lyr-line')].findIndex(p => p.classList.contains('on'))};
                }""")
                acts["sync26"] = pg.evaluate("""() => {
                  const a = document.getElementById('songAudio');
                  a.currentTime = 26; a.dispatchEvent(new Event('timeupdate'));
                  return {t: a.currentTime, on: [...document.querySelectorAll('#saLyrics .sa-lyr-line')].findIndex(p => p.classList.contains('on'))};
                }""")
                # 가사 줄 클릭 → 시크
                pg.click("#saLyrics .sa-lyr-line:nth-child(2)")
                pg.wait_for_timeout(250)
                acts["lyricSeek"] = pg.evaluate("() => Math.round(document.getElementById('songAudio').currentTime)")
                # 가사 없는 곡(2번) → 진행률 비례
                pg.evaluate("""() => { document.querySelectorAll('#songList .si-play')[1].click(); }""")
                pg.wait_for_function("() => { const a=document.getElementById('songAudio'); return a.readyState >= 1 && a.duration > 1; }", timeout=15000)
                pg.wait_for_timeout(200)
                acts["plainLines"] = pg.evaluate("""() => {
                  const a = document.getElementById('songAudio');
                  a.currentTime = (a.duration || 60) * 0.8; a.dispatchEvent(new Event('timeupdate'));
                  const ls = [...document.querySelectorAll('#saLyrics .sa-lyr-line')];
                  return {n: ls.length, on: ls.findIndex(p => p.classList.contains('on'))};
                }""")
                # 시크바·미디어세션·반복
                acts["seekBar"] = pg.evaluate("""() => {
                  const s = document.getElementById('saSeek'); const a = document.getElementById('songAudio');
                  s.value = 500; s.dispatchEvent(new Event('input'));
                  return {disabled: s.disabled, current: Math.round(a.currentTime)};
                }""")
                acts["mediaSession"] = pg.evaluate("""() => {
                  if (!('mediaSession' in navigator)) return 'no mediaSession';
                  const m = navigator.mediaSession.metadata;
                  return m ? {title: m.title, artist: m.artist, album: m.album,
                              artwork: m.artwork.map(w => w.sizes + ' ' + (w.type||''))} : 'no metadata';
                }""")
                pg.click("#spRepeat")
                acts["repeat"] = pg.evaluate("() => ({pressed: document.getElementById('spRepeat').getAttribute('aria-pressed'), label: document.getElementById('spRepeat').getAttribute('aria-label')})")
                pg.screenshot(path=str(OUT / f"{tag}-{mode}-song.png"))
                pg.locator("#paneSong").screenshot(path=str(OUT / f"{tag}-{mode}-song-el.png"))
                info["acts"] = acts
            else:
                pg.screenshot(path=str(OUT / f"{tag}-{mode}-song.png"))
                pg.locator("#paneSong").screenshot(path=str(OUT / f"{tag}-{mode}-song-el.png"))

            info["badRequests"] = bad
            info["consoleErrors"] = errs
            report[mode][tag] = info
            ctx.close()
    b.close()

shutil.copyfile(EMPTY, SONGS)
OUT.joinpath("report3.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print("done")
