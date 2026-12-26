# ==============================================
# characters.py  キャラクターのクラス（グラフィック版）
#
#   Character（親クラス：味方も敵も共通）
#    ├─ Hero（味方の共通部分）
#    │    ├─ Warrior（戦士）
#    │    ├─ Mage（魔法使い）
#    │    └─ Priest（僧侶）
#    └─ Monster（敵の共通部分）
#         └─ Boss（ボス）
#
#   Skill（特技・魔法1つぶんの情報）
#
# ★ ポイント
#   ・__init__（コンストラクタ）は Character と Skill にだけ書いています。
#   ・子クラスは「新しいメソッドを追加」しているだけで、
#     親と同じ名前のメソッドを書き直す（オーバーライド）はしていません。
#   ・ターミナル版との違い：print() → say()、image（画像ファイル名）を追加。
# ==============================================
import random

from messages import say


class Skill:
    """特技・魔法1つぶんの情報"""

    def __init__(self, name, mp, target, description, icon):
        self.name = name                # 名前
        self.mp = mp                    # 使うMP
        self.target = target            # 誰に使うか（下の5種類）
        self.description = description  # 説明文
        self.icon = icon                # アイコンの画像ファイル名（なければ None）
        # target の種類
        #   "enemy"   … 敵1体     "enemies" … 敵全体
        #   "ally"    … 仲間1人   "allies"  … 仲間全員
        #   "fallen"  … 倒れた仲間1人


class Character:
    """味方・敵すべてのキャラクターの親クラス"""

    def __init__(self, name, image, max_hp, max_mp, attack, defense, speed, exp, gold):
        self.name = name          # 名前
        self.image = image        # 画像ファイル名（assets フォルダの中）
        self.max_hp = max_hp      # 最大HP
        self.hp = max_hp          # 今のHP
        self.max_mp = max_mp      # 最大MP
        self.mp = max_mp          # 今のMP
        self.attack = attack      # 攻撃力
        self.defense = defense    # 防御力
        self.speed = speed        # 素早さ
        self.exp = exp            # 経験値（敵は倒された時にくれる量）
        self.gold = gold          # お金（敵は倒された時にくれる量）
        self.level = 1            # レベル
        self.guarding = False     # 防御中かどうか
        self.weapon_name = "なし"  # 装備している武器
        self.weapon_power = 0     # 武器の強さ
        self.armor_name = "なし"   # 装備している防具
        self.armor_power = 0      # 防具の強さ
        self.heal_name = ""       # 自分を 回復する技の名前（敵が使う）
        self.heal_power = 0       # その技で 回復する量
        self.heal_count = 0       # その技を あと何回 使えるか

    def is_alive(self):
        """生きていれば True"""
        return self.hp > 0

    def take_damage(self, damage):
        """ダメージを受ける。実際に受けたダメージを返す"""
        if self.guarding:
            damage = damage // 2
        if damage < 1:
            damage = 1
        self.hp = self.hp - damage
        if self.hp < 0:
            self.hp = 0
        return damage

    def recover_hp(self, amount):
        """HPを amount 回復する（最大HPまで）。実際に回復した量を返す"""
        before = self.hp
        self.hp = self.hp + amount
        if self.hp > self.max_hp:
            self.hp = self.max_hp
        return self.hp - before

    def recover_mp(self, amount):
        """MPを amount 回復する（最大MPまで）。実際に回復した量を返す"""
        before = self.mp
        self.mp = self.mp + amount
        if self.mp > self.max_mp:
            self.mp = self.max_mp
        return self.mp - before

    def use_mp(self, cost):
        """MPを使う。足りなければ False"""
        if self.mp < cost:
            say(f"しかし MPが 足りない！")
            return False
        self.mp = self.mp - cost
        return True

    def calc_damage(self, target, rate):
        """攻撃力 × rate から、相手の防御力を引いたダメージを計算する"""
        damage = int(self.attack * rate) - target.defense // 2 + random.randint(-2, 2)
        if random.randint(1, 16) == 1:
            say("会心の一撃！")
            damage = int(self.attack * rate * 1.5)
        return damage

    def hit(self, target, rate):
        """相手にダメージを与える"""
        damage = self.calc_damage(target, rate)
        dealt = target.take_damage(damage)
        say(f"{target.name}に {dealt} のダメージ！")
        if not target.is_alive():
            say(f"{target.name}は 倒れた！")

    def normal_attack(self, target):
        """普通の攻撃（倍率 1.0）"""
        say(f"{self.name}の 攻撃！")
        self.hit(target, 1.0)

    def guard(self):
        """防御する（次の自分の番まで、受けるダメージが半分）"""
        self.guarding = True
        say(f"{self.name}は 身を守っている。")


