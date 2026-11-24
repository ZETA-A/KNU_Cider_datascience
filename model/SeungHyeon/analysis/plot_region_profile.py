import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd

from build_region_data import ROOT, read_csv
from profile_categories import (
    SHARE_PREFIX, composition_columns, composition_groups, composition_reference,
)

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCE = ROOT / "preprocessing" / "result"
PROVINCE_TRANSPORT = {
    "ktx_srt_station_count": "KTX·SRT 분류역",
    "subway_station_count": "지하철역",
    "bus_terminal_count": "버스 터미널",
}
RAIL_COUNTS = {
    "rail_station_count", "ktx_srt_station_count", "regular_rail_station_count",
    "freight_station_count", "closed_station_count", "signal_station_count",
    "unclassified_rail_station_count", "rail_status_unverified_count",
}

# 이름, 통합표 열, 단위
GROUPS = {
    "인구·지역 여건": [
        ("총인구", "population", "명"),
        ("인구 변화", "population_change", "%"),
        ("면적", "area_km2", "㎢"),
        ("해안 여부", "is_coastal", ""),
    ],
    "관광·문화": [
        ("외지인 방문자", "total_tourist_count", "명"),
        ("외지인 방문자 변화", "visitor_change", "%"),
        ("방문 상위 3개월 비중", "peak_month_share", "%"),
        ("평일 대비 주말 방문", "weekend_ratio", "배"),
        ("관광자원", "total_resource_count", "개"),
        ("역사·문화 관광자원 비중", "history_culture_share", "%"),
        ("문화기반시설", "cultural_facility_count", "개"),
        ("문화유산 추정치", "cultural_heritage_count_estimate", "개"),
        ("개최 예정 축제", "planned_festival_count", "건"),
    ],
    "산업·숙박·음식점": [
        ("사업체", "business_establishment_count", "개"),
        ("사업체 변화", "business_change", "%"),
        ("전기·가스·증기·공기조절 공급업 비중", "energy_share", "%"),
        ("숙박업소", "accommodation_count", "개"),
        ("숙박업소 변화", "lodging_change", "%"),
        ("음식점 추정치", "restaurant_count_estimate", "개"),
    ],
    "교통": [
        ("철도역 원본 목록 전체", "rail_station_count", "개"),
        ("KTX·SRT 분류역", "ktx_srt_station_count", "개"),
        ("일반역 분류", "regular_rail_station_count", "개"),
        ("화물역 표기", "freight_station_count", "개"),
        ("폐역 표기", "closed_station_count", "개"),
        ("신호장 표기", "signal_station_count", "개"),
        ("열차 분류 미확인", "unclassified_rail_station_count", "개"),
        ("운영상태 미확인", "rail_status_unverified_count", "개"),
        ("버스 터미널", "bus_terminal_count", "개"),
        ("서울행 예정 배차", "seoul_bound_bus_count", "건"),
        ("서울 출발 자동차 소요시간", "driving_minutes", "분"),
        ("서울 출발 대중교통 소요시간", "public_transit_minutes_from_seoul", "분"),
        ("IC", "ic_count", "개"),
        ("최근접 IC 직선거리", "nearest_ic_km", "km"),
        ("지하철역", "subway_station_count", "개"),
    ],
    "기상": [
        ("연평균기온", "mean_temperature_c", "°C"),
        ("연간 강수량 추정치", "annual_precipitation_mm_estimate", "mm"),
        ("강수일수 추정치", "precipitation_days_estimate", "일"),
    ],
}

