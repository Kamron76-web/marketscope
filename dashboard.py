from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
import json, requests
from datetime import datetime
from config import get_settings

settings = get_settings()
app = FastAPI(title=settings.APP_NAME)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}
 
CAT_NAMES = {
    "electronics": "Elektronika", "phones": "Telefonlar",
    "computers": "Kompyuterlar", "real-estate": "Ko'chmas mulk",
    "cars": "Avtomobillar", "fashion": "Kiyim", "kids": "Bolalar",
    "sport": "Sport", "home-and-garden": "Uy va bog'",
}
 
def load():
    try:
        with open("products.json", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []
 
def parse_item(item):
    narxi = 0
    holat = ""
    for p in item.get("params", []):
        key = p.get("key", "")
        val = p.get("value", {})
        if key == "price" and isinstance(val, dict):
            narxi = val.get("converted_value") or val.get("value") or 0
        elif key == "state":
            holat = val.get("label", "") if isinstance(val, dict) else ""
    cat_obj = item.get("category", {})
    cat_type = cat_obj.get("type", "")
    kategoriya = CAT_NAMES.get(cat_type, cat_type or "Boshqa")
    photos = item.get("photos", [])
    rasm = ""
    if photos and photos[0]:
        link = photos[0].get("link", "")
        if link:
            rasm = link.replace("{width}", "200").replace("{height}", "200")
    return {
        "nomi": item.get("title", ""),
        "narxi": int(narxi) if narxi else 0,
        "kategoriya": kategoriya,
        "shahar": item.get("location", {}).get("city", {}).get("name", ""),
        "holati": holat,
        "sana": (item.get("created_at", "") or "")[:10],
        "url": item.get("url", ""),
        "id": str(item.get("id", "")),
        "rasm": rasm,
    }
 
def fetch(query="telefon", pages=3):
    products = []
    for page in range(1, pages+1):
        url = f"{settings.OLX_API_URL}?query={query}&limit=20&offset={(page-1)*20}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            for item in r.json().get("data", []):
                products.append(parse_item(item))
        except: pass
    with open("products.json","w",encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)
    return products
 
@app.get("/refresh")
def refresh(q: str = "telefon"):
    p = fetch(q, pages=3)
    return {"status":"ok","count":len(p)}
 
@app.get("/api/products")
def api_products():
    return load()
 
@app.get("/", response_class=HTMLResponse)
def dashboard():
    products = load()
    total = len(products)
    narxlilar = [p for p in products if p.get("narxi",0) > 0]
    prices = [p["narxi"] for p in narxlilar]
    avg_p = int(sum(prices)/len(prices)) if prices else 0
    max_p = max(prices) if prices else 0
    min_p = min(prices) if prices else 0
 
    cities, cats = {}, {}
    for p in products:
        c = p.get("shahar","") or "Boshqa"
        cities[c] = cities.get(c,0)+1
        cat = p.get("kategoriya","") or "Boshqa"
        cats[cat] = cats.get(cat,0)+1
 
    city_rows = ""
    for city, cnt in sorted(cities.items(), key=lambda x:-x[1])[:10]:
        pct = cnt/total*100 if total else 0
        city_rows += f'<div class="bar-item"><div class="bar-meta"><span>{city}</span><b>{cnt}</b></div><div class="bar-bg"><div class="bar-fg" style="width:{pct:.1f}%"></div></div></div>'
 
    colors = ["#4f8ef7","#7b5ea7","#f7934f","#4fc9a4","#f74f4f","#f7e24f","#4ff7a4","#a44ff7"]
    cat_html = ""
    for i,(cat,cnt) in enumerate(sorted(cats.items(),key=lambda x:-x[1])[:8]):
        col = colors[i%len(colors)]
        pct = cnt/total*100 if total else 0
        cat_html += f'<div class="cat-item" style="border-left:3px solid {col}"><div class="cat-top"><span class="cat-name">{cat}</span><span style="color:{col};font-size:12px;font-weight:700">{pct:.1f}%</span></div><div class="cat-num">{cnt}</div><div style="font-size:11px;color:#556">ta e\'lon</div></div>'
 
    rows = ""
    for p in sorted(products, key=lambda x: -x.get("narxi",0))[:200]:
        narxi = p.get("narxi",0) or 0
        narx_str = f"{narxi:,}" if narxi>0 else "<span style='color:#444'>—</span>"
        rasm = p.get("rasm","")
        img = f'<img src="{rasm}" style="width:42px;height:42px;object-fit:cover;border-radius:6px">' if rasm else '<div style="width:42px;height:42px;background:#1e2540;border-radius:6px;display:flex;align-items:center;justify-content:center;color:#444;font-size:18px">📦</div>'
        url = p.get("url","#")
        holat = p.get("holati","")
        holat_html = f'<span class="badge2">{holat}</span>' if holat else ""
        rows += f'<tr onclick="window.open(\'{url}\',\'_blank\')" style="cursor:pointer"><td>{img}</td><td>{p.get("nomi","")[:55]}</td><td class="price">{narx_str}</td><td>{p.get("shahar","")}</td><td><span class="badge">{p.get("kategoriya","")}</span></td><td>{holat_html}</td><td style="color:#445;font-size:12px">{p.get("sana","")}</td></tr>'
 
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    narx_pct = f"{len(narxlilar)/total*100:.0f}" if total else "0"
 
    return f"""<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MarketScope — Bozor Analitikasi</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',Arial,sans-serif;background:#080b18;color:#c8cce0;min-height:100vh}}
::-webkit-scrollbar{{width:5px;background:#080b18}}
::-webkit-scrollbar-thumb{{background:#1e2540;border-radius:3px}}
.nav{{background:#0c1024;border-bottom:1px solid #1a1f38;padding:0 28px;height:58px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:100;backdrop-filter:blur(10px)}}
.logo{{font-size:19px;font-weight:800;color:#fff;letter-spacing:-.5px}}.logo b{{color:#4f8ef7}}
.logo-sub{{font-size:12px;color:#445;font-weight:400;margin-left:8px}}
.nav-r{{display:flex;align-items:center;gap:12px}}
.btn{{background:#4f8ef7;color:#fff;border:none;padding:7px 14px;border-radius:7px;cursor:pointer;font-size:13px;font-weight:600;transition:.15s;display:inline-flex;align-items:center;gap:5px}}
.btn:hover{{background:#3d7ee8;transform:translateY(-1px)}}
.btn-o{{background:#0c1024;border:1px solid #1e2848;color:#7888b0}}
.btn-o:hover{{border-color:#4f8ef7;color:#4f8ef7;background:#0c1024}}
.sbar{{background:#0c1024;border-bottom:1px solid #1a1f38;padding:10px 28px;display:flex;gap:8px;align-items:center}}
.sbar input{{background:#12182e;border:1px solid #1e2848;color:#c8cce0;padding:8px 13px;border-radius:7px;font-size:14px;width:300px;outline:none;transition:.2s}}
.sbar input:focus{{border-color:#4f8ef7;background:#141b35}}
.content{{padding:20px 28px}}
.stats{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:20px}}
.stat{{background:#0c1024;border:1px solid #1a1f38;border-radius:11px;padding:16px 18px;transition:.2s}}
.stat:hover{{border-color:#2a3560}}
.stat .lbl{{font-size:10px;color:#445;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px}}
.stat .val{{font-size:24px;font-weight:700;color:#e8ecff;line-height:1}}
.stat .sub{{font-size:11px;color:#4f8ef7;margin-top:5px}}
.g2{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:20px}}
.panel{{background:#0c1024;border:1px solid #1a1f38;border-radius:11px;padding:18px}}
.panel h3{{font-size:13px;color:#6878a0;margin-bottom:14px;font-weight:600;display:flex;align-items:center;gap:6px}}
.bar-item{{margin-bottom:11px}}
.bar-meta{{display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px;color:#a0a8c8}}
.bar-meta b{{color:#4f8ef7;font-weight:700}}
.bar-bg{{background:#12182e;border-radius:3px;height:6px}}
.bar-fg{{background:linear-gradient(90deg,#4f8ef7,#8b5cf6);height:6px;border-radius:3px}}
.cg{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
.cat-item{{background:#12182e;border-radius:9px;padding:12px 14px;transition:.2s}}
.cat-item:hover{{background:#14203a}}
.cat-top{{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px}}
.cat-name{{font-size:11px;color:#6878a0}}
.cat-num{{font-size:22px;font-weight:700;color:#e8ecff;line-height:1.2}}
.tw{{background:#0c1024;border:1px solid #1a1f38;border-radius:11px;overflow:hidden;margin-bottom:20px}}
.tw-h{{padding:14px 18px;font-size:13px;color:#6878a0;border-bottom:1px solid #1a1f38;font-weight:600;display:flex;align-items:center;gap:6px}}
table{{width:100%;border-collapse:collapse}}
th{{background:#080b18;padding:9px 14px;text-align:left;font-size:10px;color:#445;text-transform:uppercase;letter-spacing:.6px;position:sticky;top:58px}}
td{{padding:9px 14px;font-size:13px;border-bottom:1px solid #0e1225;vertical-align:middle}}
tr:hover td{{background:#0e1530}}
.price{{color:#4f8ef7;font-weight:700}}
.badge{{background:#0e2040;color:#4f8ef7;padding:2px 7px;border-radius:4px;font-size:11px;white-space:nowrap}}
.badge2{{background:#0e2a12;color:#4caf6e;padding:2px 7px;border-radius:4px;font-size:11px}}
#ov{{display:none;position:fixed;inset:0;background:rgba(8,11,24,.92);z-index:200;align-items:center;justify-content:center;flex-direction:column;gap:10px}}
#ov .spin{{font-size:32px;animation:spin 1s linear infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
</style>
</head>
<body>
<div id="ov"><div class="spin">⟳</div><div style="color:#4f8ef7;font-size:14px">Yangilanmoqda...</div></div>
<nav class="nav">
    <div style="display:flex;align-items:center">
        <div class="logo">Market<b>Scope</b><span class="logo-sub">OLX.uz Analitika</span></div>
    </div>
    <div class="nav-r">
        <span style="font-size:12px;color:#445">🕐 {now}</span>
        <button class="btn btn-o" onclick="exp()">⬇ Export</button>
        <button class="btn" onclick="ref()">⟳ Yangilash</button>
    </div>
</nav>
<div class="sbar">
    <input type="text" id="q" placeholder="🔍 Mahsulot qidiring..." value="telefon" onkeydown="if(event.key==='Enter')srch()">
    <button class="btn" onclick="srch()">Qidirish</button>
    <span style="font-size:12px;color:#445;margin-left:8px">Masalan: iphone, samsung, laptop, sofa...</span>
</div>
<div class="content">
<div class="stats">
    <div class="stat"><div class="lbl">Jami e'lonlar</div><div class="val">{total}</div><div class="sub">OLX.uz dan</div></div>
    <div class="stat"><div class="lbl">Narxli e'lonlar</div><div class="val">{len(narxlilar)}</div><div class="sub">{narx_pct}% narx ko'rsatgan</div></div>
    <div class="stat"><div class="lbl">O'rtacha narx</div><div class="val">{avg_p:,}</div><div class="sub">so'm</div></div>
    <div class="stat"><div class="lbl">Eng yuqori</div><div class="val">{max_p:,}</div><div class="sub">so'm</div></div>
    <div class="stat"><div class="lbl">Eng past narx</div><div class="val">{min_p:,}</div><div class="sub">so'm</div></div>
    <div class="stat"><div class="lbl">Shaharlar</div><div class="val">{len(cities)}</div><div class="sub">O'zbekiston bo'ylab</div></div>
</div>
<div class="g2">
    <div class="panel"><h3>🏙️ Shaharlar bo'yicha</h3>{city_rows}</div>
    <div class="panel"><h3>📂 Kategoriyalar</h3><div class="cg">{cat_html}</div></div>
</div>
<div class="tw">
    <div class="tw-h">📦 E'lonlar ro'yxati — {total} ta &nbsp;<span style="color:#445;font-weight:400">(narx bo'yicha saralangan, kliklab e'lonni oching)</span></div>
    <table>
        <thead><tr><th></th><th>Nomi</th><th>Narxi (so'm)</th><th>Shahar</th><th>Kategoriya</th><th>Holati</th><th>Sana</th></tr></thead>
        <tbody>{rows}</tbody>
    </table>
</div>
</div>
<script>
function ref(){{document.getElementById('ov').style.display='flex';fetch('/refresh?q='+encodeURIComponent(document.getElementById('q').value||'telefon')).then(r=>r.json()).then(d=>{{alert(d.count+' ta e\'lon yuklandi!');location.reload();}});}}
function srch(){{document.getElementById('ov').style.display='flex';fetch('/refresh?q='+encodeURIComponent(document.getElementById('q').value||'telefon')).then(()=>location.reload());}}
function exp(){{fetch('/api/products').then(r=>r.json()).then(d=>{{const b=new Blob([JSON.stringify(d,null,2)],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='marketscope_{datetime.now().strftime("%Y%m%d")}.json';a.click();}});}}
</script>
</body>
</html>"""