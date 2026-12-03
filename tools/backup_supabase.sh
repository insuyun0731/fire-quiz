#!/usr/bin/env bash
# ============================================================
#  tools/backup_supabase.sh — quiz_sync 테이블 로컬 백업
# ------------------------------------------------------------
#  · public.quiz_sync 의 모든 행(sync_key · payload · updated_at)을
#    한 파일로 떠서 work/backups/ 에 남긴다.
#  · 저장소에는 절대 커밋하지 않는다(학습 기록·대화가 들어 있다).
#    → 백업 경로는 저장소 밖(work/backups)이 기본값.
#  · 보관 90일: 같은 폴더의 quiz_sync_*.json 중 90일이 지난 파일을 지운다.
#
#  사용:
#     tools/backup_supabase.sh                 # 오늘 날짜로 백업 + 정리
#     OUT_DIR=~/어딘가 tools/backup_supabase.sh
#     SUPABASE_KEY=... tools/backup_supabase.sh   # 키를 바꿔 쓸 때
#  필요한 것: curl, python3
# ============================================================
set -euo pipefail

SUPABASE_URL="${SUPABASE_URL:-https://rodxhpayhngqnovhkvdu.supabase.co}"
# publishable key — 각 페이지 HTML 에 이미 들어 있는 공개 키(비밀 아님)
SUPABASE_KEY="${SUPABASE_KEY:-sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK}"
TABLE="${TABLE:-quiz_sync}"
KEEP_DAYS="${KEEP_DAYS:-90}"

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${OUT_DIR:-$(cd "$HERE/../.." && pwd)/backups}"
STAMP="$(TZ=Asia/Seoul date +%F)"
OUT_FILE="$OUT_DIR/${TABLE}_${STAMP}.json"

mkdir -p "$OUT_DIR"

TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

code="$(curl -sS -o "$TMP" -w '%{http_code}' \
  "$SUPABASE_URL/rest/v1/${TABLE}?select=sync_key,payload,updated_at&order=sync_key.asc" \
  -H "apikey: $SUPABASE_KEY" \
  -H "Authorization: Bearer $SUPABASE_KEY")"

if [ "$code" != "200" ]; then
  echo "백업 실패: HTTP $code" >&2
  head -c 400 "$TMP" >&2; echo >&2
  exit 1
fi

# 응답을 { exportedAt, source, count, rows:[...] } 로 감싸 저장하고 검증한다
python3 - "$TMP" "$OUT_FILE" "$SUPABASE_URL" "$TABLE" <<'PY'
import json, sys, datetime
src, dst, url, table = sys.argv[1:5]
rows = json.load(open(src, encoding="utf-8"))
if not isinstance(rows, list) or not rows:
    raise SystemExit("백업 실패: 행이 비어 있습니다")
for r in rows:
    if "sync_key" not in r or "payload" not in r:
        raise SystemExit("백업 실패: 예상한 열이 없습니다 — %r" % list(r)[:5])
kst = datetime.timezone(datetime.timedelta(hours=9))
doc = {
    "exportedAt": datetime.datetime.now(kst).isoformat(timespec="seconds"),
    "source": url + "/rest/v1/" + table,
    "count": len(rows),
    "rows": rows,
}
with open(dst, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
print("저장: %s" % dst)
print("행 %d개 — %s" % (len(rows), ", ".join(r["sync_key"] for r in rows)))
for r in rows:
    p = r.get("payload")
    n = len(p) if isinstance(p, (list, dict)) else "-"
    print("  · %-34s 최신 %s  (payload 항목 %s)" % (r["sync_key"], r.get("updated_at", "?"), n))
PY

# 보관 90일 — 오래된 백업 정리
find "$OUT_DIR" -maxdepth 1 -name "${TABLE}_*.json" -type f -mtime "+${KEEP_DAYS}" -print -delete \
  | sed 's/^/오래된 백업 삭제: /'
