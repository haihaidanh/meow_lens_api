"""Sinh 20 mẫu tai mèo (PNG trong suốt, 800x400, đối xứng, căn giữa).
Chạy: python generate_ears.py"""
import json, math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W, H, S = 800, 400, 3            # kích thước cuối, hệ số supersample
OUT = "docs/ears"; THUMB = "docs/thumbs"
os.makedirs(OUT, exist_ok=True); os.makedirs(THUMB, exist_ok=True)

def bez(p0, c, p1, n=40):
    return [((1-t)**2*p0[0]+2*(1-t)*t*c[0]+t*t*p1[0],
             (1-t)**2*p0[1]+2*(1-t)*t*c[1]+t*t*p1[1])
            for t in [i/n for i in range(n+1)]]

def ear_poly(bx0, bx1, tx, ty, bulge=18, bulge2=0):
    """Polygon tai trái: đáy (bx0..bx1) ở đáy ảnh, đỉnh (tx,ty)."""
    b = H + 10
    my = (b + ty) / 2
    a = bez((bx0, b), (bx0 + (tx-bx0)*0.15 - bulge, my), (tx, ty))
    c = bez((tx, ty), (bx1 + (tx-bx1)*0.15 + bulge2, my), (bx1, b))
    return a + c

def scale_poly(poly, f, center):
    return [(center[0] + (x-center[0])*f, center[1] + (y-center[1])*f) for x, y in poly]

def mask_of(poly, round_r):
    m = Image.new("L", (W*S, H*S), 0)
    ImageDraw.Draw(m).polygon([(x*S, y*S) for x, y in poly], fill=255)
    if round_r:
        m = m.filter(ImageFilter.GaussianBlur(round_r*S)).point(lambda v: 255 if v > 128 else 0)
    return m

def mirror(poly):
    return [(W-x, y) for x, y in poly]

def gradient(top, bottom):
    g = Image.new("RGBA", (1, H*S))
    for y in range(H*S):
        t = y/(H*S-1)
        g.putpixel((0, y), tuple(int(top[i]+(bottom[i]-top[i])*t) for i in range(3)) + (255,))
    return g.resize((W*S, H*S))

def solid(c):
    return Image.new("RGBA", (W*S, H*S), tuple(c) + (255,))

def star(d, cx, cy, r, color):
    pts = []
    for i in range(10):
        a = -math.pi/2 + i*math.pi/5
        rr = r if i % 2 == 0 else r*0.45
        pts.append(((cx+rr*math.cos(a))*S, (cy+rr*math.sin(a))*S))
    d.polygon(pts, fill=color)

def heart(d, cx, cy, r, color):
    pts = []
    for i in range(60):
        t = i/60*2*math.pi
        x = 16*math.sin(t)**3
        y = -(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))
        pts.append(((cx+x*r/16)*S, (cy+y*r/16)*S))
    d.polygon(pts, fill=color)

