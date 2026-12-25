# ==============================================
# web/make_fonts.py  ブラウザ版の フォントを作る（先生用・1回だけ 実行すればよい）
#
#   Noto Sans JP（OFL）から、ふだん使う文字だけを 取り出す。
#     ui.ttf   … 画面の文字
#     code.ttf … エディタの文字（半角は DejaVu Sans Mono を 全角の ちょうど半分の はばにする）
#   もとのフォント：Windows の NotoSansJP-VF.ttf と、matplotlib に入っている DejaVuSansMono.ttf
# ==============================================
import os

import matplotlib
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
NOTO = "C:/Windows/Fonts/NotoSansJP-VF.ttf"
MONO = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSansMono.ttf")


def characters():
    """Windows の日本語（cp932）にある文字ぜんぶ と、ゲームで使う記号"""
    chars = set(range(0x20, 0x7F))
    for high in list(range(0x81, 0xA0)) + list(range(0xE0, 0xFD)):
        for low in range(0x40, 0xFD):
            try:
                chars.add(ord(bytes([high, low]).decode("cp932")))
            except (UnicodeDecodeError, TypeError):
                pass
    for ch in "✔✖▶▼★♪〜—–―…×÷±→←↑↓「」『』【】・©":
        chars.add(ord(ch))
    return chars


def rename(font, name):
    for record in font["name"].names:
        if record.nameID in (1, 3, 4, 6, 16):
            record.string = name


def copy_glyph(target, source, code, width, scale_x, scale_y):
    """source の 文字を target に うつす（はばを そろえる）"""
    name = source.getBestCmap()[code]
    pen = TTGlyphPen(None)
    glyphs = source.getGlyphSet()
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    flat = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(flat)
    flat.replay(TransformPen(pen, (scale_x, 0, 0, scale_y, 0, 0)))
    new = "storio%04X" % code
    if new not in target.getGlyphOrder():
        target.setGlyphOrder(target.getGlyphOrder() + [new])
    glyph = pen.glyph()
    target["glyf"][new] = glyph
    glyph.recalcBounds(target["glyf"])
    target["hmtx"][new] = (width, getattr(glyph, "xMin", 0) or 0)
    for table in target["cmap"].tables:
        if table.isUnicode():
            table.cmap[code] = new


def main():
    font = TTFont(NOTO)
    font = instantiateVariableFont(font, {"wght": 400})
    options = Options()
    options.layout_features = []
    options.hinting = False
    options.name_IDs = ["*"]
    options.notdef_outline = True
    wanted = characters()
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=wanted)
    subsetter.subset(font)
    mono = TTFont(MONO)
    unit = font["head"].unitsPerEm / mono["head"].unitsPerEm
    for table in ["vmtx", "vhea", "VORG", "GSUB", "GPOS", "GDEF", "BASE", "STAT"]:
        if table in font:
            del font[table]
    have = font.getBestCmap()
    for code in sorted(wanted):
        if code not in have and code in mono.getBestCmap():
            copy_glyph(font, mono, code, round(mono["hmtx"][mono.getBestCmap()[code]][0] * unit), unit, unit)
    missing = [chr(c) for c in wanted if c not in font.getBestCmap()]
    print("ない文字:", len(missing), "".join(missing[:40]))
    rename(font, "StorioUI")
    font.save(os.path.join(HERE, "ui.ttf"))
    advance = mono["hmtx"]["a"][0]
    for code in range(0x20, 0x7F):
        copy_glyph(font, mono, code, 500, 500 / advance, unit * 0.95)
    # 全角の文字は ぜんぶ 同じ はばに する
    for code, name in font.getBestCmap().items():
        if code > 0x2000:
            font["hmtx"][name] = (1000, font["hmtx"][name][1])
    rename(font, "StorioCode")
    font.save(os.path.join(HERE, "code.ttf"))
    for name in ["ui.ttf", "code.ttf"]:
        print(name, os.path.getsize(os.path.join(HERE, name)) // 1024, "KB")


main()
