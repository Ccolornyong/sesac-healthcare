"""퇴근 후 진료 사막 지도 — 내 근처에서 퇴근 후 갈 병원이 가장 없는 동네를 보여 준다.

실행: uv run streamlit run app/afterwork_app.py
"""
from datetime import datetime

import pandas as pd
import pydeck as pdk
import streamlit as st

from hc.afterwork import DEFAULT_KINDS, dong_table, haversine_km, load_hospitals, mark_open, near
from hc.seoul import DAY_NAMES

st.set_page_config(page_title="퇴근 후 진료 사막 지도", page_icon="🌆", layout="wide")


@st.cache_data
def hospitals() -> pd.DataFrame:
    return load_hospitals()


hosp = hospitals()

# ── 조건 ─────────────────────────────────────────────
with st.sidebar:
    st.header("조건")
    today = datetime.now().isoweekday()
    day = st.selectbox("요일", range(1, 9), index=today - 1 if today <= 5 else 0, format_func=DAY_NAMES.get)
    t = st.time_input("퇴근 후 도착 시각", value=datetime.strptime("19:30", "%H:%M").time(), step=1800)
    hhmm = t.hour * 100 + t.minute
    kinds = st.multiselect("병의원 종류", sorted(hosp["종별"].dropna().unique()), default=DEFAULT_KINDS)
    st.divider()
    st.header("내 위치")
    gus = sorted(hosp["구"].dropna().unique())
    my_gu = st.selectbox("구", gus, index=gus.index("영등포구") if "영등포구" in gus else 0)
    dongs = sorted(hosp.loc[hosp["구"] == my_gu, "동"].dropna().unique())
    my_dong = st.selectbox("동", dongs)
    radius = st.slider("반경 (km)", 1.0, 10.0, 3.0, 0.5)

sel = hosp[hosp["종별"].isin(kinds)].reset_index(drop=True)
if sel.empty:
    st.warning("병의원 종류를 하나 이상 고르세요.")
    st.stop()

open_now = mark_open(sel, day, hhmm)
table = dong_table(sel, open_now)
me = table[(table["구"] == my_gu) & (table["동"] == my_dong)]
if me.empty:
    st.warning(f"{my_gu} {my_dong} 에는 고른 종류의 병의원이 없습니다. 종류를 넓혀 보세요.")
    st.stop()
me = me.iloc[0]
around = near(table, me["위도"], me["경도"], radius)
worst = around.iloc[0]

# ── 머리 숫자 ──────────────────────────────────────────
label = f"{DAY_NAMES[day]} {t.strftime('%H:%M')}"
st.title("🌆 퇴근 후 진료 사막 지도")
st.caption(f"기준: {label} 에 문 연 {', '.join(kinds)} · 내 위치 {my_gu} {my_dong} 반경 {radius:g}km")

c1, c2, c3, c4 = st.columns(4)
c1.metric("근처에서 가장 취약한 동네", f"{worst['동']}", f"{worst['구']} · 취약점수 {worst['취약점수']}", delta_color="off")
c2.metric("그 동네 퇴근 후 진료", f"{worst['퇴근후진료']} / {worst['병의원']}곳",
          f"가장 가까운 진료 {worst['최근접진료_km']}km", delta_color="off")
c3.metric(f"내 동네({my_dong}) 퇴근 후 진료", f"{me['퇴근후진료']} / {me['병의원']}곳",
          f"{me['퇴근후비율']:.0%}", delta_color="off")
zero = int((around["퇴근후진료"] == 0).sum())
c4.metric("반경 안 '사막'(0곳) 동네", f"{zero} / {len(around)}개")

# ── 지도 ──────────────────────────────────────────────
left, right = st.columns([3, 2])
with left:
    st.subheader("동네 취약도 지도")
    m = around.copy()
    m["r"] = (m["취약점수"] * 2.55).astype(int)          # 취약할수록 빨강
    m["g"] = (255 - m["취약점수"] * 2.55).astype(int) // 2
    m["반지름"] = 120 + m["병의원"].clip(upper=200) * 3
    m["툴팁"] = (m["구"] + " " + m["동"] + "<br>퇴근 후 진료 " + m["퇴근후진료"].astype(str) + " / "
               + m["병의원"].astype(str) + "곳<br>가장 가까운 진료 " + m["최근접진료_km"].astype(str)
               + "km<br>취약점수 " + m["취약점수"].astype(str))
    opened = sel[open_now.to_numpy()]
    opened = opened[haversine_km(me["위도"], me["경도"], opened["위도"], opened["경도"]) <= radius]
    opened = opened.assign(툴팁=opened["이름"] + "<br>" + opened["종별"] + " · " + opened["전화"].fillna(""))
    layers = [
        pdk.Layer("ScatterplotLayer", m, get_position=["경도", "위도"], get_radius="반지름",
                  get_fill_color="[r, g, 60, 150]", pickable=True),
        pdk.Layer("ScatterplotLayer", opened, get_position=["경도", "위도"], get_radius=25,
                  get_fill_color=[30, 110, 220, 200], pickable=True),
        pdk.Layer("ScatterplotLayer", pd.DataFrame([me]), get_position=["경도", "위도"], get_radius=90,
                  get_fill_color=[0, 0, 0, 0], get_line_color=[20, 20, 20], line_width_min_pixels=3, stroked=True),
    ]
    st.pydeck_chart(pdk.Deck(
        layers=layers, map_provider="carto", map_style="light",
        initial_view_state=pdk.ViewState(latitude=me["위도"], longitude=me["경도"], zoom=12.5),
        tooltip={"html": "{툴팁}"},
    ))
    st.caption("큰 원 = 동네(빨갈수록 취약, 클수록 병의원 많음) · 파란 점 = 지금 문 연 병의원 · 검은 테두리 = 내 동네")

with right:
    st.subheader("근처 취약 동네 순위")
    st.dataframe(
        around[["구", "동", "취약점수", "퇴근후진료", "병의원", "퇴근후비율", "최근접진료_km", "거리_km"]].head(15),
        hide_index=True, width="stretch",
        column_config={"퇴근후비율": st.column_config.ProgressColumn("퇴근후비율", format="percent", min_value=0, max_value=1)},
    )
    st.subheader(f"{my_dong}에서 가장 가까운 퇴근 후 진료")
    if opened.empty:
        st.info("반경 안에 문 연 곳이 없습니다.")
    else:
        dist = haversine_km(me["위도"], me["경도"], opened["위도"], opened["경도"]).round(2)
        hours = opened[f"S{day}"].astype(str) + "~" + opened[f"C{day}"].astype(str)
        st.dataframe(opened.assign(거리_km=dist, 영업시간=hours).sort_values("거리_km")
                     [["이름", "종별", "영업시간", "거리_km", "전화"]].head(10), hide_index=True, width="stretch")

st.caption("한계: 서울시 TbHospitalInfo 등록 시간 기준(실제 휴진·점심시간 미반영) · 동네 = 주소 괄호 속 법정동, "
           "병의원이 하나도 없는 동네는 표에 안 나옴 · 거리는 직선거리")
