"""증상별 한의원 지도: 한의원·한방병원의 이름·비고·설명 글에서 증상 단어를 찾고, 점심시간을 반영해 지금 진료 중인지 판정한다.

대시보드: uv run streamlit run app/health_now_plus.py

⚠️ TbHospitalInfo 의 설명(DUTYINF) 칸은 기관끼리 뒤섞여 있다(다른 병원 소개 글이 들어 있는 경우가 많음).
   그래서 단어가 어느 칸에서 나왔는지로 신뢰도를 매긴다.
     높음 = 이름 또는 비고(DUTYETC)에서 나옴     ← 비고 칸은 대부분 자기 기관 글
     보통 = 설명에서만 나왔고, 그 설명 글을 쓰는 기관이 하나뿐
     낮음 = 설명에서만 나왔고, 똑같은 설명 글을 다른 기관도 씀(뒤섞인 글일 가능성이 큼)
"""
import re

import pandas as pd

from hc.afterwork import dong_of
from hc.seoul import gu_of, is_open, load_rows

KINDS = ["한의원", "한방병원"]

# 증상 탭 → 찾을 단어(정규식). '침'은 '침상·아침·지침' 같은 말과 섞이지 않게 홀로 쓰인 경우만 센다.
SYMPTOMS = {
    "교통사고": r"교통사고|자동차\s*보험|자보",
    "통증·척추": r"통증|척추|디스크|추나|관절|허리|어깨|오십견|협착",
    "침·뜸·부항": r"약침|봉침|전침|매선|침술|침\s*치료|뜸|부항|(?<![가-힣])침(?![가-힣])",
    "다이어트": r"다이어트|비만|체중",
    "소아·성장": r"소아|어린이|성장",
    "여성·난임": r"난임|불임|산후|갱년기|생리통|여성",
    "피부": r"피부|아토피|여드름|건선|습진",
    "입원": r"입원",
}

# 비고 칸의 점심시간: '점심시간 13:00-14:00', '휴게시간 13:30~14:30', '점심시간 13-14시', '평일 13:00-14:00 휴게시간'
_T = r"(\d{1,2})(?::(\d{2}))?\s*시?"
LUNCH_AFTER = re.compile(r"(?:점심|휴게)[^\d\n]{0,15}" + _T + r"\s*[-~]\s*" + _T)
LUNCH_BEFORE = re.compile(r"(\d{1,2}):(\d{2})\s*[-~]\s*(\d{1,2}):(\d{2})\s*(?:점심|휴게)")
NO_LUNCH = re.compile(r"점심\s*시간\s*(?:없|따로\s*없)")


def lunch_of(etc) -> tuple[int, int] | None:
    """비고 글에서 (점심 시작 HHMM, 끝 HHMM). 없거나 '점심시간 없음'이면 None."""
    if not isinstance(etc, str) or NO_LUNCH.search(etc):
        return None
    m = LUNCH_AFTER.search(etc) or LUNCH_BEFORE.search(etc)
    if not m:
        return None
    h1, m1, h2, m2 = m.groups()
    start, end = int(h1) * 100 + int(m1 or 0), int(h2) * 100 + int(m2 or 0)
    return (start, end) if 1000 <= start < end <= 1600 else None   # 엉뚱한 숫자(진료시간 등)는 버림


def tags_of(text: str) -> list[str]:
    """글에 들어 있는 증상 탭 이름 목록."""
    return [name for name, pat in SYMPTOMS.items() if re.search(pat, text or "")]


def load_kmed() -> pd.DataFrame:
    """가장 최근 TbHospitalInfo 에서 한의원·한방병원만 골라 증상 태그·신뢰도·점심시간을 붙인다."""
    raw = load_rows("TbHospitalInfo").drop_duplicates("HPID")
    inf_all = raw["DUTYINF"].fillna("").str.strip()
    shared = inf_all.map(inf_all.value_counts())          # 같은 설명 글을 쓰는 기관 수(전체 병의원 기준)
    raw = raw.assign(설명공유=shared)
    k = raw[raw["DUTYDIVNAM"].isin(KINDS)].reset_index(drop=True)

    name, etc, inf = k["DUTYNAME"].fillna(""), k["DUTYETC"].fillna(""), k["DUTYINF"].fillna("").str.strip()
    out = pd.DataFrame({
        "이름": name, "종별": k["DUTYDIVNAM"], "구": k["DUTYADDR"].map(gu_of), "동": k["DUTYADDR"].map(dong_of),
        "주소": k["DUTYADDR"], "전화": k["DUTYTEL1"], "비고": etc, "설명": inf,
        "위도": pd.to_numeric(k["WGS84LAT"], errors="coerce"), "경도": pd.to_numeric(k["WGS84LON"], errors="coerce"),
    })
    for d in range(1, 9):
        out[f"S{d}"], out[f"C{d}"] = k[f"DUTYTIME{d}S"], k[f"DUTYTIME{d}C"]
    out["점심"] = etc.map(lunch_of)

    sure = [set(tags_of(a + " " + b)) for a, b in zip(name, etc)]          # 이름·비고 근거
    desc = [set(tags_of(c)) for c in inf]                                   # 설명 근거
    out["증상"] = [sorted(s | d) for s, d in zip(sure, desc)]
    out["신뢰"] = [
        {t: "높음" if t in s else ("보통" if n <= 1 else "낮음") for t in s | d}
        for s, d, n in zip(sure, desc, k["설명공유"])
    ]
    out["설명공유"] = k["설명공유"].where(inf != "", 0).astype(int)
    return out.dropna(subset=["위도", "경도"]).reset_index(drop=True)


def status_at(df: pd.DataFrame, day: int, hhmm: int) -> pd.Series:
    """'진료중' / '점심시간' / '닫힘'. 점심시간은 평일(월~금)에만 적용한다."""
    out = []
    for s, c, lunch in zip(df[f"S{day}"], df[f"C{day}"], df["점심"]):
        if not is_open(s, c, hhmm):
            out.append("닫힘")
        elif day <= 5 and lunch and lunch[0] <= hhmm < lunch[1]:
            out.append("점심시간")
        else:
            out.append("진료중")
    return pd.Series(out, index=df.index)


def pick(df: pd.DataFrame, symptom: str, min_trust: str = "낮음") -> pd.DataFrame:
    """증상 탭에 해당하고 신뢰도가 min_trust 이상인 한의원만. '근거신뢰' 칸을 붙여 돌려준다."""
    order = {"낮음": 0, "보통": 1, "높음": 2}
    trust = df["신뢰"].map(lambda t: t.get(symptom))
    keep = trust.notna() & trust.map(lambda t: order.get(t, -1) >= order[min_trust])
    return df[keep].assign(근거신뢰=trust[keep])
