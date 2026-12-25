# ==============================================
# tools/make_hero_art.py  大きな 仲間の絵から、ゲーム用の 4枚を 作る（先生用）
#
#   python tools/make_hero_art.py allen 構え.png うしろ.png こうげき.png 正面.png
#
#   背景が とうめいな 絵を わたすと、assets に
#   allen_stand / allen_back / allen_act / allen.png を 作る。
# ==============================================
import os
import sys

from PIL import Image, ImageFilter

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
MARGIN = 9        # 足もとの 下の すきま（ほかの 仲間と 同じ）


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
    canvas = Image.new("RGBA", (max(400, small.width + 8), 600))
    canvas.paste(small, ((canvas.width - small.width) // 2, 600 - height - 6))
    canvas.save(os.path.join(ASSETS, name), optimize=True)
    print(name, canvas.size)


if __name__ == "__main__":
    key, stand, back, act, front = sys.argv[1:6]
    sprite(stand, key + "_stand.png", 112)
    sprite(back, key + "_back.png", 111)
    sprite(act, key + "_act.png", 93)
    portrait(front, key + ".png")
