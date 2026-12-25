# ==============================================
# dungeon.py  ダンジョン（グラフィック版）
#   Floor / Dungeon
# ==============================================
import random

from messages import say


class Floor:
    """ダンジョンの1つの階"""

    def __init__(self, name, steps, encounter_rate, treasure_rate, description, background, hall):
        self.name = name
        self.steps = steps                    # 階段までの歩数
        self.encounter_rate = encounter_rate  # 敵に出会う確率（％）
        self.treasure_rate = treasure_rate    # 宝箱の確率（％）
        self.description = description
        self.background = background          # 移動しているときの 背景（階段）
        self.hall = hall                      # 戦うときの 背景（広間）


class Dungeon:
    def __init__(self, name, floors):
        self.name = name
        self.floors = floors   # Floor のインスタンスのリスト
        self.floor_index = 0   # 今いる階（0 が1階目）
        self.position = 0      # 今の階で何歩すすんだか

    def current_floor(self):
        return self.floors[self.floor_index]

    def is_last_floor(self):
        return self.floor_index == len(self.floors) - 1

    def enter(self):
        self.position = 0
        floor = self.current_floor()
        say(f"――{self.name} {floor.name}――  {floor.description}")

    def go_up(self):
        self.floor_index = self.floor_index + 1
        self.enter()

    def walk(self):
        """1歩すすむ。"stairs" / "boss" / "battle" / "treasure" / "nothing" を返す"""
        floor = self.current_floor()
        self.position = min(self.position + 1, floor.steps)
        if self.position >= floor.steps:
            if self.is_last_floor():
                return "boss"
            return "stairs"
        dice = random.randint(1, 100)
        if dice <= floor.encounter_rate:
            return "battle"
        if dice <= floor.encounter_rate + floor.treasure_rate:
            return "treasure"
        return "nothing"
