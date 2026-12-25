# ==============================================
# town.py  町の施設（グラフィック版）
#   Npc / Shop / Inn / Town
# ==============================================
import random

from messages import say
from items import Weapon, Armor


class Npc:
    """町の人"""

    def __init__(self, name, lines):
        self.name = name
        self.lines = lines

    def talk(self):
        say(f"{self.name}「{random.choice(self.lines)}」")


class Shop:
    """お店"""

    def __init__(self, name, keeper_line, goods):
        self.name = name
        self.keeper_line = keeper_line
        self.goods = goods  # 売っている Item のインスタンスのリスト

    def is_equipment(self, item):
        """武器か防具なら True（買うときに だれが装備するか決める）"""
        return type(item) == Weapon or type(item) == Armor

    def sell(self, party, item, member):
        """item を売る。武器・防具なら member が装備する。売れたら True"""
        if party.gold < item.price:
            say("店主「おかねが たりないようだね。」")
            return False
        party.gold = party.gold - item.price
        if self.is_equipment(item):
            item.equip(member)
        else:
            party.add_item(item)
            say(f"{item.name}を かった！（もっている数：{party.count_item(item.name)}）")
        return True


class Inn:
    """宿屋"""

    def __init__(self, name, price):
        self.name = name
        self.price = price  # 1人あたりの料金

    def total_price(self, party):
        return self.price * len(party.members)

    def stay(self, party):
        """泊まれたら True"""
        total = self.total_price(party)
        if party.gold < total:
            say("宿屋「おや、おかねが たりないようですね。」")
            return False
        party.gold = party.gold - total
        party.full_recover()
        say("……チュンチュン。朝になった。みんなの HPと MPが ぜんかいふくした！")
        return True


class Town:
    def __init__(self, name, shops, inn, npcs):
        self.name = name
        self.shops = shops
        self.inn = inn
        self.npcs = npcs
