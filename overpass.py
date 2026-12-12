import requests

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

def fetch_places(city_name, category, limit=20):
    # 1. Получаем osm_id города через Nominatim
    nom_url = "https://nominatim.openstreetmap.org/search"
    params = {"q": city_name, "format": "json", "limit": 1}
    headers = {"User-Agent": "MyPlacesBot/1.0"}
    resp = requests.get(nom_url, params=params, headers=headers, timeout=10)
    data = resp.json()
    if not data:
        return []
    osm_id = data[0]["osm_id"]
    osm_type = data[0]["osm_type"]  # 'relation', 'way', 'node'
    area_id = f"{osm_type[0].upper()}{osm_id}"  # например 'R175905'

    # 2. Строим запрос Overpass
    tag_map = {
        "cafe": '["amenity"="cafe"]',
        "museum": '["tourism"="museum"]',
        "park": '["leisure"="park"]',
        "attraction": '["tourism"="attraction"]'
    }
    tag_filter = tag_map.get(category, "")
    query = f"""
    [out:json][timeout:60];
    area({area_id})->.searchArea;
    (
      node{tag_filter}(area.searchArea);
      way{tag_filter}(area.searchArea);
      relation{tag_filter}(area.searchArea);
    );
    out center {limit};
    """
    resp = requests.post(OVERPASS_URL, data={"data": query}, timeout=120)
    elements = resp.json().get("elements", [])

    results = []
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "Без названия")
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat and lon:
            results.append({
                "name": name,
                "address": tags.get("addr:street", ""),
                "description": tags.get("description", ""),
                "lat": lat,
                "lon": lon
            })
    return results