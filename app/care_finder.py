"""나에게 맞는 요양병원 찾기 — 실행: uv run streamlit run app/care_finder.py
데이터 만들기(먼저 한 번): uv run python -m hc.care
"""
import pandas as pd
import streamlit as st

st.set_page_config(page_title="나에게 맞는 요양병원 찾기", page_icon="🏥", layout="wide")
st.title("🏥 안성 맞춤 요양병원 찾기")
st.caption("출처: 건강보험심사평가원 「전국 병의원 및 약국 현황」(공공데이터포털, 2026-09-30 기준) — "
           "식대가산·간호등급·기타인력 · 병원이 신고한 정보이므로 상담 전 전화로 확인하세요")


@st.cache_data
def load() -> pd.DataFrame:
    return pd.read_csv("exports/day12/care.csv", dtype={"간호인력등급": "Int64", "의사인력등급": "Int64"})


care = load()

# 사용자가 고를 수 있는 조건: 이름 → (설명, 조건을 만족하는지 계산하는 식)
CRITERIA = {
    "영양사 식대가산": ("영양사를 기준 이상 두어 식대 가산을 받음", lambda d: d["영양사_가산"]),
    "조리사 식대가산": ("조리사를 기준 이상 두어 식대 가산을 받음", lambda d: d["조리사_가산"]),
    "약사 있음": ("병원 안에 약사가 있음 (약 관리)", lambda d: d["약사"] > 0),
    "작업치료사 있음": ("일상생활 재활(옷 입기·식사 등)을 돕는 작업치료사가 있음", lambda d: d["작업치료사"] > 0),
    "사회복지사 있음": ("퇴원·복지제도 상담을 돕는 사회복지사가 있음", lambda d: d["사회복지사"] > 0),
    "간호인력 1등급": ("간호 인력 등급이 가장 좋은 1등급", lambda d: d["간호인력등급"].eq(1).fillna(False)),
    "의사인력 1등급": ("의사 인력 등급이 가장 좋은 1등급", lambda d: d["의사인력등급"].eq(1).fillna(False)),
}

# ── 1. 지역 ────────────────────────────────────────────────
c1, c2 = st.columns(2)
sido_list = sorted(care["시도"].dropna().unique())
sido = c1.selectbox("시도", sido_list, index=sido_list.index("서울") if "서울" in sido_list else 0)
gu_list = ["전체"] + sorted(care.loc[care["시도"] == sido, "구"].dropna().unique())
gu = c2.selectbox("시군구", gu_list)

area = care[care["시도"] == sido]
if gu != "전체":
    area = area[area["구"] == gu]

# ── 2. 중요하게 보는 조건 ──────────────────────────────────
picked = st.multiselect("중요하게 보는 것 (고른 조건을 많이 만족할수록 위에 나옵니다)", list(CRITERIA),
                        default=["영양사 식대가산", "조리사 식대가산", "약사 있음"],
                        help="\n".join(f"- **{k}**: {v[0]}" for k, v in CRITERIA.items()))
only_all = st.toggle("고른 조건을 모두 만족하는 곳만 보기")

view = area.copy()
for name in picked:
    view[name] = CRITERIA[name][1](view).astype(bool)
view["맞춤"] = view[picked].sum(axis=1) if picked else 0
if only_all and picked:
    view = view[view["맞춤"] == len(picked)]
view = view.sort_values(["맞춤", "의사수"], ascending=False)

# ── 3. 요약 숫자 ───────────────────────────────────────────
where = sido if gu == "전체" else f"{sido} {gu}"
m1, m2, m3 = st.columns(3)
m1.metric(f"{where} 요양병원", f"{len(area):,}곳")
full = int((view["맞춤"] == len(picked)).sum()) if picked else len(view)
m2.metric("고른 조건 모두 만족", f"{full:,}곳")
both = area["영양사_가산"] & area["조리사_가산"]
m3.metric("영양사·조리사 모두 식대가산", f"{both.mean():.0%}" if len(area) else "-",
          help="이 지역 요양병원 중 비율")

# ── 4. 지도 + 목록 ─────────────────────────────────────────
pts = view.dropna(subset=["위도", "경도"]).rename(columns={"위도": "lat", "경도": "lon"})
if len(pts):
    st.map(pts, size=40)
else:
    st.info("조건에 맞는 요양병원이 없습니다. 조건을 줄이거나 지역을 넓혀 보세요.")


def meal_text(n: int, ok: bool) -> str:
    return f"{'✅' if ok else '—'} {n}명"


table = pd.DataFrame({
    "이름": view["이름"], "시군구": view["구"],
    "맞춤": view["맞춤"],
    "영양사": [meal_text(n, ok) for n, ok in zip(view["영양사_인원"], view["영양사_가산"])],
    "조리사": [meal_text(n, ok) for n, ok in zip(view["조리사_인원"], view["조리사_가산"])],
    "간호등급": view["간호인력등급"], "의사등급": view["의사인력등급"],
    "의사": view["의사수"], "약사": view["약사"], "작업치료사": view["작업치료사"],
    "사회복지사": view["사회복지사"], "물리치료사": view["물리치료사"],
    "전화": view["전화"], "주소": view["주소"],
})
st.dataframe(
    table, hide_index=True, width="stretch",
    column_config={
        "맞춤": st.column_config.ProgressColumn(
            f"맞춤 (/{len(picked)})", min_value=0, max_value=max(len(picked), 1), format="%d"),
        "영양사": st.column_config.TextColumn(help="✅ = 식대 가산 받음, 숫자 = 인정 인원"),
        "조리사": st.column_config.TextColumn(help="✅ = 식대 가산 받음, 숫자 = 인정 인원"),
        "간호등급": st.column_config.NumberColumn(help="1등급이 가장 좋음. 빈칸 = 등급 정보 없음"),
        "의사등급": st.column_config.NumberColumn(help="1등급이 가장 좋음. 빈칸 = 등급 정보 없음"),
    },
)

# ── 5. 읽는 법 ─────────────────────────────────────────────
with st.expander("이 정보 읽는 법"):
    st.markdown("""
- **식대 가산**: 입원 환자 식사비는 기본 금액에, 영양사·조리사를 기준 이상 둔 병원만 받는 추가 금액이 붙습니다.
  가산을 받는다 = 식사 담당 전문 인력을 갖췄다고 인정받았다는 뜻입니다. 음식 맛을 직접 보여 주지는 않습니다.
  데이터에서는 가산을 받는 곳 대부분이 2명 이상, 받지 않는 곳은 0~1명이었습니다.
- **간호·의사 인력 등급**: 요양병원은 환자 수 대비 인력으로 등급을 받습니다. 전국 요양병원의 90% 이상이 1등급이라
  **1등급이 아닌 곳**을 눈여겨보는 용도로 쓰세요.
- **기타 인력**: 물리치료사는 거의 모든 요양병원에 있지만, 약사(약 52%)·작업치료사(약 37%)는 병원마다 다릅니다.
- **빈칸·0**: 병원이 신고하지 않은 정보일 수 있습니다. 숫자가 없다고 꼭 없는 것은 아니니 전화로 확인하세요.
- **노인요양원(요양시설)**은 이 데이터에 없습니다. 요양원은 국민건강보험공단 장기요양기관 정보에서 찾을 수 있습니다.
""")
