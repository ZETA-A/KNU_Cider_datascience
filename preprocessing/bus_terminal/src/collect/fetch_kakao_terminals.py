from collect.kakao_client import resolve_region


def fetch_kakao_terminals(
    kakao,
    regions,
    code_to_name,
    name_to_code,
    sido_name_to_code,
) -> list[dict]:
    terminals = {}

    for index, (_, region_name) in enumerate(regions, 1):
        for page in range(1, 4):
            data = kakao.keyword(f"{region_name} 버스터미널", size=15, page=page)

            for document in data.get("documents", []):
                if "버스터미널" not in document.get("category_name", ""):
                    continue
                place_id = document["id"]
                if place_id in terminals:
                    continue

                code, region = resolve_region(
                    kakao,
                    document["x"],
                    document["y"],
                    code_to_name,
                    name_to_code,
                    sido_name_to_code,
                )
                terminals[place_id] = {
                    "id": place_id,
                    "place_name": document["place_name"],
                    "address_name": document.get("address_name", ""),
                    "road_address_name": document.get("road_address_name", ""),
                    "category_name": document.get("category_name", ""),
                    "x": document["x"],
                    "y": document["y"],
                    "region_code": code or "",
                    "region": region or "",
                }

            if data.get("meta", {}).get("is_end", True):
                break

        if index % 50 == 0:
            print(f"[KAKAO] {index}/{len(regions)}개 지역, 누적 터미널 {len(terminals)}개")
            kakao.save()

    kakao.save()
    return list(terminals.values())
