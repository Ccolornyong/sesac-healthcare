"""요양병원 고르기용 표를 만든다 — 식대가산·간호등급·기타인력을 요양병원 한 곳당 한 줄로.

입력: HIRA 「전국 병의원 및 약국 현황」 zip을 푼 폴더 (원본 CSV, CP949)
출력: exports/day12/care.csv (전국 요양병원, 앱은 이것만 읽는다)

사용 예)
  uv run python -m hc.care
  uv run python -m hc.care --raw data/tmp/unzip --out exports/day12/care.csv

전문병원 지정 정보는 쓰지 않는다: 2026.9. 기준 요양병원 중 전문병원은 0곳.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

from hc.hira import canonical_sido

RAW = Path("data/tmp/unzip")
OUT = Path("exports/day12/care.csv")
KIND = "요양병원"
STAFF = ["약사", "작업치료사", "사회복지사", "물리치료사"]


def read_raw(folder: Path, number: int) -> pd.DataFrame:
    """zip 안 파일은 '8.의료기관별…(2026.9.).csv'처럼 번호로 시작한다. 번호로 찾아 모두 글자로 읽는다."""
    found = sorted(folder.glob(f"{number}.*.csv"))
    if len(found) != 1:
        raise FileNotFoundError(f"{folder}/{number}.*.csv 를 하나 찾아야 하는데 {len(found)}개입니다")
    return pd.read_csv(found[0], encoding="cp949", dtype=str, keep_default_na=False)


def meal_wide(meal: pd.DataFrame) -> pd.DataFrame:
    """식대가산(기관당 영양사·조리사 2줄) → 기관당 1줄: 영양사_인원, 영양사_가산, 조리사_인원, 조리사_가산."""
    m = meal.assign(인원=pd.to_numeric(meal["산정인원수"], errors="coerce").fillna(0).astype(int),
                    가산=meal["일반식 가산여부"].eq("Y"))
    wide = m.pivot_table(index="암호화요양기호", columns="유형코드명", values=["인원", "가산"], aggfunc="first")
    wide.columns = [f"{job}_{what}" for what, job in wide.columns]
    return wide[["영양사_인원", "영양사_가산", "조리사_인원", "조리사_가산"]].astype(
        {"영양사_인원": int, "조리사_인원": int, "영양사_가산": bool, "조리사_가산": bool})


def grade_wide(nurse: pd.DataFrame) -> pd.DataFrame:
    """간호등급 → 기관당 1줄: 간호인력등급, 의사인력등급 (요양병원은 이 두 유형만 있다). 숫자가 아니면 빈칸."""
    g = nurse[nurse["유형코드명"].isin(["간호인력", "의사인력"])]
    wide = g.pivot_table(index="암호화요양기호", columns="유형코드명", values="간호등급", aggfunc="first")
    wide = wide.apply(pd.to_numeric, errors="coerce").astype("Int64")
    return wide.rename(columns={"간호인력": "간호인력등급", "의사인력": "의사인력등급"})


def staff_wide(etc: pd.DataFrame) -> pd.DataFrame:
    """기타인력 → 기관당 1줄: 약사·작업치료사·사회복지사·물리치료사 인원 (없으면 0)."""
    e = etc.assign(인원=pd.to_numeric(etc["기타인력수"], errors="coerce").fillna(0).astype(int))
    wide = e.pivot_table(index="암호화요양기호", columns="기타인력코드명", values="인원", aggfunc="sum", fill_value=0)
    return wide.reindex(columns=STAFF, fill_value=0)


def build(raw: Path) -> pd.DataFrame:
    hosp = read_raw(raw, 1)
    hosp["시도"] = canonical_sido(hosp)
    hosp = hosp[hosp["종별코드명"] == KIND]

    care = pd.DataFrame({
        "id": hosp["암호화요양기호"], "이름": hosp["요양기관명"],
        "시도": hosp["시도"], "구": hosp["시군구코드명"], "주소": hosp["주소"], "전화": hosp["전화번호"],
        "위도": pd.to_numeric(hosp["좌표(Y)"], errors="coerce"), "경도": pd.to_numeric(hosp["좌표(X)"], errors="coerce"),
        "개설연도": pd.to_numeric(hosp["개설일자"].str[:4], errors="coerce").astype("Int64"),
        "의사수": pd.to_numeric(hosp["총의사수"], errors="coerce").fillna(0).astype(int),
    })

    # 상세표는 모두 '기관당 1줄'로 만든 뒤 붙인다 — 그대로 붙이면 행이 불어난다
    care = (care
            .merge(meal_wide(read_raw(raw, 8)), left_on="id", right_index=True, how="left", validate="one_to_one")
            .merge(grade_wide(read_raw(raw, 9)), left_on="id", right_index=True, how="left", validate="one_to_one")
            .merge(staff_wide(read_raw(raw, 12)), left_on="id", right_index=True, how="left", validate="one_to_one"))

    # 식대 신고가 없는 곳은 '정보 없음' — 가산 False로 두되, 신고 여부를 따로 남긴다
    care["식대정보"] = care["영양사_가산"].notna()
    for col in ["영양사_가산", "조리사_가산"]:
        care[col] = care[col].astype("boolean").fillna(False).astype(bool)
    for col in ["영양사_인원", "조리사_인원", *STAFF]:
        care[col] = care[col].fillna(0).astype(int)
    return care.reset_index(drop=True)


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="hc.care", description="요양병원 고르기용 표(care.csv)를 만든다")
    p.add_argument("--raw", type=Path, default=RAW, help="zip을 푼 폴더")
    p.add_argument("--out", type=Path, default=OUT, help="저장할 CSV")
    a = p.parse_args(argv)

    care = build(a.raw)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    care.to_csv(a.out, index=False, encoding="utf-8-sig")
    print(f"  요양병원: {len(care):,}곳 (시도 {care['시도'].nunique()}곳)")
    print(f"  식대 신고: {int(care['식대정보'].sum()):,} · 영양사+조리사 가산: "
          f"{int((care['영양사_가산'] & care['조리사_가산']).sum()):,}")
    print(f"  간호인력등급 있음: {int(care['간호인력등급'].notna().sum()):,} · "
          f"약사 있음: {int((care['약사'] > 0).sum()):,} · 작업치료사 있음: {int((care['작업치료사'] > 0).sum()):,}")
    print(f"💾 저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
