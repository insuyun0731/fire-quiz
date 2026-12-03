# data/quarantine — 콘텐츠 검증 보류 큐

`tools/verify_content.py` 가 G1 검증에서 **error** 를 찾으면 게시를 보류하고,
그 회차의 문항·검증 결과를 이 폴더에 JSON 으로 남깁니다(fail-closed).

- 파일 이름: `YYYY-MM-DD-HHMMSS-{page}-{round}.json`
- `index.jsonl`: 언제 무엇이 보류됐는지 한 줄씩 쌓이는 목록.
- 보류된 회차는 **기존 회차를 덮어쓰지 않습니다.** 고친 뒤 다시 검증해 통과하면 그때 게시합니다.
- 도구·환경 오류(원문 폴더 없음, 파싱 실패 등)는 종료 코드 3 이며 여기에 쓰지 않습니다
  (일정 루틴은 계속 돌아야 하므로 fail-open).

확인:

```bash
python3 tools/verify_content.py --page index        # 통과 0 · 보류 2 · 도구오류 3
cat data/quarantine/index.jsonl
```
