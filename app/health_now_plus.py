"""증상별 한의원 지도 — 실행: uv run streamlit run app/health_now_plus.py

서비스 설명: days/day11/service_plus.md · 계산 함수: src/hc/kmed.py
"""
from datetime import datetime

import pandas as pd
import pydeck as pdk
import streamlit as st

from hc.kmed import SYMPTOMS, load_kmed, pick, status_at
from hc.seoul import DAY_NAMES

st.set_page_config(page_title="증상별 한의원 지도", page_icon="🌿", layout="wide")


@st.cache_data
def kmed() -> pd.DataFrame:                      # 한의원·한방병원 + 증상 태그·신뢰도·점심시간
    return load_kmed()


k = kmed()
st.title("🌿 증상별 한의원 지도")
st.warning(
    "**데이터 주의** · 증상은 병원 이름·비고·설명 글에서 단어를 찾아 붙였습니다. "
    "서울시 병의원 데이터의 **설명 칸은 기관끼리 뒤섞여 있어**(다른 병원 소개 글이 들어 있는 경우가 많음) "
    "신뢰도 '낮음'은 틀릴 가능성이 큽니다. 방문 전 꼭 전화로 확인하세요."
)

# ── 조건 ─────────────────────────────────────────────
now = datetime.now()
with st.sidebar:
    st.header("조건")
    symptom = st.radio("증상", list(SYMPTOMS))
    gus = sorted(k["구"].dropna().unique())
    gu = st.selectbox("구", gus, index=gus.index("영등포구") if "영등포구" in gus else 0)
    day = st.selectbox("요일", range(1, 9), index=now.isoweekday() - 1, format_func=DAY_NAMES.get)
    t = st.time_input("시각", value=now.time().replace(second=0, microsecond=0), step=1800)
    hhmm = t.hour * 100 + t.minute
    min_trust = st.select_slider("신뢰도 최소", ["낮음", "보통", "높음"], value="낮음",
                                 help="높음 = 이름·비고에 나옴 · 보통 = 그 기관만 쓰는 설명에 나옴 · 낮음 = 여러 기관이 같이 쓰는 설명에만 나옴")
    only_open = st.toggle("지금 진료 중만", value=False)

k = k.assign(상태=status_at(k, day, hhmm))
hits = pick(k, symptom, min_trust)                # 서울 전체에서 이 증상
mine = hits[hits["구"] == gu]
if only_open:
    mine = mine[mine["상태"] == "진료중"]

# ── 머리 숫자 ──────────────────────────────────────────
st.caption(f"기준: {DAY_NAMES[day]} {t:%H:%M} · 증상 '{symptom}' · 신뢰도 '{min_trust}' 이상 · 대상 한의원·한방병원 {len(k):,}곳")
c1, c2, c3, c4 = st.columns(4)
c1.metric(f"서울 '{symptom}' 한의원", f"{len(hits):,}곳",
          f"신뢰 높음 {int((hits['근거신뢰'] == '높음').sum())}곳", delta_color="off")
c2.metric(f"{gu}", f"{int((hits['구'] == gu).sum())}곳")
in_gu = hits[hits["구"] == gu]
c3.metric("지금 진료 중", f"{int((in_gu['상태'] == '진료중').sum())}곳")
c4.metric("점심시간이라 쉬는 중", f"{int((in_gu['상태'] == '점심시간').sum())}곳",
          "비고의 점심시간 반영", delta_color="off")

# ── 지도 + 구별 분포 ────────────────────────────────────
left, right = st.columns([3, 2])
with left:
    st.subheader(f"{gu} '{symptom}' 한의원 지도")
    if mine.empty:
        st.info("조건에 맞는 한의원이 없습니다. 신뢰도를 낮추거나 '지금 진료 중만'을 꺼 보세요.")
    else:
        colors = {"진료중": [30, 150, 80, 210], "점심시간": [240, 160, 30, 210], "닫힘": [150, 150, 150, 160]}
        m = mine.assign(
            색=mine["상태"].map(colors),
            툴팁=mine["이름"] + "<br>" + mine["상태"] + " · 근거 신뢰 " + mine["근거신뢰"] + "<br>" + mine["전화"].fillna(""),
        )
        st.pydeck_chart(pdk.Deck(
            layers=[pdk.Layer("ScatterplotLayer", m, get_position=["경도", "위도"], get_radius=60,
                              get_fill_color="색", pickable=True)],
            map_provider="carto", map_style="light", tooltip={"html": "{툴팁}"},
            initial_view_state=pdk.ViewState(latitude=m["위도"].mean(), longitude=m["경도"].mean(), zoom=13),
        ))
        st.caption("🟢 진료 중 · 🟠 점심시간 · ⚪ 닫힘")

with right:
    st.subheader(f"구별 '{symptom}' 한의원 수")
    by_gu = (hits.groupby("구").size().rename("한의원").reset_index()
             .assign(구분=lambda x: x["구"].eq(gu).map({True: "내 구", False: "다른 구"})))
    st.bar_chart(by_gu.sort_values("한의원", ascending=False), x="구", y="한의원", color="구분", horizontal=True,
                 height=520)

# ── 목록 ──────────────────────────────────────────────
st.subheader("목록")
hours = mine[f"S{day}"].astype(str) + "~" + mine[f"C{day}"].astype(str)
lunch = mine["점심"].map(lambda x: f"{x[0]:04d}~{x[1]:04d}" if x else "")
order = {"진료중": 0, "점심시간": 1, "닫힘": 2}
table = mine.assign(영업시간=hours, 점심=lunch, 다른증상=mine["증상"].map(", ".join),
                    _o=mine["상태"].map(order), _t=mine["근거신뢰"].map({"높음": 0, "보통": 1, "낮음": 2}))
st.dataframe(
    table.sort_values(["_o", "_t", "이름"])[["이름", "종별", "상태", "근거신뢰", "영업시간", "점심", "전화", "동", "다른증상", "설명공유"]],
    hide_index=True, width="stretch",
    column_config={"설명공유": st.column_config.NumberColumn("같은 설명 쓰는 기관 수", help="2 이상이면 설명 글이 뒤섞였을 가능성이 큼")},
)

with st.expander("한계"):
    st.markdown(
        "- 증상 정보는 기관이 직접 쓴 글에서 단어를 찾은 것이라 진료 과목 공식 정보가 아닙니다.\n"
        "- 설명(DUTYINF) 칸은 기관끼리 뒤섞여 있어, 신뢰 '낮음'은 다른 병원의 소개일 수 있습니다.\n"
        "- 점심시간은 비고 칸에 적힌 곳(약 75%)만, 평일에만 반영합니다. 임시 휴진은 알 수 없습니다.\n"
        "- 일요일·공휴일 시간이 모든 기관에 채워져 있어 휴무일을 구분할 수 없습니다."
    )
