import os, time, urllib.request

OUT = os.path.join(os.path.dirname(__file__), "images")
ASSETS = {
    "footprints.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/17/Footprints_in_snow_in_Vermont%2C_February_2019.jpg/1280px-Footprints_in_snow_in_Vermont%2C_February_2019.jpg",
    "snowy_forest.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c0/Snowy_forest_in_Austria_%28Unsplash%29.jpg/1280px-Snowy_forest_in_Austria_%28Unsplash%29.jpg",
    "memorial.jpg": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/52/%D0%9F%D0%B0%D0%BC%D1%8F%D1%82%D0%BD%D0%B8%D0%BA_%D0%B4%D1%8F%D1%82%D0%BB%D0%BE%D0%B2%D1%86%D0%B0%D0%BC_%D0%BD%D0%B0_%D0%9C%D0%B8%D1%85%D0%B0%D0%B9%D0%BB%D0%BE%D0%B2%D1%81%D0%BA%D0%BE%D0%BC_%D0%BA%D0%BB%D0%B0%D0%B4%D0%B1%D0%B8%D1%89%D0%B5.jpg/1280px-%D0%9F%D0%B0%D0%BC%D1%8F%D1%82%D0%BD%D0%B8%D0%BA_%D0%B4%D1%8F%D1%82%D0%BB%D0%BE%D0%B2%D1%86%D0%B0%D0%BC_%D0%BD%D0%B0_%D0%9C%D0%B8%D1%85%D0%B0%D0%B9%D0%BB%D0%BE%D0%B2%D1%81%D0%BA%D0%BE%D0%BC_%D0%BA%D0%BB%D0%B0%D0%B4%D0%B1%D0%B8%D1%89%D0%B5.jpg",
}
for name, url in ASSETS.items():
    dest = os.path.join(OUT, name)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "DocumentaryProject/1.0 (educational)"})
            with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
                f.write(r.read())
            print("ok", name, os.path.getsize(dest))
            break
        except Exception as e:
            print("retry", name, attempt + 1, e)
            time.sleep(3 + attempt * 3)
