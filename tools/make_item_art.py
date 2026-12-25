# ==============================================
# tools/make_item_art.py  大きな アイテムの絵から、ゲーム用の 絵を 作る（先生用）
#
#   python tools/make_item_art.py 絵のフォルダ
#
#   フォルダの 中（下の フォルダも）から、assets に ある アイテムと 同じ 名前（yakusou.png など）の、
#   背景が 透明な 絵を 探して、まん中に 置いた 正方形の 絵に する。
# ==============================================
import os
import sys

from PIL import Image

from make_hero_art import ASSETS, cut, shrink

SIZE = 300      # 正方形の 1辺（ゲームでは 36〜150 に 縮めて 使う）
INSIDE = 288    # 絵が 入る 大きさ
NAMES = ["yakusou", "jou_yakusou", "mahou_no_mizu", "fukkatsu_no_hane",
         "konbou", "dou_no_tsurugi", "mahou_no_tsue", "hagane_no_tsurugi",
         "nuno_no_fuku", "kawa_no_yoroi", "seija_no_robe", "kusari_katabira",
         "equip_bow", "equip_gauntlets", "equip_key", "equip_lyre", "equip_mace", "equip_shield",
         "equip_twin_daggers", "star", "star_light"]


def make(path, name, size, inside):
    picture = cut(path)
    scale = inside / max(picture.size)
    small = shrink(picture, round(picture.width * scale), round(picture.height * scale))
    canvas = Image.new("RGBA", (size, size))
    canvas.paste(small, ((size - small.width) // 2, (size - small.height) // 2))
    canvas.save(os.path.join(ASSETS, name), optimize=True)
    print(name)


if __name__ == "__main__":
    for folder, _, files in os.walk(sys.argv[1]):
        for name in sorted(files):
            if name.endswith(".png") and name[:-4] in NAMES:
                make(os.path.join(folder, name), name, SIZE, INSIDE)
            elif name.startswith("skill_") and name.endswith(".png"):
                make(os.path.join(folder, name), name, 160, 156)     # 技の アイコン（小さく 使う）
