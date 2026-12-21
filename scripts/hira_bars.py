"""시도별·시군구별 요양기관 수 막대그래프 (심평원 병원정보서비스 CSV).

사용법:
    uv run python scripts/hira_bars.py                 # 시도별 + 전국 시군구 TOP 20
    uv run python scripts/hira_bars.py --sido 서울      # + 서울의 모든 구

입력:  data/tmp/unzip/1.병원정보서비스(2026.9.).csv  (CP949 인코딩)
출력:  exports/hira/*.png
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 창을 띄우지 않고 파일로만 저장
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "data/tmp/unzip/1.병원정보서비스(2026.9.).csv"
OUT_DIR = ROOT / "exports/hira"

BAR = "#257de0"  # 단일 계열 → 한 가지 색, 범례 없음
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e5e5e5"

plt.rcParams.update({
    "font.family": "Malgun Gothic",  # 윈도우 기본 한글 글꼴
    "axes.unicode_minus": False,
    "text.color": TEXT,
    "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT,
})


def load_rows(path: Path) -> list[dict]:
    # csv 모듈은 따옴표 안의 쉼표(주소 열)를 올바르게 처리한다 — awk -F, 와 다른 점
    with path.open(encoding="cp949", newline="") as f:
        return list(csv.DictReader(f))


def sigungu_label(sido: str, sigungu: str) -> str:
    # 서울은 "강남구"처럼 시도 없이, 다른 곳은 "대구동구"처럼 붙어 있다 → "대구 동구"로 통일
    # (단, "제주시"처럼 떼면 "시"만 남는 이름은 그대로 둔다)
    rest = sigungu.removeprefix(sido)
    if rest == sigungu:
        return f"{sido} {sigungu}"
    return f"{sido} {rest}" if len(rest) >= 2 else sigungu


def bar_chart(counts: list[tuple[str, int]], title: str, out: Path) -> None:
    labels = [k for k, _ in counts][::-1]  # 가로 막대: 큰 값이 위로
    values = [v for _, v in counts][::-1]

    fig, ax = plt.subplots(figsize=(9, 0.32 * len(counts) + 1.4), dpi=150)
    bars = ax.barh(labels, values, height=0.62, color=BAR)

    vmax = max(values)
    for b, v in zip(bars, values):
        ax.text(b.get_width() + vmax * 0.01, b.get_y() + b.get_height() / 2,
                f"{v:,}", va="center", fontsize=8, color=TEXT_2)

    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("요양기관 수")
    ax.set_xlim(0, vmax * 1.1)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:,.0f}")
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="y", length=0)
    ax.margins(y=0.01)

    fig.text(0.01, 0.005, "출처: 건강보험심사평가원 병원정보서비스 (2026.9.)",
             fontsize=7, color=TEXT_2)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    print(f"저장: {out.relative_to(ROOT)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    p.add_argument("--sido", help="이 시도의 시군구 전체를 따로 그린다 (예: 서울)")
    p.add_argument("--top", type=int, default=20, help="전국 시군구 TOP N (기본 20)")
    args = p.parse_args()

    rows = load_rows(args.csv)
    print(f"읽은 요양기관: {len(rows):,}곳")

    sido = Counter(r["시도코드명"] for r in rows)
    bar_chart(sido.most_common(), "시도별 요양기관 수", OUT_DIR / "sido.png")

    sigungu = Counter(sigungu_label(r["시도코드명"], r["시군구코드명"]) for r in rows)
    bar_chart(sigungu.most_common(args.top), f"시군구별 요양기관 수 TOP {args.top} (전국)",
              OUT_DIR / f"sigungu_top{args.top}.png")

    if args.sido:
        one = Counter(r["시군구코드명"] for r in rows if r["시도코드명"] == args.sido)
        if not one:
            raise SystemExit(f"'{args.sido}' 에 해당하는 행이 없습니다. 시도 이름: {sorted(sido)}")
        bar_chart(one.most_common(), f"{args.sido} 시군구별 요양기관 수",
                  OUT_DIR / f"sigungu_{args.sido}.png")


if __name__ == "__main__":
    main()