def render(spec):
    g = spec.get("geom", {})
    bx0, bx1 = g.get("bx0", 40), g.get("bx1", 355)
    tx, ty = g.get("tx", 165), g.get("ty", 30)
    poly = ear_poly(bx0, bx1, tx, ty, g.get("bulge", 18), g.get("bulge2", 0))
    inner_f = spec.get("inner_f", 0.58)
    center = ((bx0+bx1)/2 + (tx-(bx0+bx1)/2)*0.1, H*0.78)
    inner = scale_poly(poly, inner_f, center)
    rr = g.get("round", 6)

    img = Image.new("RGBA", (W*S, H*S), (0, 0, 0, 0))
    for side in (0, 1):
        p = poly if side == 0 else mirror(poly)
        pi = inner if side == 0 else mirror(inner)
        m = mask_of(p, rr); mi = mask_of(pi, rr)
        outer = spec["outer"]
        fill = gradient(*outer) if isinstance(outer, tuple) and isinstance(outer[0], tuple) else solid(outer)
        d = ImageDraw.Draw(fill)

        # đầu tai đổi màu (mèo xiêm)
        if "tip" in spec:
            tcol, ycut = spec["tip"]
            d.rectangle([0, 0, W*S, ycut*S], fill=tuple(tcol)+(255,))
        # vằn mèo mướp
        if "stripes" in spec:
            for k in range(3):
                y = (ty + 120 + k*55)*S
                x0 = (tx - 175 + k*10) * S if side == 0 else (W - tx + 175 - k*10) * S
                x1 = (tx - 45 + k*10) * S if side == 0 else (W - tx + 45 - k*10) * S
                d.line([(x0, y), (x1, y+10*S)], fill=tuple(spec["stripes"])+(255,), width=14*S)
        # lấp lánh
        if "glitter" in spec:
            rnd = random.Random(7+side)
            for _ in range(60):
                x = rnd.uniform(bx0, bx1)*(1 if side == 0 else 1); y = rnd.uniform(ty, H)
                xx = x if side == 0 else W-x
                r = rnd.uniform(2, 5)
                d.ellipse([(xx-r)*S, (y-r)*S, (xx+r)*S, (y+r)*S], fill=tuple(spec["glitter"])+(255,))
        layer = Image.new("RGBA", (W*S, H*S), (0, 0, 0, 0))
        layer.paste(fill, (0, 0), m)

        if spec.get("neon"):                       # chỉ viền phát sáng
            edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(9*S//1 | 1)))
            glow = Image.new("RGBA", (W*S, H*S), tuple(spec["neon"])+(0,))
            glow.putalpha(edge.filter(ImageFilter.GaussianBlur(10*S)))
            layer = Image.new("RGBA", (W*S, H*S), (0, 0, 0, 0))
            body = Image.new("RGBA", (W*S, H*S), tuple(spec["neon"])+(50,))
            layer.paste(body, (0, 0), m)
            core = Image.new("RGBA", (W*S, H*S), (255, 255, 255, 255))
            layer.paste(core, (0, 0), edge)
            layer = Image.alpha_composite(glow, layer)
        else:
            if spec.get("inner") is not None:
                ic = spec["inner"]
                ifill = gradient(*ic) if isinstance(ic[0], tuple) else solid(ic)
                layer.paste(ifill, (0, 0), mi)
            if "outline" in spec:
                edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(2*spec.get("ow", 5)*S+1)))
                layer.paste(solid(spec["outline"]), (0, 0), edge)
        # lông trên đỉnh tai (lynx)
        if "tuft" in spec:
            ld = ImageDraw.Draw(layer)
            ttx = tx if side == 0 else W-tx
            for dx in (-10, 0, 10):
                ld.line([((ttx+dx*0.6)*S, (ty+20)*S), ((ttx+dx*1.8)*S, (ty-30)*S)],
                        fill=tuple(spec["tuft"])+(255,), width=5*S)
        img = Image.alpha_composite(img, layer)

    d = ImageDraw.Draw(img)
    cx = W/2
    for ex in spec.get("extras", []):
        if ex == "band":
            d.rounded_rectangle([60*S, (H-26)*S, (W-60)*S, (H+4)*S], radius=14*S, fill=tuple(spec["band"])+(255,))
        elif ex == "bow":
            c = tuple(spec["bow"])+(255,)
            d.polygon([(cx*S, (H-40)*S), ((cx-70)*S, (H-80)*S), ((cx-70)*S, (H))*1 if False else ((cx-70)*S, H*S)], fill=c)
            d.polygon([(cx*S, (H-40)*S), ((cx+70)*S, (H-80)*S), ((cx+70)*S, H*S)], fill=c)
            d.ellipse([(cx-18)*S, (H-58)*S, (cx+18)*S, (H-22)*S], fill=tuple(spec["bow_c"])+(255,))
        elif ex == "star":
            star(d, cx, H-40, 26, (255, 224, 90, 255))
        elif ex == "heart":
            heart(d, cx, H-40, 30, (255, 90, 130, 255))
        elif ex == "dots":
            for i in range(-2, 3):
                d.ellipse([(cx+i*34-7)*S, (H-47)*S, (cx+i*34+7)*S, (H-33)*S], fill=(255, 255, 255, 255))
    return img.resize((W, H), Image.LANCZOS)

