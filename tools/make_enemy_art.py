# ==============================================
# tools/make_enemy_art.py  大きな 敵の絵から、ゲーム用の 絵を 作る（先生用）
#
#   python tools/make_enemy_art.py 絵のフォルダ
#
#   フォルダの 中（下の フォルダも）から SIZES に ある 名前（slime.png など）の、
#   背景が とうめいな 絵を さがして、assets に 同じ 名前で 作る。ない 絵は とばす。
# ==============================================
import os
import sys

from PIL import Image

from make_hero_art import ASSETS, cut, shrink

# 絵ぜんたいの 高さ, 中の 敵の 高さ, 足もとの 下の すきま
# （戦闘では ふつうの 敵を 高さ150、ボスを 265〜290 に 縮めて 出すので、その 2倍で 残す）
SIZES = {
    "slime": (300, 256, 16),
    "bat": (300, 288, 4),
    "goblin": (300, 294, 4),
    "mushroom": (300, 280, 8),
    "skeleton": (300, 288, 4),
    "golem": (300, 290, 4),
    "darkmage": (300, 290, 4),
    "boss": (580, 580, 0),
}
for number in range(1, 8):
    SIZES[f"guardian_{number}"] = (530, 526, 2)


def make(path, name):
    whole, height, under = SIZES[name[:-4]]
    picture = cut(path)
    small = shrink(picture, round(picture.width * height / picture.height), height)
    canvas = Image.new("RGBA", (small.width + 4, whole))
    canvas.paste(small, (2, whole - height - under))
    canvas.save(os.path.join(ASSETS, name), optimize=True)
    print(name, canvas.size)


if __name__ == "__main__":
    for folder, _, files in os.walk(sys.argv[1]):
        for name in sorted(files):
            if name.endswith(".png") and name[:-4] in SIZES:
                make(os.path.join(folder, name), name)
