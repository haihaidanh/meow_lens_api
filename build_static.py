"""Quét thư mục docs/ears, sinh docs/ears.json (+ thumbnail) để host tĩnh (GitHub Pages...).

Thêm ảnh mới:  bỏ file PNG vào docs/ears/  ->  python build_static.py https://USER.github.io/REPO
Tên/tag tùy chọn: sửa ears_meta.json (khóa theo tên file); không khai báo thì tự đặt tên theo tên file.
"""
import json, os, re, sys
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
EARS, THUMBS = os.path.join(DOCS, "ears"), os.path.join(DOCS, "thumbs")
META_FILE = os.path.join(ROOT, "ears_meta.json")

def main():
    if len(sys.argv) < 2:
        sys.exit("Dùng: python build_static.py https://USER.github.io/REPO")
    base = sys.argv[1].rstrip("/")
    os.makedirs(THUMBS, exist_ok=True)
    meta = {}
    if os.path.exists(META_FILE):
        meta = {m["file"]: m for m in json.load(open(META_FILE, encoding="utf-8"))}

    items = []
    for fn in sorted(os.listdir(EARS)):
        if not fn.lower().endswith(".png"):
            continue
        im = Image.open(os.path.join(EARS, fn))
        w, h = im.size
        warn = []
        if im.mode != "RGBA": warn.append("không có kênh trong suốt (alpha)")
        if abs(w / h - 2) > 0.05: warn.append(f"tỉ lệ {w}x{h}, nên là 2:1 (vd 800x400)")
        if warn: print(f"[CẢNH BÁO] {fn}: " + "; ".join(warn))

        im.convert("RGBA").resize((240, int(240 * h / w))).save(os.path.join(THUMBS, fn))
        stem = os.path.splitext(fn)[0]
        m = meta.get(fn, {})
        eid = m.get("id") or re.sub(r"^\d+_?", "", re.sub(r"^ear_\d+_", "", stem)) or stem
        items.append({
            "id": eid,
            "name": m.get("name") or eid.replace("_", " ").title(),
            "tags": m.get("tags", []),
            "file": fn, "width": w, "height": h,
            "imageUrl": f"{base}/ears/{fn}",
            "thumbUrl": f"{base}/thumbs/{fn}",
        })

    with open(os.path.join(DOCS, "ears.json"), "w", encoding="utf-8") as f:
        json.dump({"count": len(items), "ears": items}, f, ensure_ascii=False, indent=2)
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    print(f"OK: {len(items)} mẫu -> docs/ears.json  ({base}/ears.json)")

if __name__ == "__main__":
    main()
