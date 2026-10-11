from collect.kakao_client import coord_to_region


def fetch_kakao_terminals(kakao, region_names) -> list[dict]:
    terminals = {}

    for index, name in enumerate(region_names, 1):
        for page in range(1, 4):
            data = kakao.keyword(f"{name} 버스터미널", size=15, page=page)

            for document in data.get("documents", []):
                if "버스터미널" not in document.get("category_name", ""):
                    continue
                place_id = document["id"]
                if place_id in terminals:
                    continue

                sido, sigungu = coord_to_region(kakao, document["x"], document["y"])
                terminals[place_id] = {
                    "id": place_id,
                    "place_name": document["place_name"],
                    "address_name": document.get("address_name", ""),
                    "road_address_name": document.get("road_address_name", ""),
                    "category_name": document.get("category_name", ""),
                    "x": document["x"],
                    "y": document["y"],
                    "kakao_sido": sido,
                    "kakao_sigungu": sigungu,
                }

            if data.get("meta", {}).get("is_end", True):
                break

        if index % 50 == 0:
            print(f"[KAKAO] {index}/{len(region_names)}개 지역, 누적 터미널 {len(terminals)}개")
            kakao.save()

    kakao.save()
    return list(terminals.values())
