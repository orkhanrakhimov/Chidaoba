"""Make the Georgian web font: Noto Sans Georgian (OFL, google/fonts ofl/notosansgeorgian) with every
Mkhedruli letter drawn as its Mtavruli capital, so Georgian text shows in capitals while the page text stays
ordinary Georgian (search engines and copy-paste see normal letters). Weights 100 to 900 are kept.
Run: python3 _src/make_ka_font.py  ->  assets/fonts/chidaoba-ka.woff"""
import os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f = TTFont(os.path.join(ROOT, "_src", "fonts", "NotoSansGeorgian-VF.ttf"), lazy=False)
f = instancer.instantiateVariableFont(f, {"wdth": 100})          # one width, all weights
import io; _b = io.BytesIO(); f.save(_b); _b.seek(0); f = TTFont(_b, lazy=False)
cmap = f.getBestCmap()
pairs = [(c, c - 0x10D0 + 0x1C90) for c in range(0x10D0, 0x10FB)] + [(c, c - 0x10D0 + 0x1C90) for c in range(0x10FD, 0x1100)]
for t in f["cmap"].tables:
    if not t.isUnicode(): continue
    for low, cap in pairs:
        if cap in cmap: t.cmap[low] = cmap[cap]
keep = list(range(0x10A0, 0x1100)) + list(range(0x1C90, 0x1CC0)) + list(range(0x2D00, 0x2D30)) + [0x20, 0xA0]
opts = subset.Options(); opts.flavor = "woff"; opts.layout_features = ["*"]; opts.name_IDs = ["*"]; opts.notdef_outline = True
sub = subset.Subsetter(opts); sub.populate(unicodes=keep); sub.subset(f)
for rec in f["name"].names:
    if rec.nameID in (1, 4, 16): rec.string = "CHIDAOBA Georgian"
    if rec.nameID == 6: rec.string = "CHIDAOBAGeorgian"
f.flavor = "woff"
out = os.path.join(ROOT, "assets", "fonts", "chidaoba-ka.woff"); f.save(out)
print(out, os.path.getsize(out) // 1024, "KB")
