# ==============================================
# tools/make_hero_art.py  大きな 仲間の絵から、ゲーム用の 絵を 作る（先生用）
#
#   python tools/make_hero_art.py 絵のフォルダ
#
#   フォルダの 中（下の フォルダも）から つぎの 名前の、背景が とうめいな 絵を さがして、
#   assets に 同じ 名前で 作る。ない 絵は とばす。
#     allen.png … 村や カードの 絵　　　allen_idle.png … 戦闘の 構え（右むき）
#     allen_act.png … こうげき（右むき）　allen_stand.png … 正面　allen_back.png … うしろ
# ==============================================
import os
import sys

from PIL import Image, ImageFilter

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
MARGIN = 9        # 足もとの 下の すきま

# 戦闘での 高さ（頭から 足まで）：構え・正面・うしろ, こうげき
HEIGHTS = {
    "allen": (112, 93),
    "mina": (120, 91),
    "sera": (116, 100),
    "thief": (112, 100),
    "monk": (110, 100),
    "archer": (122, 110),
    "knight": (120, 100),
    "bard": (124, 110),
}


def cut(path):
    """まわりの とうめいな ところを 切りおとす"""
    picture = Image.open(path).convert("RGBA")
    solid = picture.getchannel("A").point(lambda a: 255 if a > 40 else 0)
    return picture.crop(solid.getbbox())


def shrink(picture, width, height):
    """ふちが 黒ずまないように 縮めて、少しだけ くっきりさせる"""
    small = picture.convert("RGBa").resize((width, height), Image.LANCZOS).convert("RGBA")
    alpha = small.getchannel("A")
    small = small.filter(ImageFilter.UnsharpMask(radius=0.8, percent=60, threshold=0))
    small.putalpha(alpha)
    return small


def sprite(path, name, height):
    """戦闘に 立つ ミニキャラ（height … 頭から 足までの 高さ）"""
    picture = cut(path)
    small = shrink(picture, round(picture.width * height / picture.height), height)
    canvas = Image.new("RGBA", (small.width + 8, height + MARGIN * 2))
    canvas.paste(small, (4, MARGIN))
    canvas.save(os.path.join(ASSETS, name), optimize=True)
    print(name, canvas.size)


def portrait(path, name):
    """村や カードに 出る 絵（いろいろな 大きさで 使うので 大きめに 残す）"""
    picture = cut(path)
    height = 560
    small = shrink(picture, round(picture.width * height / picture.height), height)
    canvas = Image.new("RGBA", (small.width + 12, 600))
    canvas.paste(small, (6, 600 - height - 6))
    canvas.save(os.path.join(ASSETS, name), optimize=True)
    print(name, canvas.size)


if __name__ == "__main__":
    for folder, _, files in os.walk(sys.argv[1]):
        for name in sorted(files):
            key, _, pose = name[:-4].partition("_")
            if key not in HEIGHTS or not name.endswith(".png"):
                continue
            if pose == "":
                portrait(os.path.join(folder, name), name)
            else:
                sprite(os.path.join(folder, name), name, HEIGHTS[key][1 if pose == "act" else 0])
