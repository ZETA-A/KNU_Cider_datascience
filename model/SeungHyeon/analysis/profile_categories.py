import pandas as pd

SHARE_PREFIX = "composition_share_"

# 분야명, 전체 수, 기준 시점 열, 유형별 수
CATEGORIES = [
    ("관광자원 유형별 구성", "total_resource_count", "tourism_resources_collected_at", {
        "nature_count": "자연", "culture_count": "문화", "history_count": "역사",
        "leisure_count": "레저", "shopping_count": "쇼핑",
    }),
    ("산업 대분류별 구성", "business_establishment_count", "business_reference_year", {
        "agriculture_forestry_fishing_count": "농업·임업·어업",
        "mining_count": "광업",
        "manufacturing_count": "제조업",
        "electricity_gas_steam_count": "전기·가스·증기·공기조절 공급업",
        "water_waste_recycling_count": "수도·하수·폐기물 처리·원료 재생업",
        "construction_count": "건설업",
        "wholesale_retail_count": "도매·소매업",
        "transport_storage_count": "운수·창고업",
        "accommodation_food_count": "숙박·음식점업",
        "information_communication_count": "정보통신업",
        "finance_insurance_count": "금융·보험업",
        "real_estate_count": "부동산업",
        "professional_scientific_technical_count": "전문·과학·기술 서비스업",
        "business_support_rental_count": "사업시설 관리·사업 지원·임대 서비스업",
        "public_administration_count": "공공행정·국방·사회보장 행정",
        "education_count": "교육 서비스업",
        "health_social_work_count": "보건업·사회복지 서비스업",
        "arts_sports_recreation_count": "예술·스포츠·여가 관련 서비스업",
        "other_services_count": "협회·단체·수리·기타 개인 서비스업",
    }),
    ("숙박업태별 구성", "accommodation_count", "annual_reference_year", {
        "inn_count": "여관", "small_inn_count": "여인숙",
        "general_hotel_count": "일반호텔", "tourist_hotel_count": "관광호텔",
        "residential_lodging_count": "생활숙박", "resort_condominium_count": "휴양콘도",
        "other_accommodation_count": "기타 숙박", "unclassified_accommodation_count": "미분류 숙박",
    }),
    ("문화기반시설 유형별 구성", "cultural_facility_count", "annual_reference_year", {
        "national_library_count": "국립도서관", "public_library_count": "공공도서관",
        "museum_count": "박물관", "art_museum_count": "미술관",
        "community_culture_center_count": "생활문화센터", "arts_center_count": "문예회관",
        "local_culture_center_count": "지방문화원", "culture_house_count": "문화의 집",
        "literature_museum_count": "문학관",
    }),
    ("문화유산 유형별 구성 · 추정치", "cultural_heritage_count_estimate", "annual_reference_year", {
        "national_designated_count_estimate": "국가지정",
        "provincial_designated_count_estimate": "시도지정",
        "national_registered_count_estimate": "국가등록",
        "provincial_registered_count_estimate": "시도등록",
    }),
    ("외지인 방문자 구성", "total_tourist_count", "annual_reference_year", {
        "domestic_visitor_count": "국내 외지인 방문자",
        "foreign_visitor_count": "외국인 방문자",
    }),
]


def categories(frame):
    food = {
        column: column.removeprefix("restaurant_count_")
        for column in frame
        if column.startswith("restaurant_count_") and column != "restaurant_count_estimate"
    }
    return [*CATEGORIES, ("음식점 업태별 구성", "restaurant_count_estimate", "annual_reference_year", food)]


def composition_columns(frame):
    shares = {}
    for _, total, _, types in categories(frame):
        values = frame[list(types)]
        denominator = frame[total]
        if values.lt(0).any().any() or denominator.lt(0).any():
            raise ValueError(f"{total}: 음수 건수가 있습니다.")
        complete = values.notna().all(axis=1) & denominator.notna()
        summed = values.sum(axis=1, min_count=len(types))
        tolerance = denominator.abs().mul(1e-10).clip(lower=1e-8)
        if (complete & summed.sub(denominator).abs().gt(tolerance)).any():
            raise ValueError(f"{total}: 전체 수와 유형별 합계가 다릅니다.")
        partial_sum = values.sum(axis=1, min_count=1)
        if (partial_sum.sub(denominator).gt(tolerance)).any():
            raise ValueError(f"{total}: 확인된 유형 합계가 전체 수를 넘습니다.")
        for column in types:
            shares[SHARE_PREFIX + column] = 100 * frame[column].div(
                denominator.where(denominator.gt(0))
            )
    return shares


def composition_groups(row, frame):
    groups = {}
    for title, total, _, types in categories(frame):
        columns = sorted(types, key=lambda column: (
            pd.isna(row[column]),
            -row[column] if pd.notna(row[column]) else 0,
        ))
        groups[title] = [(types[column], SHARE_PREFIX + column, "%") for column in columns]
    return groups


def composition_reference(metric):
    column = metric.removeprefix(SHARE_PREFIX)
    for _, _, reference, types in CATEGORIES:
        if column in types:
            return reference
    return "annual_reference_year"
