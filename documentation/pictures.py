"""The two pictures of the README, set in the font itself (needs Playwright and Chrome)."""
import os, pathlib
from playwright.sync_api import sync_playwright
D = pathlib.Path(__file__).resolve().parent; F = (D.parent / "fonts/webfonts/Zarez[opsz,wght].woff2").as_uri().replace("[", "%5B").replace("]", "%5D").replace(",", "%2C")
BASE = f"<!doctype html><html lang='sr'><meta charset='utf-8'><style>@font-face{{font-family:Zarez;font-weight:400 800;src:url('{F}')}}*{{box-sizing:border-box;margin:0}}body{{width:1600px;font-family:Zarez;font-kerning:normal}}"
COVER = BASE + """body{height:900px;background:#17395f;color:#fff;padding:64px 88px;display:flex;flex-direction:column;justify-content:space-between}
header,footer{display:flex;justify-content:space-between;align-items:baseline;font-size:25px;font-weight:500;color:#dce9f8}header b{color:#fff;font-weight:700;font-size:34px}
h1{font-size:207px;line-height:1;font-weight:700;letter-spacing:-.022em;white-space:nowrap}h1 i{font-style:normal;color:#f5c34c}
.w{display:flex;justify-content:space-between;font-size:60px;letter-spacing:-.01em}p{font-size:25px;color:#dce9f8}</style>
<header><b>Зарез</b><span>Zarez</span></header><h1>Здраво<i>,</i> Лено!</h1>
<div><div class=w><span style=font-weight:400>љубав</span><span style=font-weight:500>ћирилица</span><span style=font-weight:600>њихање</span><span style=font-weight:700>џеп</span><span style=font-weight:800>ђачка књижица</span></div></div>
<footer><span>абвгдђежзијклљмнњопрстћуфхцчџш</span><span>abcčćdđefghijklmnopqrsštuvwxyzž</span></footer>"""
SHEET = BASE + """body{background:#fbfcfd;color:#122c4e;padding:72px 88px 80px}h2{font-size:24px;font-weight:600;color:#536a84;margin:56px 0 14px}h2:first-of-type{margin-top:0}
.a{font-size:66px;line-height:1.24;letter-spacing:.012em}.b{display:grid;grid-template-columns:1fr 1fr;gap:20px 80px}.s{font-size:19px;line-height:1.55}.l{font-size:52px;line-height:1.12;font-weight:700;letter-spacing:-.015em}
.o{font-size:104px;line-height:1.15;font-optical-sizing:none;display:flex;gap:70px;align-items:baseline}.o span:last-child{letter-spacing:-.01em}small{font-size:20px;color:#536a84;letter-spacing:0;font-weight:400}</style>
<h2>Ћирилица</h2><div class=a style=font-weight:600>АБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ<br>абвгдђежзијклљмнњопрстћуфхцчџш</div>
<h2>Latinica</h2><div class=a>ABCČĆDĐEFGHIJKLMNOPQRSŠTUVWXYZŽ<br>abcčćdđefghijklmnopqrsštuvwxyzž</div>
<h2>Бројке и знаци</h2><div class=a style=font-weight:500>0123456789 „“ «» ! ? &amp; @ § № % ½<br>+ − × ÷ = ≈ ≠ ≤ ≥ √ π ∠ ⊥ ∥ ² ³ → ✓</div>
<h2>Ситно и крупно, два различита цртежа истог слова</h2><div class=o><span style='font-variation-settings:"opsz" 14'>Тест <small>14 px</small></span><span style='font-variation-settings:"opsz" 40'>Тест <small>40 px</small></span></div>
<h2>У реченици</h2><div class=b><p class=l>Пиши као што говориш, читај како је написано.</p><p class=s>Решето одваја оно што знаш од онога што још мораш да вежбаш. Кад завршиш на папиру, унеси одговоре овде. Тест има 20 задатака и траје 120 минута; за 14 од 20 поена треба ти мир, оловка и мало среће. Đorđe Šćepanović i Žika Čavić čekaju kraj škole.</p></div>"""
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROME"), args=["--no-sandbox", "--allow-file-access-from-files"])
    for n, h in (("cover", COVER), ("letters", SHEET)):
        t = D / f".{n}.html"; t.write_text(h); p = b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1.5); p.goto(t.as_uri()); p.evaluate("()=>document.fonts.ready"); p.wait_for_timeout(300); p.screenshot(path=str(D / f"{n}.png"), full_page=True); t.unlink()
    b.close()