BASE = {}
SPECS = [
 dict(id="classic_black", name="Mèo đen cổ điển", tags=["classic","black"],
      outer=(30,30,34), inner=(240,150,170)),
 dict(id="tabby_orange", name="Mèo mướp cam", tags=["tabby","orange"],
      outer=(238,150,60), inner=(255,200,200), stripes=(170,90,30)),
 dict(id="snow_white", name="Mèo trắng", tags=["white","classic"],
      outer=(250,250,252), inner=(255,190,205), outline=(200,200,210)),
 dict(id="gray_soft", name="Mèo xám", tags=["gray"],
      outer=(140,146,158), inner=(235,200,210)),
 dict(id="siamese", name="Mèo xiêm", tags=["siamese","cream"],
      outer=(240,222,190), inner=(220,170,160), tip=((95,62,45), 140)),
 dict(id="kawaii_bow", name="Hồng kawaii + nơ", tags=["pink","cute","accessory"],
      outer=(255,170,200), inner=(255,230,240), extras=["bow"], bow=(255,90,140), bow_c=(255,60,110)),
 dict(id="ocean_blue", name="Xanh biển", tags=["blue"],
      outer=(70,150,235), inner=(190,225,255)),
 dict(id="star_purple", name="Tím + ngôi sao", tags=["purple","accessory"],
      outer=(140,90,210), inner=(220,190,250), extras=["star"]),
 dict(id="tall_pointy", name="Tai cao nhọn", tags=["tall","black"],
      outer=(45,40,55), inner=(200,120,160),
      geom=dict(bx0=70,bx1=320,tx=175,ty=-10,bulge=8,round=4)),
 dict(id="round_short", name="Tai tròn ngắn", tags=["round","cute"],
      outer=(235,190,140), inner=(255,215,200),
      geom=dict(bx0=30,bx1=360,tx=185,ty=110,bulge=30,bulge2=20,round=34), inner_f=0.6),
 dict(id="scottish_fold", name="Tai cụp Scottish Fold", tags=["fold","round"],
      outer=(190,175,165), inner=(215,195,190),
      geom=dict(bx0=40,bx1=340,tx=165,ty=140,bulge=26,bulge2=26,round=40), inner_f=0.5),
 dict(id="lynx_tuft", name="Lynx có chùm lông", tags=["tuft","wild"],
      outer=(176,130,80), inner=(230,200,170), tuft=(40,30,25), stripes=(110,75,45)),
 dict(id="headband_black", name="Tai đen + bờm", tags=["black","headband","accessory"],
      outer=(35,35,40), inner=(235,140,165), extras=["band"], band=(25,25,30)),
 dict(id="gold_glitter", name="Vàng lấp lánh", tags=["gold","glitter"],
      outer=(245,200,70), inner=(255,235,170), glitter=(255,250,220)),
 dict(id="neon_cyan", name="Neon xanh ngọc", tags=["neon","glow"],
      outer=(0,0,0), neon=(40,240,255)),
 dict(id="devil_red", name="Đỏ quỷ nhỏ", tags=["red","halloween"],
      outer=(215,40,50), inner=(60,10,20),
      geom=dict(bx0=50,bx1=330,tx=190,ty=15,bulge=10,round=3)),
 dict(id="mint_green", name="Xanh bạc hà", tags=["green","pastel"],
      outer=(130,220,180), inner=(220,250,235), extras=["dots"]),
 dict(id="rainbow_pastel", name="Cầu vồng pastel", tags=["gradient","pastel"],
      outer=((255,150,190),(160,190,255)), inner=((255,235,245),(225,240,255))),
 dict(id="heart_pink", name="Hồng + tim", tags=["pink","love","accessory"],
      outer=(250,120,150), inner=(255,215,225), extras=["heart"], outline=(220,80,110)),
 dict(id="frost_snow", name="Băng tuyết", tags=["white","blue","winter"],
      outer=(235,245,255), inner=(150,200,245), glitter=(255,255,255), outline=(160,200,235)),
]

if __name__ == "__main__":
    meta = []
    for i, s in enumerate(SPECS, 1):
        fn = f"ear_{i:02d}_{s['id']}.png"
        img = render(s)
        img.save(os.path.join(OUT, fn), optimize=True)
        img.resize((240, 120), Image.LANCZOS).save(os.path.join(THUMB, fn))
        meta.append(dict(id=s["id"], name=s["name"], tags=s["tags"], file=fn,
                         width=W, height=H))
        print("ok", fn)
    json.dump(meta, open("ears_meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
