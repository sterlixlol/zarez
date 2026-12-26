"""build/Zarez.ttf -> fonts/: the variable font, static fonts for apps that know no axes, a woff2 for the web."""
import pathlib
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
H = pathlib.Path(__file__).resolve().parent.parent; SRC = H / "build/Zarez.ttf"; VERSION = "1.000"
W = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold"}
ABOUT = "A soft slab serif for Serbian Cyrillic and Latin, drawn for Rešeto."
def name(f, family, style, ps):
    n = f["name"]; keep = {r.nameID for r in n.names if r.nameID > 255}; n.names = [r for r in n.names if r.nameID in keep]; plain = style in ("Regular", "Bold")
    rows = {0: "Copyright 2026 The Zarez Project Authors (https://github.com/sterlixlol/zarez)", 1: family if plain else f"{family} {style}", 2: style if plain else "Regular", 3: f"{VERSION};{ps}", 4: f"{family} {style}", 5: f"Version {VERSION}", 6: ps,
            8: "Rešeto", 9: "Astra", 10: ABOUT, 11: "https://github.com/sterlixlol/zarez", 13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org", 14: "https://openfontlicense.org"}
    if not plain: rows |= {16: family, 17: style}
    for i, s in rows.items(): n.setName(s, i, 3, 1, 0x409)
    f["head"].fontRevision = float(VERSION); f["OS/2"].achVendID = "RSTO"; f["OS/2"].fsType = 0
v = TTFont(SRC); name(v, "Zarez", "Regular", "Zarez-Regular"); v.save(H / "fonts/variable/Zarez[opsz,wght].ttf"); v.flavor = "woff2"; v.save(H / "fonts/webfonts/Zarez[opsz,wght].woff2")
for family, size in (("Zarez", 14), ("Zarez Display", 40)):
    for w, style in W.items():
        f = instancer.instantiateVariableFont(TTFont(SRC), {"wght": w, "opsz": size}, overlap=instancer.OverlapMode.REMOVE); ps = f"{family.replace(' ', '')}-{style}"
        for t in ("STAT",):
            if t in f: del f[t]
        name(f, family, style, ps); o = f["OS/2"]; o.usWeightClass = w; o.fsSelection = (o.fsSelection & ~0b1100001) | (0x20 if style == "Bold" else 0x40); f["head"].macStyle = 1 if style == "Bold" else 0; f.save(H / f"fonts/static/{ps}.ttf")
print(*sorted(p.relative_to(H).as_posix() + f"  {p.stat().st_size // 1024} KB" for p in (H / "fonts").rglob("*.*")), sep="\n")
