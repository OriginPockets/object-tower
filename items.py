# ==============================================
# items.py  アイテムのクラス（グラフィック版）
#
#   Item（親クラス）
#    ├─ Potion（HP回復） ├─ Ether（MP回復） ├─ Phoenix（復活）
#    ├─ Weapon（武器）   └─ Armor（防具）
# ==============================================
from messages import say


class Item:
    """すべてのアイテムの親クラス"""

    def __init__(self, name, image, price, power, description):
        self.name = name                # なまえ
        self.image = image              # 画像ファイル名
        self.price = price              # ねだん（G）
        self.power = power              # 効果の強さ
        self.description = description  # 説明文


class Potion(Item):
    """HPを power だけ回復"""

    def use(self, target):
        """使えたら True（なくなる）、使えなかったら False"""
        if not target.is_alive():
            say(f"{target.name}は たおれているので つかえない。")
            return False
        if target.hp == target.max_hp:
            say(f"{target.name}の HPは まんたんだ。")
            return False
        healed = target.recover_hp(self.power)
        say(f"{target.name}に {self.name}を つかった。HPが {healed} かいふく。")
        return True


class Ether(Item):
    """MPを power だけ回復"""

    def use(self, target):
        if not target.is_alive():
            say(f"{target.name}は たおれているので つかえない。")
            return False
        if target.mp == target.max_mp:
            say(f"{target.name}の MPは まんたんだ。")
            return False
        healed = target.recover_mp(self.power)
        say(f"{target.name}に {self.name}を つかった。MPが {healed} かいふく。")
        return True


class Phoenix(Item):
    """たおれた仲間を HP power% で生き返らせる"""

    def use(self, target):
        if target.is_alive():
            say(f"{target.name}は たおれていない。")
            return False
        target.hp = target.max_hp * self.power // 100
        say(f"{target.name}に {self.name}を つかった。{target.name}が いきかえった！")
        return True


class Weapon(Item):
    """武器：こうげき力が power 上がる"""

    def equip(self, hero):
        hero.attack = hero.attack - hero.weapon_power + self.power
        hero.weapon_power = self.power
        hero.weapon_name = self.name
        say(f"{hero.name}は {self.name}を そうびした。（こうげき {hero.attack}）")


class Armor(Item):
    """防具：ぼうぎょ力が power 上がる"""

    def equip(self, hero):
        hero.defense = hero.defense - hero.armor_power + self.power
        hero.armor_power = self.power
        hero.armor_name = self.name
        say(f"{hero.name}は {self.name}を そうびした。（ぼうぎょ {hero.defense}）")
