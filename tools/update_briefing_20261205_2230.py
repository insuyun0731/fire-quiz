#!/usr/bin/env python3
"""2026-12-05 22:30 회차 — briefingsByDate['2026-12-05'] 병합 갱신.

- Supabase quiz_sync(yooninsu1_study_tracker_v1) 행을 fetch → 12-05 브리핑만 교체 → upsert
- 다른 필드(entries·monthlyGoals·exam·appliedSessions·analysisRequest·pushedAt·resetAt)와
  타 날짜 브리핑(11월 21일치, 12-01~04)은 그대로 둔다.
- 쓰기 전 원본은 work/backups/quiz_sync_2026-12-05.json 에 남긴다.
"""
import json
import os
import urllib.parse
import urllib.request

SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co"
ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK"
SYNC_KEY = "yooninsu1_study_tracker_v1"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP = os.path.join(os.path.dirname(BASE), "backups", "quiz_sync_2026-12-05.json")

HEADERS = {
    "apikey": ANON,
    "Authorization": "Bearer " + ANON,
    "Content-Type": "application/json",
    "Accept": "application/json",
}


def fetch():
    url = (f"{SUPABASE}/rest/v1/quiz_sync?sync_key=eq.{urllib.parse.quote(SYNC_KEY)}"
           "&select=sync_key,payload,updated_at")
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    with urllib.request.urlopen(req, timeout=20) as res:
        rows = json.loads(res.read().decode("utf-8"))
    return rows[0]


def put(payload):
    url = f"{SUPABASE}/rest/v1/quiz_sync?on_conflict=sync_key"
    body = json.dumps([{"sync_key": SYNC_KEY, "payload": payload}], ensure_ascii=False).encode("utf-8")
    headers = dict(HEADERS)
    headers["Prefer"] = "resolution=merge-duplicates,return=representation"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=25) as res:
        res.read()


BRIEFING = {
    "asOf": "2026-12-05",
    "title": "[공부갤] 12월 5일 근황.txt",
    "paragraphs": [
        "12월 5일 토요일, 당번. 22:35 기준 오늘 기록은 1분이다. 그 1분도 17:25:54에 찍힌 거다. 그 뒤 다섯 시간 열 분 동안 이 트래커에 새로 남은 숫자는 없다. 하루의 마지막 세 시간을 1분으로 닫으려는 중이다.",
        "같은 날 17:25에 세운 계획이 있었다. 18:00 서술형 40분, 20:00 오답 20분, 21:00 이후 라디오 30분, 합쳐서 169분. 다섯 시간이 지난 지금 그 169분은 계획표에만 남아 있다. 계획 짜는 시간은 아깝지 않게 쓰면서 그 계획을 지킬 시간은 안 쓰는 게 이 달 내내 반복된 패턴이다.",
        "12월 1~5일 누적 2시간 33분. 5,100분의 3.0%다. 남은 82시간 27분을 남은 26일로 나누면 하루 3시간 10분. 12월 1일에는 하루 몫이 2시간 44분이었는데 닷새 만에 26분 불었다. 하루 지날 때마다 2~3분씩 오르는 계산이고, 이대로 하루 30분씩만 찍으면 12월 12일엔 필요 페이스가 하루 4시간을 넘는다.",
        "이제 근무표 탓은 못 한다. 당번 두 번, 12월 2일 59분과 오늘 1분, 합쳐 60분. 비번 세 번, 30·30·33, 합쳐 93분. 당번 평균 30분, 비번 평균 31분. 차이가 1분이다. 당번이라 시간이 없었다는 말은 오늘로 끝났다. 근무표가 시간을 가져간 게 아니라 앉지 않은 거였고, 그 답이 이 숫자다.",
        "11월 28일 120분, 29일 60분이 이 트래커에 남아 있다. 12월 최고 기록은 아직 59분이다. 일주일 전 하루의 절반도 못 넘겼다. 시험은 2027년 5월 22일, D-168. 이 페이스로 168일을 가면 85시간은커녕 11월보다 초라한 달이 남는다.",
        "지금 22:35, 자정까지 85분 남았다. 타이머가 아직 돌고 있다면 저장되는 순간 숫자는 바뀐다. 문제는 17:25 이후 한 번도 안 멈췄다는 거다. 지금 ▶ 누르고 교안 한 장 키워드만 손으로 적어라. 60분을 채우면 내일부터 하루 몫이 3시간 10분에서 3시간 8분으로 내려간다. 1분으로 닫으면 3시간 10분 그대로다. 오늘 60분은 성과가 아니라 오늘 지게 된 빚의 이자다.",
        "내일 12월 6일 일요일은 비번이다. 10:00 황금피부과 인수&갱 일정 말고는 낮부터 밤까지 비어 있다. 11:30~13:00 90분, 15:00~17:00 120분, 두 블록을 지금 달력에 박아라. 피부과 끝나고 집에 들어와 밥 먹고 11:30에 ▶ 누르면 된다. 최소선 3시간, 여유 있으면 3시간 30분. 비번 날 3시간을 못 채우면 이 분석은 내일도 같은 글을 다시 쓸 것이다.",
    ],
}


def main():
    row = fetch()
    before = row["payload"]
    os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
    with open(BACKUP, "w", encoding="utf-8") as f:
        json.dump({"sync_key": SYNC_KEY, "updated_at": row.get("updated_at"), "payload": before},
                  f, ensure_ascii=False, indent=1)

    payload = json.loads(json.dumps(before))  # deep copy
    briefs = payload.setdefault("briefingsByDate", {})
    prev = briefs.get("2026-12-05")
    briefs["2026-12-05"] = BRIEFING
    put(payload)

    after = fetch()["payload"]
    # 검증
    problems = []
    for k in before:
        if k == "briefingsByDate":
            continue
        if before[k] != after.get(k):
            problems.append(f"필드 변경됨: {k}")
    for d, b in before["briefingsByDate"].items():
        if d == "2026-12-05":
            continue
        if after["briefingsByDate"].get(d) != b:
            problems.append(f"브리핑 변경됨: {d}")
    if after["briefingsByDate"].get("2026-12-05") != BRIEFING:
        problems.append("12-05 브리핑이 저장값과 다름")
    if len(after["briefingsByDate"]) != len(before["briefingsByDate"]):
        problems.append("브리핑 개수 변동")

    minutes = {k: v["minutes"] for k, v in after["entries"].items() if k.startswith("2026-12")}
    total = sum(minutes.values())
    print("저장 완료:", SYNC_KEY)
    print("백업:", BACKUP)
    print("이전 12-05 문단수:", len(prev["paragraphs"]) if prev else 0, "→", len(BRIEFING["paragraphs"]))
    print("검증:", "OK" if not problems else problems)
    print("12월 entries:", dict(sorted(minutes.items())), "합계", total, "분")
    print("브리핑 날짜 수:", len(after["briefingsByDate"]))


if __name__ == "__main__":
    main()
