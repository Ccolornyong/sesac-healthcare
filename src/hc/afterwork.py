"""퇴근 후 진료 사막 지도: 동네(구+법정동)별로 퇴근 후에 문 여는 병의원이 얼마나 가까운지 계산한다.

대시보드: uv run streamlit run app/afterwork_app.py
"""
import re

import numpy as np
import pandas as pd

from hc.seoul import gu_of, is_open, load_rows

# 퇴근 후 직장인이 감기·복통 등으로 찾는 곳. 치과·한의원·요양병원은 기본에서 뺀다(대시보드에서 다시 켤 수 있음).
DEFAULT_KINDS = ["의원", "병원", "종합병원", "보건소"]
DONG_RE = re.compile(r"\(([^,()]+?(?:동|가))[,)]")  # '... (가산동, 3층)' → '가산동'


def dong_of(address) -> str | None:
    """'서울특별시 금천구 벚꽃로 286 (가산동)' → '가산동'. 괄호에 동이 없으면 None."""
    if not isinstance(address, str):
        return None
    m = DONG_RE.search(address)
    return m.group(1).strip() if m else None


def load_hospitals() -> pd.DataFrame:
    """가장 최근에 받은 TbHospitalInfo를 정리한다(병원 ID로 중복 제거, 좌표 없는 곳 제외)."""
    raw = load_rows("TbHospitalInfo").drop_duplicates("HPID")
    out = pd.DataFrame({
        "이름": raw["DUTYNAME"],
        "종별": raw["DUTYDIVNAM"],
        "구": raw["DUTYADDR"].map(gu_of),
        "동": raw["DUTYADDR"].map(dong_of),
        "주소": raw["DUTYADDR"],
        "전화": raw["DUTYTEL1"],
        "위도": pd.to_numeric(raw["WGS84LAT"], errors="coerce"),
        "경도": pd.to_numeric(raw["WGS84LON"], errors="coerce"),
    })
    for day in range(1, 9):
        out[f"S{day}"] = raw[f"DUTYTIME{day}S"]
        out[f"C{day}"] = raw[f"DUTYTIME{day}C"]
    return out.dropna(subset=["위도", "경도"]).reset_index(drop=True)


def mark_open(hosp: pd.DataFrame, day: int, hhmm: int) -> pd.Series:
    """요일 day(1=월 … 7=일, 8=공휴일), 시각 hhmm 에 문을 연 곳이면 True."""
    return pd.Series([is_open(s, c, hhmm) for s, c in zip(hosp[f"S{day}"], hosp[f"C{day}"])], index=hosp.index)


def haversine_km(lat1, lon1, lat2, lon2):
    """두 좌표(배열 가능) 사이의 직선거리(km)."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def dong_table(hosp: pd.DataFrame, open_now: pd.Series) -> pd.DataFrame:
    """동네별 병의원 수·퇴근 후 진료 수·비율·가장 가까운 퇴근 후 진료까지 거리(km)와 취약 점수."""
    h = hosp.assign(퇴근후=open_now.to_numpy()).dropna(subset=["구", "동"])
    t = (
        h.groupby(["구", "동"])
        .agg(병의원=("이름", "size"), 퇴근후진료=("퇴근후", "sum"), 위도=("위도", "mean"), 경도=("경도", "mean"))
        .reset_index()
    )
    t["퇴근후진료"] = t["퇴근후진료"].astype(int)
    t["퇴근후비율"] = (t["퇴근후진료"] / t["병의원"]).round(3)

    opened = h[h["퇴근후"]]
    if opened.empty:
        t["최근접진료_km"] = np.inf
    else:  # 동네 중심점 × 퇴근 후 문 연 병의원 거리표에서 가장 가까운 값
        d = haversine_km(t["위도"].to_numpy()[:, None], t["경도"].to_numpy()[:, None],
                         opened["위도"].to_numpy()[None, :], opened["경도"].to_numpy()[None, :])
        t["최근접진료_km"] = d.min(axis=1).round(2)

    # 취약 점수(0~100, 클수록 취약): 퇴근 후 비율이 낮을수록 + 가장 가까운 진료가 멀수록
    ratio_rank = 1 - t["퇴근후비율"].rank(pct=True)
    dist_rank = t["최근접진료_km"].rank(pct=True)
    t["취약점수"] = (50 * ratio_rank + 50 * dist_rank).round(1)
    return t.sort_values("취약점수", ascending=False).reset_index(drop=True)


def near(table: pd.DataFrame, lat: float, lon: float, radius_km: float) -> pd.DataFrame:
    """기준점에서 radius_km 안의 동네만, 취약한 순서로."""
    out = table.assign(거리_km=haversine_km(lat, lon, table["위도"], table["경도"]).round(2))
    return out[out["거리_km"] <= radius_km].sort_values(["취약점수", "거리_km"], ascending=[False, True])