CHANGE_YEARS = {
    "population_change": ("population", 2025),
    "visitor_change": ("total_tourist_count", 2025),
    "business_change": ("business_establishment_count", 2024),
    "lodging_change": ("accommodation_count", 2025),
}
CONTEXT_ONLY = {"is_coastal"}
STATUS = {
    "seoul_bound_bus_count": ("seoul_bus_status", "observed_schedules_only"),
    "driving_minutes": ("driving_status", "success"),
    "public_transit_minutes_from_seoul": ("public_transit_status", "ok"),
}
SNAPSHOT_REFERENCES = {
    "total_resource_count": "tourism_resources_collected_at",
    "history_culture_share": "tourism_resources_collected_at",
    "business_establishment_count": "business_reference_year",
    "energy_share": "business_reference_year",
    "area_km2": "land_size_reference_month",
    "is_coastal": "coastal_reference_date",
    "seoul_bound_bus_count": "seoul_bus_reference_date",
    "driving_minutes": "driving_collected_at",
    "public_transit_minutes_from_seoul": "public_transit_collected_at",
    "subway_station_count": "subway_reference_date",
}
SNAPSHOT_UNDATED = {
    "bus_terminal_count", "ic_count", "nearest_ic_km",
    *RAIL_COUNTS,
}


def ratio(numerator, denominator):
    return numerator.div(denominator.where(denominator.gt(0)))


def add_indicators(frame, annual, source):
    derived = {}
    for metric, (column, end_year) in CHANGE_YEARS.items():
        series = annual.pivot(index="region_code", columns="year", values=column)
        derived[metric] = 100 * (ratio(series[end_year], series[2023]) - 1)
    derived["history_culture_share"] = 100 * ratio(
        frame["history_count"] + frame["culture_count"], frame["total_resource_count"]
    )
    derived["energy_share"] = 100 * ratio(
        frame["electricity_gas_steam_count"], frame["business_establishment_count"]
    )
    derived.update(composition_columns(frame))

    monthly = read_csv(source / "visitor_monthly_2023_2025.csv").query("year == 2025")
    months = monthly.pivot(index="region_code", columns="month", values="total_tourist_count")
    months = months.reindex(columns=range(1, 13)).dropna()
    derived["peak_month_share"] = 100 * ratio(
        months.apply(lambda row: row.nlargest(3).sum(), axis=1), months.sum(axis=1)
    )
    daily = read_csv(source / "visitor_daily_2023_2025.csv").query("year == 2025").copy()
    daily["weekend"] = pd.to_datetime(daily["date"]).dt.dayofweek.ge(5)
    expected_days = len(pd.date_range("2025-01-01", "2025-12-31"))
    counts = daily.groupby("region_code")["date"].nunique()
    complete = daily.loc[daily["region_code"].isin(counts.index[counts.eq(expected_days)])]
    means = complete.groupby(["region_code", "weekend"])["total_tourist_count"].mean().unstack()
    means = means.reindex(columns=[False, True])
    derived["weekend_ratio"] = ratio(means[True], means[False])
    values = frame.join(pd.DataFrame(derived))
    for metric, (status, success) in STATUS.items():
        values[metric] = values[metric].where(values[status].eq(success))
    return values


def find_region(frame, query):
    names = frame["province"] + " " + frame["region"]
    matches = frame.index[(frame.index == query) | frame["region"].eq(query) | names.eq(query)]
    if len(matches) != 1:
        raise ValueError("시군구를 하나로 찾을 수 없습니다. 지역코드 또는 시도를 포함한 이름을 입력하세요.")
    return matches[0]


def reference(row, metric):
    if metric in CHANGE_YEARS:
        return f"2023~{CHANGE_YEARS[metric][1]}"
    if metric in SNAPSHOT_UNDATED:
        return "수집 시점 현황"
    field = (composition_reference(metric) if metric.startswith(SHARE_PREFIX)
             else SNAPSHOT_REFERENCES.get(metric, "annual_reference_year"))
    value = row[field]
    if pd.isna(value):
        return "시점 자료 없음"
    text = str(value).split("T")[0]
    if len(text) == 8 and text.isdigit():
        return f"{text[:4]}-{text[4:6]}-{text[6:]}"
    return text