# ----------------------------------------------
# 味方
# ----------------------------------------------
class Hero(Character):
    """味方の共通クラス。レベルアップの仕組みを追加する"""

    # ※ job_name() / skills() / use_skill() は Hero には書きません。
    #   Warrior / Mage / Priest がそれぞれ「追加」します。

    def next_level_exp(self):
        """次のレベルに必要な 経験値"""
        return self.level * self.level * 12

    def gain_exp(self, amount):
        """経験値を もらう。たまったらレベルアップ"""
        self.exp = self.exp + amount
        while self.exp >= self.next_level_exp():
            self.level_up()

    def level_up(self):
        """レベルを1つ上げて、HP・MP・攻撃力などを 増やす"""
        self.level = self.level + 1
        up_hp = self.max_hp // 8 + random.randint(2, 5)
        up_mp = self.max_mp // 8 + random.randint(1, 3)
        up_attack = self.attack // 10 + random.randint(1, 2)
        up_defense = self.defense // 10 + random.randint(1, 2)
        self.max_hp = self.max_hp + up_hp
        self.max_mp = self.max_mp + up_mp
        self.attack = self.attack + up_attack
        self.defense = self.defense + up_defense
        self.speed = self.speed + random.randint(0, 2)
        self.recover_hp(up_hp)
        self.recover_mp(up_mp)
        say(f"★ {self.name}は レベル{self.level}に あがった！")

    def full_recover(self):
        """HPとMPを 全回復する"""
        self.hp = self.max_hp
        self.mp = self.max_mp
        self.guarding = False


class Warrior(Hero):
    """戦士：力が強く、HPが多い"""

    def job_name(self):
        return "戦士"

    def skills(self):
        return [
            Skill("かぶとわり", 3, "enemy", "1体に大ダメージ", None),
            Skill("なぎはらい", 5, "enemies", "敵全体に攻撃", None),
        ]

    def power_slash(self, target):
        if not self.use_mp(3):
            return False
        say(f"{self.name}の かぶとわり！")
        self.hit(target, 1.8)
        return True

    def sweep(self, enemies):
        if not self.use_mp(5):
            return False
        say(f"{self.name}の なぎはらい！")
        for enemy in enemies:
            if enemy.is_alive():
                self.hit(enemy, 0.8)
        return True

    def use_skill(self, number, target, enemies, allies):
        """number 番目の特技を使う。行動したら True"""
        if number == 0:
            return self.power_slash(target)
        return self.sweep(enemies)


class Mage(Hero):
    """魔法使い：HPは少ないが、強い魔法を使う"""

    def job_name(self):
        return "魔法使い"

    def skills(self):
        return [
            Skill("ファイア", 4, "enemy", "1体に ほのおの魔法", None),
            Skill("サンダー", 8, "enemies", "敵全体に かみなりの魔法", None),
        ]

    def magic_damage(self, target, power):
        damage = power + self.level * 3 + random.randint(0, 4) - target.defense // 4
        dealt = target.take_damage(damage)
        say(f"{target.name}に {dealt} のダメージ！")
        if not target.is_alive():
            say(f"{target.name}は 倒れた！")

    def fire(self, target):
        if not self.use_mp(4):
            return False
        say(f"{self.name}は ファイアを となえた！")
        self.magic_damage(target, 16)
        return True

    def thunder(self, enemies):
        if not self.use_mp(8):
            return False
        say(f"{self.name}は サンダーを となえた！")
        for enemy in enemies:
            if enemy.is_alive():
                self.magic_damage(enemy, 12)
        return True

    def use_skill(self, number, target, enemies, allies):
        if number == 0:
            return self.fire(target)
        return self.thunder(enemies)


