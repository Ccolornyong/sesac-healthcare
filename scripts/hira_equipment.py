"""시도별·시군구별 의료장비 보유대수 막대그래프 (심평원 의료장비정보 + 병원정보 CSV).

장비가 12종이라 한 그래프에 12색을 쓰지 않고, 장비마다 칸을 나눠 그린다(small multiples).
각 칸은 그 장비의 대수만 보므로 x축 눈금이 칸마다 다르다.

사용법:
    uv run python scripts/hira_equipment.py                # 시도별
    uv run python scripts/hira_equipment.py --sido 서울     # + 서울 구별

출력:  exports/hira/equip_sido.png, equip_sido.csv
       exports/hira/equip_sigungu_<시도>.png, .csv   (--sido 를 줬을 때)
"""

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/tmp/unzip"
HOSP_CSV = RAW / "1.병원정보서비스(2026.9.).csv"
EQUIP_CSV = RAW / "7.의료기관별상세정보서비스_05_의료장비정보(2026.9.).csv"
OUT_DIR = ROOT / "exports/hira"

BAR = "#257de0"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e5e5e5"

plt.rcParams.update({
    "font.family": "Malgun Gothic",
    "axes.unicode_minus": False,
    "text.color": TEXT,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT,
})


def load() -> pd.DataFrame:
    """장비 목록에 병원의 시도·시군구를 붙인다 (열쇠: 암호화요양기호)."""
    equip = pd.read_csv(EQUIP_CSV, encoding="cp949")
    hosp = pd.read_csv(HOSP_CSV, encoding="cp949",
                       usecols=["암호화요양기호", "시도코드명", "시군구코드명"])
    df = equip.merge(hosp, on="암호화요양기호", how="left", validate="many_to_one")
    missing = df["시도코드명"].isna().sum()
    if missing:
        print(f"경고: 병원정보에 없는 장비 {missing}건은 제외")
        df = df.dropna(subset=["시도코드명"])
    return df


def pivot(df: pd.DataFrame, region: str) -> pd.DataFrame:
    """행=지역, 열=장비, 값=보유대수 합계. 열은 전국 대수가 많은 장비부터."""
    table = df.pivot_table(index=region, columns="장비코드명", values="장비대수",
                           aggfunc="sum", fill_value=0)
    table = table[table.sum().sort_values(ascending=False).index]
    # 행은 장비 총대수가 많은 지역부터 — 모든 칸이 같은 순서를 써야 칸끼리 비교된다
    return table.loc[table.sum(axis=1).sort_values(ascending=False).index]


def small_multiples(table: pd.DataFrame, title: str, out: Path, ncols: int = 4) -> None:
    n = len(table.columns)
    nrows = math.ceil(n / ncols)
    row_h = 0.2 * len(table) + 0.9
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.2 * ncols, row_h * nrows + 1),
                             dpi=150, sharey=True)
    labels = table.index[::-1]  # 가로 막대: 위가 1등

    for ax, equip in zip(axes.flat, table.columns):
        values = table[equip].loc[labels]
        ax.barh(labels, values, height=0.7, color=BAR)
        total = int(values.sum())
        ax.set_title(f"{equip}\n전국 {total:,}대" if "시도" in title else f"{equip}\n합계 {total:,}대",
                     loc="left", fontsize=9.5, fontweight="bold")
        vmax = max(values.max(), 1)
        ax.set_xlim(0, vmax * 1.25)
        # 숫자는 그 칸의 1등에만 — 나머지는 격자선으로 읽는다
        top = values.idxmax()
        if values[top] > 0:
            ax.text(values[top] + vmax * 0.02, list(labels).index(top), f"{int(values[top]):,}",
                    va="center", fontsize=7, color=TEXT_2)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))  # 대수는 정수
        ax.xaxis.set_major_formatter(lambda x, _: f"{x:,.0f}")
        ax.xaxis.grid(True, color=GRID, linewidth=0.7)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0, labelsize=7.5)
        ax.tick_params(axis="x", labelsize=7)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.margins(y=0.01)

    for ax in axes.flat[n:]:
        ax.set_visible(False)

    fig.suptitle(title, x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.01, 0.003, "출처: 건강보험심사평가원 의료기관별상세정보서비스_의료장비정보 (2026.9.) · "
             "칸마다 x축 눈금이 다름", fontsize=7, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.01, 1, 0.98))
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    table.to_csv(out.with_suffix(".csv"), encoding="utf-8-sig")  # 엑셀에서 바로 열리게
    print(f"저장: {out.relative_to(ROOT)} (+ .csv)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sido", help="이 시도의 시군구별 그래프도 그린다 (예: 서울)")
    args = p.parse_args()

    df = load()
    print(f"장비 {len(df):,}행, 총 {df['장비대수'].sum():,}대")

    small_multiples(pivot(df, "시도코드명"), "시도별 의료장비 보유대수",
                    OUT_DIR / "equip_sido.png")

    if args.sido:
        one = df[df["시도코드명"] == args.sido]
        if one.empty:
            raise SystemExit(f"'{args.sido}' 에 해당하는 행이 없습니다. "
                             f"시도 이름: {sorted(df['시도코드명'].unique())}")
        small_multiples(pivot(one, "시군구코드명"), f"{args.sido} 시군구별 의료장비 보유대수",
                        OUT_DIR / f"equip_sigungu_{args.sido}.png")


if __name__ == "__main__":
    main()
