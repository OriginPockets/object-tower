# ==============================================
# party.py  パーティー（仲間・お金・どうぐぶくろ）
# ==============================================
from messages import say


class Party:
    def __init__(self, members, gold):
        self.members = members  # Hero のインスタンスのリスト
        self.gold = gold        # 所持金
        self.items = []         # Item のインスタンスのリスト

    def alive_members(self):
        alive = []
        for member in self.members:
            if member.is_alive():
                alive.append(member)
        return alive

    def is_wiped_out(self):
        return len(self.alive_members()) == 0

    def full_recover(self):
        for member in self.members:
            member.full_recover()

    def add_item(self, item):
        self.items.append(item)

    def count_item(self, name):
        count = 0
        for item in self.items:
            if item.name == name:
                count = count + 1
        return count

    def item_kinds(self):
        """持っているアイテムの種類（同じものは1つにまとめる）"""
        names = []
        kinds = []
        for item in self.items:
            if item.name not in names:
                names.append(item.name)
                kinds.append(item)
        return kinds

    def use_item(self, item, target):
        """item を target に使う。使えたらどうぐぶくろから1つへらす"""
        if item.use(target):
            self.items.remove(item)
            return True
        return False

    def gain_reward(self, exp, gold):
        say(f"{exp} ポイントの けいけんちと {gold}G を てにいれた！")
        self.gold = self.gold + gold
        for member in self.alive_members():
            member.gain_exp(exp)
