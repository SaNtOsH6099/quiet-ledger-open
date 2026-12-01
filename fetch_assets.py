import os, urllib.request

OUT = os.path.join(os.path.dirname(__file__), "images")
os.makedirs(OUT, exist_ok=True)

ASSETS = {
    "archival_tent.jpg": "https://upload.wikimedia.org/wikipedia/commons/7/71/Dyatlov_Pass_incident_02.jpg",
    "case_file.jpg": "https://upload.wikimedia.org/wikipedia/commons/6/60/Dyatlov.Volume_1.Page_384.jpg",
    "pines_3.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/93/Snow_on_pines_in_Tuntorp_3.jpg/1920px-Snow_on_pines_in_Tuntorp_3.jpg",
    "pines_1.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/ed/Snow_on_pines_in_Tuntorp_1.jpg/1920px-Snow_on_pines_in_Tuntorp_1.jpg",
    "footprints.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/17/Footprints_in_snow_in_Vermont%2C_February_2019.jpg/1920px-Footprints_in_snow_in_Vermont%2C_February_2019.jpg",
    "snowy_forest.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c0/Snowy_forest_in_Austria_%28Unsplash%29.jpg/1920px-Snowy_forest_in_Austria_%28Unsplash%29.jpg",
    "fog_forest.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/00/Fog_covered_mountain_forest_%28Unsplash%29.jpg/1920px-Fog_covered_mountain_forest_%28Unsplash%29.jpg",
    "memorial.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/52/%D0%9F%D0%B0%D0%BC%D1%8F%D1%82%D0%BD%D0%B8%D0%BA_%D0%B4%D1%8F%D1%82%D0%BB%D0%BE%D0%B2%D1%86%D0%B0%D0%BC_%D0%BD%D0%B0_%D0%9C%D0%B8%D1%85%D0%B0%D0%B9%D0%BB%D0%BE%D0%B2%D1%81%D0%BA%D0%BE%D0%BC_%D0%BA%D0%BB%D0%B0%D0%B4%D0%B1%D0%B8%D1%89%D0%B5.jpg/1920px-%D0%9F%D0%B0%D0%BC%D1%8F%D1%82%D0%BD%D0%B8%D0%BA_%D0%B4%D1%8F%D1%82%D0%BB%D0%BE%D0%B2%D1%86%D0%B0%D0%BC_%D0%BD%D0%B0_%D0%9C%D0%B8%D1%85%D0%B0%D0%B9%D0%BB%D0%BE%D0%B2%D1%81%D0%BA%D0%BE%D0%BC_%D0%BA%D0%BB%D0%B0%D0%B4%D0%B1%D0%B8%D1%89%D0%B5.jpg",
    "map.png": "https://upload.wikimedia.org/wikipedia/commons/1/14/Djatlov_pass_incident_map_1.png",
}

for name, url in ASSETS.items():
    dest = os.path.join(OUT, name)
    if os.path.exists(dest) and os.path.getsize(dest) > 10000:
        print("skip", name)
        continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DocumentaryProject/1.0 (educational documentary)"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
            f.write(r.read())
        print("ok", name, os.path.getsize(dest))
    except Exception as e:
        print("FAIL", name, e)
