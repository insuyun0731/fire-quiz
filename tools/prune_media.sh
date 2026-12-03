#!/usr/bin/env bash
# ============================================================
#  tools/prune_media.sh — 지난 회차 미디어를 저장소 밖으로 옮길 후보 찾기
# ------------------------------------------------------------
#  기본은 "보여 주기만" 한다. --apply 를 주면
#    work/media-archive/ 아래로 복사한 뒤 git rm --cached + 파일 삭제
#    (커밋·푸시는 하지 않는다 — 사람이 확인하고 커밋한다)
#
#  남기는 범위 (sw.js 의 캐시 정책과 같은 숫자)
#    · audio/                 : 날짜 파일 중 최근 3개 (+ 날짜가 아닌 이름은 항상 보존)
#    · images/webtoon/{날짜}/ : 최근 3일
#
#  사용:
#     tools/prune_media.sh              # 후보 목록 + 절약 용량
#     tools/prune_media.sh --apply      # 실제로 옮기기
#  필요한 것: git, python3
# ============================================================
set -euo pipefail

KEEP_AUDIO="${KEEP_AUDIO:-3}"
KEEP_WEBTOON_DAYS="${KEEP_WEBTOON_DAYS:-3}"
APPLY="${1:-}"

REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
ARCHIVE="${ARCHIVE:-$(cd "$REPO/.." && pwd)/media-archive}"

python3 - "$KEEP_AUDIO" "$KEEP_WEBTOON_DAYS" "$APPLY" "$ARCHIVE" <<'PY'
import os, re, subprocess, sys, datetime
keep_audio = int(sys.argv[1]); keep_days = int(sys.argv[2])
apply = sys.argv[3] == "--apply"; archive = sys.argv[4]
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")

cands = []

# ── 라디오: 날짜 파일 중 최근 N개만 남긴다. 날짜 아닌 이름(ep01 등)은 보존
audio = "audio"
if os.path.isdir(audio):
    dated, other = [], []
    for f in os.listdir(audio):
        p = os.path.join(audio, f)
        if not os.path.isfile(p) or not f.lower().endswith(".mp3"):
            continue
        (dated if DATE.match(f) else other).append(p)
    dated.sort(reverse=True)
    cands += [("audio", p) for p in dated[keep_audio:]]
    print(f"== 라디오: 날짜 파일 {len(dated)}개 중 최근 {keep_audio}개 유지, 이름 고정 파일 {len(other)}개 보존")

# ── 웹툰: 날짜 폴더 중 최근 N일만 남긴다
wt = os.path.join("images", "webtoon")
if os.path.isdir(wt):
    days = sorted([d for d in os.listdir(wt) if DATE.match(d)], reverse=True)
    print(f"== 웹툰: {len(days)}일치 중 최근 {keep_days}일 유지")
    for d in days[keep_days:]:
        base = os.path.join(wt, d)
        for root, _dirs, files in os.walk(base):
            for f in files:
                cands.append(("webtoon", os.path.join(root, f)))
else:
    print("== 웹툰: images/webtoon 폴더 없음")

if not cands:
    print("→ 옮길 후보가 없습니다. 지금이 가장 가벼운 상태입니다.")
    sys.exit(0)

total = sum(os.path.getsize(p) for _k, p in cands if os.path.exists(p))
print("\n== 후보 ==")
for _kind, p in cands:
    if os.path.exists(p):
        print(f"  {os.path.getsize(p)/1048576:6.2f} MB  {p}")
print(f"\n→ 옮기면 저장소에서 약 {total/1048576:.1f} MB 가 빠집니다.")

def dirsize(path):
    s = 0
    for root, _d, files in os.walk(path):
        for f in files:
            try: s += os.path.getsize(os.path.join(root, f))
            except OSError: pass
    return s
here = sum(dirsize(x) for x in ("audio", "images", "archives"))
print(f"→ 미디어 폴더 합계(audio+images+archives): {here/1048576:.1f} MB")

if not apply:
    print("\n보여 주기만 했습니다. 실제로 옮기려면: tools/prune_media.sh --apply")
    sys.exit(0)

print()
for kind, p in cands:
    if not os.path.exists(p):
        continue
    dest = os.path.join(archive, p)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if not os.path.exists(dest):
        subprocess.run(["cp", "-p", p, dest], check=True)
    subprocess.run(["git", "rm", "-q", "--cached", "--ignore-unmatch", p],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(p)
    print(f"옮김: {p} → {dest}")

print("\n완료. 커밋은 하지 않았습니다 — 확인 후:")
print("  git add -A && git commit -m 'chore(media): 지난 회차 미디어 저장소 밖으로 이동' && git push")
PY
