import pandas as pd

from hc.care import grade_wide, meal_wide, staff_wide


def test_식대_두줄이_한줄로():
    meal = pd.DataFrame({
        "암호화요양기호": ["A", "A", "B", "B"],
        "유형코드명": ["영양사", "조리사", "영양사", "조리사"],
        "일반식 가산여부": ["Y", "N", "N", "N"],
        "산정인원수": ["2", "1", "0", "0"],
    })
    w = meal_wide(meal)
    assert len(w) == 2
    assert w.loc["A"].to_dict() == {"영양사_인원": 2, "영양사_가산": True, "조리사_인원": 1, "조리사_가산": False}
    assert not w.loc["B", "영양사_가산"]


def test_요양병원_등급은_간호인력_의사인력만():
    nurse = pd.DataFrame({
        "암호화요양기호": ["A", "A", "B"],
        "유형코드명": ["간호인력", "의사인력", "건강보험"],
        "간호등급": ["1", "3", "2"],
    })
    w = grade_wide(nurse)
    assert list(w.index) == ["A"]
    assert w.loc["A", "간호인력등급"] == 1 and w.loc["A", "의사인력등급"] == 3


def test_글자_등급은_빈칸():
    nurse = pd.DataFrame({"암호화요양기호": ["A"], "유형코드명": ["간호인력"], "간호등급": ["S"]})
    assert pd.isna(grade_wide(nurse).loc["A", "간호인력등급"])


def test_없는_인력은_0명():
    etc = pd.DataFrame({"암호화요양기호": ["A"], "기타인력코드명": ["약사"], "기타인력수": ["2"]})
    w = staff_wide(etc)
    assert w.loc["A"].to_dict() == {"약사": 2, "작업치료사": 0, "사회복지사": 0, "물리치료사": 0}
