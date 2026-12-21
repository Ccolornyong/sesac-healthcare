import pandas as pd

from hc.afterwork import dong_of, dong_table, haversine_km, mark_open, near


def test_dong_of():
    assert dong_of("서울특별시 금천구 벚꽃로 286, 111호 (가산동)") == "가산동"
    assert dong_of("서울특별시 강남구 도산대로 118 (논현동, 신사빌딩 2층)") == "논현동"
    assert dong_of("서울특별시 종로구 삼일대로 443") is None
    assert dong_of(None) is None


def test_haversine_one_degree_latitude():
    assert abs(haversine_km(37.0, 127.0, 38.0, 127.0) - 111.2) < 0.5


def _hosp():
    row = lambda name, gu, dong, lat, close: {
        "이름": name, "종별": "의원", "구": gu, "동": dong, "위도": lat, "경도": 127.0,
        **{f"S{d}": "0900" for d in range(1, 9)}, **{f"C{d}": close for d in range(1, 9)},
    }
    return pd.DataFrame([
        row("A", "가구", "밝은동", 37.50, "2100"),   # 19:30 진료
        row("B", "가구", "밝은동", 37.50, "1800"),
        row("C", "나구", "사막동", 37.55, "1800"),   # 사막동: 퇴근 후 0곳, 약 5.6km 떨어짐
    ])


def test_dong_table_ranks_desert_first():
    h = _hosp()
    t = dong_table(h, mark_open(h, 1, 1930))
    assert list(t["동"]) == ["사막동", "밝은동"]
    desert = t.iloc[0]
    assert desert["퇴근후진료"] == 0 and desert["병의원"] == 1
    assert 5.0 < desert["최근접진료_km"] < 6.0
    assert t.iloc[1]["퇴근후비율"] == 0.5


def test_near_filters_by_radius():
    h = _hosp()
    t = dong_table(h, mark_open(h, 1, 1930))
    assert list(near(t, 37.50, 127.0, 1.0)["동"]) == ["밝은동"]
    assert len(near(t, 37.50, 127.0, 10.0)) == 2
