"""지금 우리 동네 건강 알리미 — 실행: uv run streamlit run app/health_now.py"""
import json
import os
import urllib.request
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from hc.seoul import check_result, load_rows, tidy_places

API_HOST = os.environ.get("API_HOST", "http://openapi.seoul.go.kr:8088")


def seoul_key() -> str:
    for line in Path(".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("SEOUL_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError(".env에 SEOUL_KEY가 없습니다")


def get_json(path: str) -> dict:
    """서울 API를 불러 JSON으로 돌려준다. path 예: 'RealtimeCityAir/1/25/'"""
    url = f"{API_HOST}/{seoul_key()}/json/{path}"
    with urllib.request.urlopen(url, timeout=20) as r:
        text = r.read().decode("utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError:              # 오류는 JSON이 아니라 XML로 올 때가 있다
        return {"RESULT": text[:200]}


@st.cache_data(ttl=600)                      # 10분 동안은 다시 부르지 않음(호출 아끼기)
def live_air() -> pd.DataFrame:
    body = get_json("RealtimeCityAir/1/25/")
    check_result(body, "RealtimeCityAir")
    return pd.DataFrame(body["RealtimeCityAir"]["row"])


@st.cache_data
def places(service: str) -> pd.DataFrame:
    return load_rows(service)


st.set_page_config(page_title="우리 동네 건강 알리미", page_icon="🏥")
st.title("🏥 지금 우리 동네 건강 알리미")

now = datetime.now()
day = now.isoweekday()                      # 1=월 … 7=일
hhmm = now.hour * 100 + now.minute

pharm_raw = places("TbPharmacyOperateInfo")
gu_list = sorted(pharm_raw["DUTYADDR"].str.split().str[1].dropna().unique())
gu = st.selectbox("어느 구인가요?", gu_list, index=gu_list.index("영등포구") if "영등포구" in gu_list else 0)
st.caption(f"기준: {now:%Y-%m-%d %H:%M} · 출처: 서울 열린데이터광장(실시간 대기환경 · 약국 운영시간 · 병의원 정보)")

# ① 실시간 대기질 (지금 API를 부른다)
air = live_air()
mine = air[air["MSRSTN_NM"] == gu]
st.subheader("① 지금 공기")
if mine.empty:
    st.warning(f"{gu} 측정값이 지금 응답에 없습니다(점검 중일 수 있음).")
else:
    row = mine.iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("미세먼지 PM10", f"{row['PM']} ㎍/㎥" if pd.notna(row["PM"]) else "점검중")
    c2.metric("초미세먼지 PM2.5", f"{row['FPM']} ㎍/㎥" if pd.notna(row["FPM"]) else "점검중")
    c3.metric("통합대기등급", row["CAI_GRD"])

    # ② 지금 문 연 약국 (오늘 받아 둔 원본으로 계산)
st.subheader("② 지금 문 연 약국")
pharm = tidy_places(pharm_raw, day, hhmm)
open_now = pharm[(pharm["구"] == gu) & pharm["지금영업"]].dropna(subset=["위도", "경도"])
st.write(f"{gu} 약국 {int((pharm['구'] == gu).sum())}곳 중 **지금 영업 {len(open_now)}곳**")
if len(open_now):
    st.map(open_now.rename(columns={"위도": "lat", "경도": "lon"}), size=30)
    st.dataframe(open_now[["이름", "주소", "전화", "영업시간"]], hide_index=True)

    # ③ 응급실 운영 병원
st.subheader("③ 응급실 운영 병원")
hosp_raw = places("TbHospitalInfo")
er = hosp_raw[(hosp_raw["DUTYERYN"].astype(str) == "1") & (hosp_raw["DUTYADDR"].str.split().str[1] == gu)]
st.dataframe(er[["DUTYNAME", "DUTYDIVNAM", "DUTYADDR", "DUTYTEL1"]]
             .rename(columns={"DUTYNAME": "병원", "DUTYDIVNAM": "종별", "DUTYADDR": "주소", "DUTYTEL1": "전화"}),
             hide_index=True)
st.caption("⚠️ 등록된 운영시간 기준입니다. 방문 전 전화로 확인하세요. 응급 상황은 119.")

# ── 확장 A: 따릉이 ─────────────────────────────
@st.cache_data(ttl=300)
def live_bikes() -> pd.DataFrame:
    rows = []
    for start in range(1, 5001, 1000):                 # 1000건씩, 빈 쪽이 나오면 멈춤
        body = get_json(f"bikeList/{start}/{start + 999}/")
        if "rentBikeStatus" not in body:
            break
        rows += body["rentBikeStatus"]["row"]
    df = pd.DataFrame(rows)
    df["lat"] = pd.to_numeric(df["stationLatitude"])
    df["lon"] = pd.to_numeric(df["stationLongitude"])
    df["자전거"] = pd.to_numeric(df["parkingBikeTotCnt"])
    return df

st.subheader("④ 약국 근처 따릉이")
if len(open_now):
    target = st.selectbox("어느 약국 근처?", open_now["이름"])
    p = open_now[open_now["이름"] == target].iloc[0]
    bikes = live_bikes()
    bikes["거리m"] = (((bikes["lat"] - p["위도"]) * 111000) ** 2 + ((bikes["lon"] - p["경도"]) * 88000) ** 2) ** 0.5
    near = bikes.nsmallest(5, "거리m")[["stationName", "자전거", "거리m"]].round({"거리m": 0})
    st.dataframe(near, hide_index=True)

# ── 확장 B: 혼잡도 ─────────────────────────────
import urllib.parse
st.subheader("⑤ 가볼 곳 혼잡도")
place = st.text_input("장소 이름(서울 주요 장소 120곳 중)", "여의도")
city = get_json(f"citydata/1/5/{urllib.parse.quote(place)}")
if "CITYDATA" in city:
    live = city["CITYDATA"]["LIVE_PPLTN_STTS"][0]
    st.metric(f"{live['AREA_NM']} 지금", live["AREA_CONGEST_LVL"], f"{live['AREA_PPLTN_MIN']}~{live['AREA_PPLTN_MAX']}명", delta_color="off")
    fc = pd.DataFrame(live["FCST_PPLTN"])
    fc["예상인구"] = pd.to_numeric(fc["FCST_PPLTN_MAX"])
    st.line_chart(fc, x="FCST_TIME", y="예상인구")
else:
    st.warning(f"장소를 찾지 못했습니다: {city.get('RESULT')}")


# ══════════════════════════════════════════════════════════════════════
# [추가] ⑥ 퇴근 후 진료 사막 지도 — days/day11/service.md 에 적은 서비스 기능
#   - 누구를 위한: 평일 19시 넘어 퇴근하는 직장인
#   - 핵심 숫자: 내 근처에서 가장 취약한 동네의 "퇴근 후 문 연 병의원 수 / 전체 병의원 수"
#   - 확장: 퇴근 후 약국(TbPharmacyOperateInfo) · 대기질 나쁜 날 안내(RealtimeCityAir)
#   계산 함수는 src/hc/afterwork.py 에 있다(테스트: tests/test_afterwork.py).
# ══════════════════════════════════════════════════════════════════════
import pydeck as pdk                                                     # [추가] 동네 취약도 지도
from hc.afterwork import DEFAULT_KINDS, dong_table, haversine_km, load_hospitals, mark_open
from hc.afterwork import near as near_dongs                              # [추가] ④의 변수 near 와 이름이 겹치지 않게
from hc.seoul import DAY_NAMES


@st.cache_data
def hospitals_tidy() -> pd.DataFrame:                                    # [추가] 병의원 원본 → 구·동·좌표·요일별 시간 표
    return load_hospitals()


st.divider()
st.subheader("⑥ 퇴근 후 진료 사막 지도")
st.caption("퇴근 후 도착 시각에 문 연 병의원이 내 근처에서 가장 없는 동네를 찾습니다. (위에서 고른 구 기준)")

# [추가] 조건: 요일(평일이면 오늘) · 도착 시각 · 내 동 · 반경
hosp_t = hospitals_tidy()
hosp_t = hosp_t[hosp_t["종별"].isin(DEFAULT_KINDS)].reset_index(drop=True)   # 의원·병원·종합병원·보건소만
a1, a2, a3, a4 = st.columns(4)
aw_day = a1.selectbox("요일", range(1, 9), index=day - 1 if day <= 5 else 0, format_func=DAY_NAMES.get, key="aw_day")
aw_time = a2.time_input("퇴근 후 도착", value=datetime.strptime("19:30", "%H:%M").time(), step=1800, key="aw_time")
aw_hhmm = aw_time.hour * 100 + aw_time.minute
dong_list = sorted(hosp_t.loc[hosp_t["구"] == gu, "동"].dropna().unique())
my_dong = a3.selectbox("내 동", dong_list, key="aw_dong")
radius = a4.slider("반경(km)", 1.0, 10.0, 3.0, 0.5, key="aw_radius")

# [추가] 동네별 집계: 병의원 수 · 퇴근 후 진료 수 · 가장 가까운 퇴근 후 진료(km) · 취약점수(0~100)
aw_open = mark_open(hosp_t, aw_day, aw_hhmm)
dongs = dong_table(hosp_t, aw_open)
me = dongs[(dongs["구"] == gu) & (dongs["동"] == my_dong)].iloc[0]
around = near_dongs(dongs, me["위도"], me["경도"], radius)              # 반경 안 동네, 취약한 순
worst = around.iloc[0]

# [추가] 핵심 숫자(service.md 의 "화면에서 바로 보여 줄 숫자 1개")
m1, m2, m3 = st.columns(3)
m1.metric("근처에서 가장 취약한 동네", f"{worst['구']} {worst['동']}",
          f"퇴근 후 진료 {worst['퇴근후진료']} / {worst['병의원']}곳", delta_color="off")
m2.metric(f"내 동네({my_dong}) 퇴근 후 진료", f"{me['퇴근후진료']} / {me['병의원']}곳",
          f"가장 가까운 진료 {me['최근접진료_km']}km", delta_color="off")
m3.metric("반경 안 '사막'(0곳) 동네", f"{int((around['퇴근후진료'] == 0).sum())} / {len(around)}개")

# [추가] 지도: 동네 원(빨갈수록 취약) + 퇴근 후 문 연 병의원(파란 점)
mp = around.assign(r=(around["취약점수"] * 2.55).astype(int),
                   g=((255 - around["취약점수"] * 2.55) // 2).astype(int),
                   툴팁=around["구"] + " " + around["동"] + "<br>퇴근 후 진료 " + around["퇴근후진료"].astype(str)
                   + " / " + around["병의원"].astype(str) + "곳<br>취약점수 " + around["취약점수"].astype(str))
aw_clinics = hosp_t[aw_open.to_numpy()]
aw_clinics = aw_clinics[haversine_km(me["위도"], me["경도"], aw_clinics["위도"], aw_clinics["경도"]) <= radius]
aw_clinics = aw_clinics.assign(툴팁=aw_clinics["이름"] + "<br>" + aw_clinics["종별"])
st.pydeck_chart(pdk.Deck(
    layers=[
        pdk.Layer("ScatterplotLayer", mp, get_position=["경도", "위도"], get_radius=250,
                  get_fill_color="[r, g, 60, 150]", pickable=True),
        pdk.Layer("ScatterplotLayer", aw_clinics, get_position=["경도", "위도"], get_radius=25,
                  get_fill_color=[30, 110, 220, 200], pickable=True),
    ],
    map_provider="carto", map_style="light", tooltip={"html": "{툴팁}"},
    initial_view_state=pdk.ViewState(latitude=me["위도"], longitude=me["경도"], zoom=12.5),
))

# [추가] 취약 동네 순위 표
st.dataframe(around[["구", "동", "취약점수", "퇴근후진료", "병의원", "최근접진료_km", "거리_km"]].head(10),
             hide_index=True)

# [추가] 확장 1: 같은 시각에 문 연 약국 — 내 동네 중심 1km 안
aw_pharm = tidy_places(pharm_raw, aw_day, aw_hhmm).dropna(subset=["위도", "경도"])
aw_pharm = aw_pharm[aw_pharm["지금영업"]]
pharm_1km = int((haversine_km(me["위도"], me["경도"], aw_pharm["위도"], aw_pharm["경도"]) <= 1).sum())
st.write(f"💊 {DAY_NAMES[aw_day]} {aw_time:%H:%M} 기준, {my_dong} 1km 안에 문 연 약국 **{pharm_1km}곳**")

# [추가] 확장 2: 대기질이 나쁜 날엔 호흡기 진료 수요가 늘어난다는 안내(① 실시간 대기질 재사용)
if not mine.empty and str(mine.iloc[0]["CAI_GRD"]) in ("나쁨", "매우나쁨"):
    st.warning(f"오늘 {gu} 대기질이 '{mine.iloc[0]['CAI_GRD']}'입니다. 퇴근 후 호흡기 진료가 붐빌 수 있어요.")

st.caption("⚠️ [추가] 한계: 등록 진료시간 기준(임시 휴진·점심시간·접수 마감 미반영) · 동네 = 주소 괄호 속 법정동 · 거리는 직선거리")
