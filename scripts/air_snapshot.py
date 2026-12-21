"""서울 25개 구 실시간 대기질을 지금 한 번 받아, 시간별 기록 CSV에 덧붙인다.

사용법: uv run python scripts/air_snapshot.py      (매 교시 시작마다 한 번)
air_snapshot.sh 와 같은 일을 하고, 같은 CSV에 같은 모양으로 기록한다(번갈아 써도 됨).
"""

import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

API_HOST = os.environ.get("API_HOST", "http://openapi.seoul.go.kr:8088")
RAW_DIR = Path("data/raw/seoul/air")
CSV_PATH = Path("data/interim/air_timeseries.csv")
HEADER = "측정시각,권역,구,PM10,PM25,통합지수,등급"
FIELDS = ["MSRMT_DT", "SAREA_NM", "MSRSTN_NM", "PM", "FPM", "CAI_IDX", "CAI_GRD"]


def read_key() -> str:
    """.env 에서 SEOUL_KEY= 줄의 값을 읽는다."""
    for line in Path(".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("SEOUL_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit("❌ .env 에 SEOUL_KEY= 줄이 없습니다")


def csv_cell(v) -> str:
    """jq @csv 와 같은 모양: 글자는 "따옴표", 숫자는 그대로, 값 없음(null)은 빈칸."""
    if v is None:
        return ""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(v)
    return '"' + str(v).replace('"', '""') + '"'


def main() -> None:
    key = read_key()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw = RAW_DIR / f"air_{datetime.now():%Y%m%d_%H%M}.json"

    # 받기 — 실패(HTTP 오류·30초 초과)하면 예외로 멈춤
    url = f"{API_HOST}/{key}/json/RealtimeCityAir/1/25/"
    with urllib.request.urlopen(url, timeout=30) as resp:
        body = resp.read()
    raw.write_bytes(body)

    # 응답 확인 — 정상 코드(INFO-000)가 아니면 앞부분을 보여 주고 멈춤
    try:
        data = json.loads(body)["RealtimeCityAir"]
        ok = data["RESULT"]["CODE"] == "INFO-000"
    except (ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        print(f"❌ 실패: {body[:200].decode('utf-8', 'replace')}", file=sys.stderr)
        sys.exit(1)

    rows = data["row"]
    stamp = rows[0]["MSRMT_DT"]
    if not CSV_PATH.exists():
        CSV_PATH.write_text(HEADER + "\n", encoding="utf-8", newline="")  # Windows에서도 \n 으로

    # 같은 측정시각이 이미 있으면 건너뜀(대기질은 1시간마다 갱신)
    text = CSV_PATH.read_text(encoding="utf-8")
    if any(line.startswith(f'"{stamp}",') for line in text.splitlines()):
        print(f"⏭  {stamp} 측정분은 이미 기록돼 있습니다(대기질은 1시간마다 갱신).")
        return

    with CSV_PATH.open("a", encoding="utf-8", newline="") as f:
        for r in rows:
            f.write(",".join(csv_cell(r.get(k)) for k in FIELDS) + "\n")

    total = len(CSV_PATH.read_text(encoding="utf-8").splitlines()) - 1
    print(f"✅ {stamp} 측정분 {len(rows)}개 구 추가 → {CSV_PATH.as_posix()} (지금까지 {total}줄)")


if __name__ == "__main__":
    main()
