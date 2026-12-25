# ==============================================
# battle.py  1回の戦闘のデータ（グラフィック版）
#   画面の動き（誰の番か・クリック）は scenes.py の BattleScene が担当します。
#   ここには「戦闘のルール」だけを書いています。
# ==============================================
import random

from messages import say


class Battle:
    def __init__(self, party, enemies, can_escape):
        self.party = party            # Party のインスタンス
        self.enemies = enemies        # Monster のインスタンスのリスト
        self.can_escape = can_escape  # 逃げられる戦闘なら True
        self.turn = 1
        self.start_stats = []         # 戦闘が 始まったときの [キャラ, 攻撃, 防御, 素早さ]
        for character in party.members + enemies:
            self.start_stats.append([character, character.attack, character.defense, character.speed])

    def alive_enemies(self):
        alive = []
        for enemy in self.enemies:
            if enemy.is_alive():
                alive.append(enemy)
        return alive

    def limit_stats(self):
        """特技で 上げ下げした 能力は、はじめの値の プラスマイナス 30% まで"""
        for row in self.start_stats:
            character = row[0]
            character.attack = self.limited(character.attack, row[1])
            character.defense = self.limited(character.defense, row[2])
            character.speed = self.limited(character.speed, row[3])

    def limited(self, value, start):
        width = max(3, start * 30 // 100)
        return max(start - width, min(start + width, value))

    def restore_stats(self):
        """戦闘が 終わったら、仲間の 能力を 元に 戻す（レベルアップの前に 呼ぶ）"""
        for row in self.start_stats:
            row[0].attack = row[1]
            row[0].defense = row[2]
            row[0].speed = row[3]

    def is_won(self):
        return len(self.alive_enemies()) == 0

    def is_lost(self):
        return self.party.is_wiped_out()

    def try_escape(self):
        """逃げる。素早さが高いほど成功しやすい"""
        if not self.can_escape:
            say("この戦いからは 逃げられない！")
            return False
        my_speed = 0
        for member in self.party.alive_members():
            my_speed = my_speed + member.speed
        my_speed = my_speed // len(self.party.alive_members())
        enemy_speed = 0
        for enemy in self.alive_enemies():
            enemy_speed = enemy_speed + enemy.speed
        enemy_speed = enemy_speed // len(self.alive_enemies())
        say("みんなは 逃げだした！")
        if random.randint(1, 100) <= 50 + (my_speed - enemy_speed) * 5:
            say("うまく 逃げきれた！")
            return True
        say("しかし 回り込まれてしまった！")
        return False

    def give_reward(self):
        """勝ったときのご褒美"""
        self.restore_stats()
        total_exp = 0
        total_gold = 0
        for enemy in self.enemies:
            total_exp = total_exp + enemy.exp
            total_gold = total_gold + enemy.gold
        say("魔物たちを やっつけた！")
        self.party.gain_reward(total_exp, total_gold)
        for member in self.party.members:
            member.guarding = False