class Priest(Hero):
    """僧侶：仲間を回復・復活させる"""

    def job_name(self):
        return "僧侶"

    def skills(self):
        return [
            Skill("ヒール", 3, "ally", "仲間1人のHPを回復", None),
            Skill("いのり", 7, "allies", "仲間全員のHPを回復", None),
            Skill("リバイブ", 12, "fallen", "倒れた仲間を復活", None),
        ]

    def heal(self, ally):
        if not self.use_mp(3):
            return False
        healed = ally.recover_hp(25 + self.level * 4)
        say(f"{self.name}は ヒールを となえた！ {ally.name}の HPが {healed} 回復。")
        return True

    def pray(self, allies):
        if not self.use_mp(7):
            return False
        say(f"{self.name}は いのりを ささげた！ みんなの HPが 回復した。")
        for ally in allies:
            if ally.is_alive():
                ally.recover_hp(15 + self.level * 3)
        return True

    def revive(self, ally):
        if not self.use_mp(12):
            return False
        ally.hp = ally.max_hp // 2
        say(f"{self.name}は リバイブを となえた！ {ally.name}が 生き返った！")
        return True

    def use_skill(self, number, target, enemies, allies):
        if number == 0:
            return self.heal(target)
        if number == 1:
            return self.pray(allies)
        return self.revive(target)


# ----------------------------------------------
# 敵
# ----------------------------------------------
class Monster(Character):
    """敵の共通クラス。特技と行動を追加する"""

    def set_skill(self, skill_name, skill_rate, skill_chance, skill_all):
        """skill_rate: 倍率 / skill_chance: 使う確率(%) / skill_all: 全体攻撃なら True"""
        self.skill_name = skill_name
        self.skill_rate = skill_rate
        self.skill_chance = skill_chance
        self.skill_all = skill_all

    def set_heal(self, heal_name, heal_power, heal_count):
        """自分を 回復する技を 覚える。heal_power: 回復する量 / heal_count: 1回の戦闘で 使える回数"""
        self.heal_name = heal_name
        self.heal_power = heal_power
        self.heal_count = heal_count

    def wants_heal(self):
        """HPが 半分より 減って、回復の技が 残っていれば、2回に1回 True"""
        return self.heal_count > 0 and self.hp * 2 < self.max_hp and random.randint(1, 2) == 1

    def heal_self(self):
        """攻撃の かわりに 自分の HPを 回復する（1ターン 使う）"""
        self.heal_count = self.heal_count - 1
        healed = self.recover_hp(self.heal_power)
        say(f"{self.name}の {self.heal_name}！ HPが {healed} 回復した。")

    def act(self, members):
        """敵の行動。members は生きている味方のリスト"""
        if self.wants_heal():
            self.heal_self()
        elif random.randint(1, 100) <= self.skill_chance:
            say(f"{self.name}の {self.skill_name}！")
            if self.skill_all:
                for member in members:
                    self.hit(member, self.skill_rate)
            else:
                self.hit(random.choice(members), self.skill_rate)
        else:
            self.normal_attack(random.choice(members))


class Boss(Monster):
    """ボス：Monster の力はそのままに、せりふを追加する"""

    def set_lines(self, intro, angry_line, last_words):
        self.intro = intro
        self.angry_line = angry_line
        self.last_words = last_words

    def is_angry(self):
        """HPが 半分より 減ったら True（1ターンに 2回 行動する）"""
        return self.is_alive() and self.hp <= self.max_hp // 2

    def speak_angry(self):
        say(f"{self.name}「{self.angry_line}」")

    def speak_intro(self):
        say(f"{self.name}「{self.intro}」")

    def speak_last_words(self):
        say(f"{self.name}「{self.last_words}」")