def display(value, unit, metric):
    if pd.isna(value):
        return "자료 없음"
    if metric == "is_coastal":
        return "해안" if value == 1 else "내륙"
    if metric in CHANGE_YEARS:
        return f"{value:+.1f}{unit}"
    if unit in {"%", "분", "배", "°C", "mm", "km", "㎢"}:
        return f"{value:,.1f}{unit}"
    return f"{value:,.0f}{unit}"


def plot(frame, code, output, font):
    row = frame.loc[code]
    if font:
        font_manager.fontManager.addfont(font)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    groups = {**GROUPS, **composition_groups(row, frame)}
    total_rows = sum(len(group) + 1 for group in groups.values())
    height = 2.7 + total_rows * .33
    fig = plt.figure(figsize=(14, height), facecolor="white")
    title = f"{row['province']} {row['region']} 지역 특성"
    fig.text(.04, 1 - .5 / height, title, fontsize=24, fontweight="bold", color="#16283b")
    fig.text(.04, 1 - .85 / height, f"전국 {len(frame)}개 시군구 기준 · 점은 지표 값의 백분위",
             fontsize=11, color="#526477")
    ax = fig.add_axes([.48, 1 / height, .23, 1 - 2.4 / height])
    ax.set(xlim=(-4, 104), ylim=(-1, total_rows), yticks=[], xticks=[0, 25, 50, 75, 100])
    ax.set_xticklabels(["0", "25", "50", "75", "100"])
    ax.grid(axis="x", color="#e5ebf0")
    ax.axvline(50, color="#a1afbd", linewidth=1.2)
    ax.tick_params(axis="x", length=0, labelsize=9, colors="#526477")
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(.86, 1 - 1.22 / height, row["region"], ha="right", fontsize=10, color="#116a8b")
    fig.text(.98, 1 - 1.22 / height, "전국 중앙값", ha="right", fontsize=10, color="#526477")

    def y_coord(y):
        return fig.transFigure.inverted().transform(ax.transData.transform((0, y)))[1]

    y = total_rows - 1
    for group, metrics in groups.items():
        fig.text(.04, y_coord(y), group, va="center", fontsize=13, fontweight="bold", color="#16283b")
        y -= 1
        for name, metric, unit in metrics:
            value = row[metric]
            compared = frame[metric].dropna()
            y_fig = y_coord(y)
            note = reference(row, metric)
            median = pd.NA
            if metric not in CONTEXT_ONLY:
                note += f" · 비교 {len(compared)}곳"
                if not compared.empty:
                    median = compared.median()
                    if pd.notna(value):
                        percentile = 100 * (compared.lt(value).sum() + .5 * compared.eq(value).sum()) / len(compared)
                        ax.plot([50, percentile], [y, y], color="#becbd5", linewidth=1.7)
                        ax.scatter([50], [y], s=21, color="#85929d", zorder=3)
                        ax.scatter([percentile], [y], s=46, color="#116a8b", zorder=4)
            fig.text(.055, y_fig, name, va="center", fontsize=10, color="#172839")
            fig.text(.32, y_fig, note, va="center", fontsize=7.5, color="#526477")
            value_label = display(value, unit, metric)
            if metric in RAIL_COUNTS and pd.notna(value):
                state = "목록 있음" if value > 0 else "목록 없음"
                value_label = f"{state} · {value_label}"
            if metric in {"bus_terminal_count", "subway_station_count"} and pd.notna(value):
                state = "있음" if value > 0 else "없음"
                value_label = f"{state} · {value_label}"
            median_label = display(median, unit, metric) if metric not in CONTEXT_ONLY else "—"
            if metric.startswith(SHARE_PREFIX):
                count_column = metric.removeprefix(SHARE_PREFIX)
                count_unit = "명" if count_column in {"domestic_visitor_count", "foreign_visitor_count"} else "개"
                value_label = f"{display(row[count_column], count_unit, count_column)} · {value_label}"
                count_values = frame.loc[frame[metric].notna(), count_column].dropna()
                count_median = count_values.median()
                median_label = f"{display(count_median, count_unit, count_column)} · {median_label}"
            fig.text(.86, y_fig, value_label, ha="right", va="center", fontsize=8.5, color="#116a8b")
            fig.text(.98, y_fig, median_label, ha="right", va="center", fontsize=8.5, color="#526477")
            y -= 1
    fig.text(.46, .65 / height, "지표 값의 백분위 · 50은 비교군 중앙", fontsize=9, color="#526477")
    fig.text(.04, .15 / height, "철도 분류역 수는 폐역·화물역·신호장 표기를 제외했습니다. 목록 없음은 원자료에 해당 역이 없다는 뜻입니다.",
             fontsize=9, color="#526477")
    fig.text(.04, .38 / height, "백분위가 높을수록 지표 값이 큽니다. 소요시간·거리·기상은 항목의 뜻과 함께 읽습니다.",
             fontsize=9, color="#526477")
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=170)
    plt.close(fig)


