import pandas as pd

from hc.kmed import lunch_of, pick, status_at, tags_of


def test_lunch_of_formats():
    assert lunch_of("평일 점심시간 13:00-14:00") == (1300, 1400)
    assert lunch_of("휴게시간 13:30~14:30(토요일 제외)") == (1330, 1430)
    assert lunch_of("점심시간 13-14시") == (1300, 1400)
    assert lunch_of("평일 13:00-14:00 휴게시간") == (1300, 1400)
    assert lunch_of("토요일은 점심시간 없습니다.") is None
    assert lunch_of("점심시간 따로 없음") is None
    assert lunch_of(None) is None


def test_tags_of():
    assert tags_of("교통사고 자동차보험 진료") == ["교통사고"]
    assert "침·뜸·부항" in tags_of("약침, 뜸 치료")
    assert "침·뜸·부항" not in tags_of("아침 9시 진료, 입원 침상 20개")   # 아침·침상은 침이 아님
    assert "입원" in tags_of("아침 9시 진료, 입원 침상 20개")


def _df():
    base = {**{f"S{d}": "0900" for d in range(1, 9)}, **{f"C{d}": "1900" for d in range(1, 9)}}
    return pd.DataFrame([
        {"이름": "가", "점심": (1300, 1400), "신뢰": {"교통사고": "높음"}, **base},
        {"이름": "나", "점심": None, "신뢰": {"교통사고": "낮음", "피부": "낮음"}, **base},
    ])


def test_status_lunch_only_weekdays():
    df = _df()
    assert list(status_at(df, 1, 1330)) == ["점심시간", "진료중"]   # 월요일
    assert list(status_at(df, 6, 1330)) == ["진료중", "진료중"]     # 토요일엔 점심 미적용
    assert list(status_at(df, 1, 2000)) == ["닫힘", "닫힘"]


def test_pick_by_trust():
    df = _df()
    assert list(pick(df, "교통사고")["이름"]) == ["가", "나"]
    assert list(pick(df, "교통사고", "높음")["이름"]) == ["가"]
    assert pick(df, "피부", "보통").empty