def plot_province_transport(frame, output):
    grouped = frame.groupby("province", sort=False)
    summary = pd.DataFrame(index=grouped.size().index)
    for column in PROVINCE_TRANSPORT:
        summary[column] = grouped[column].sum(min_count=1).where(grouped[column].count().eq(grouped.size()))
    summary = summary.iloc[::-1]
    fig, axes = plt.subplots(1, len(PROVINCE_TRANSPORT), sharey=True, figsize=(12, 8))
    fig.subplots_adjust(left=.2, right=.96, bottom=.12, top=.84, wspace=.42)
    fig.text(.05, .94, "시도별 교통시설 보유 현황", fontsize=23, fontweight="bold")
    fig.text(.05, .89, "시도 합계 · 숫자는 수집 자료에서 확인된 시설 수", fontsize=11, color="#526477")
    positions = list(range(len(summary)))
    for ax, (column, label) in zip(axes, PROVINCE_TRANSPORT.items()):
        counts = summary[column]
        maximum = max(1, counts.max())
        ax.barh(positions, counts.fillna(0), height=.56, color="#116a8b")
        ax.set_title(label, loc="left", fontsize=13, fontweight="bold")
        ax.set_xlim(0, maximum * 1.34)
        ax.set_yticks(positions, summary.index)
        ax.tick_params(axis="both", length=0, labelsize=9)
        ax.grid(axis="x", color="#e5ebf0")
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for position, count in zip(positions, counts):
            if pd.isna(count):
                text, start = "자료 없음", 0
            elif count == 0:
                text, start = "없음", 0
            else:
                text, start = f"{count:,.0f}개", count
            ax.text(start + maximum * .025, position, text, va="center", fontsize=9, color="#526477")
    fig.text(.05, .045, "시군구별 집계를 시도별로 합산했습니다. 철도 분류역 수는 폐역·화물역·신호장 표기를 제외합니다.",
             fontsize=9, color="#526477")
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="시군구 자료 분야별 비교 그래프")
    parser.add_argument("region", help="시군구 코드 또는 지역명")
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--province-output", type=Path, help="전국 시도별 교통시설 그래프 저장 경로")
    mac_font = Path("/System/Library/Fonts/AppleSDGothicNeo.ttc")
    parser.add_argument("--font", type=Path, default=mac_font if mac_font.exists() else None)
    args = parser.parse_args()
    current = read_csv(args.data / "region_features.csv").set_index("region_code")
    code = find_region(current, args.region)
    frame = add_indicators(current, read_csv(args.data / "region_year.csv"), args.source)
    output = args.output or args.data / f"region_{code}_profile.png"
    plot(frame, code, output, args.font)
    print(output)
    if args.province_output:
        plot_province_transport(frame, args.province_output)
        print(args.province_output)


if __name__ == "__main__":
    main()
