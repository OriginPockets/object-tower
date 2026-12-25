# ==============================================
# blanks.py  コーディングの試練の「穴うめ」のひな形（先生用）
#
#   ＿1＿ ＿2＿ … が 穴。HINTS の 同じ番号の 説明が、画面の下に 出る。
#   guided(lesson) … 穴うめの文章 / hint(lesson, number) … 穴の説明
#
#   問題を かえたいときは、下の 文章の 穴と、説明の リストを 直す。
#   （説明は 穴1、穴2 … の 順番に ならべる）
# ==============================================
import re

HOLE = re.compile(r"＿(\d+)＿|＿＿＿")


# ---------- 試練1：職業 ----------
# 職業ごとの ちがい：(お手本の技, 倍率, アイコン), (自分で作る技のMP, だれに, 説明, 技の名前の例, アイコンの例)
JOBS = {
    "thief": (("ぬすみぎり", 1.3, "skill_thief_steal.png"), (3, "enemy", "1体に大ダメージ", "かげうち", "かげうち")),
    "monk": (("せいけんづき", 1.3, "skill_monk_punch.png"), (3, "enemy", "1体に大ダメージ", "ばくれつけん", "気の一撃")),
    "archer": (("ねらいうち", 1.3, "skill_archer_aim.png"), (5, "enemies", "敵全体をこうげき", "矢の雨", "矢の雨")),
    "knight": (("せいなる一撃", 1.3, "skill_knight_light.png"), (3, "ally", "仲間1人を回復", "まもりの光", "聖なる盾")),
    "bard": (("かぜの歌", 1.3, "skill_bard_wind.png"), (5, "allies", "仲間全員を回復", "いやしの歌", "ハート")),
}

JOB_BODY = {
    "enemy": """            self.hit(＿7＿, ＿8＿)
""",
    "enemies": """            for enemy in ＿7＿:
                self.hit(enemy, ＿8＿)
""",
    "ally": """            ＿7＿.recover_hp(＿8＿)
""",
    "allies": """            for ally in ＿7＿:
                if ally.is_alive():
                    ally.recover_hp(＿8＿)
""",
}

JOB_BODY_HINTS = {
    "enemy": ["こうげきする あいて。use_skill の引数の中の「えらんだ相手」→ target",
              "ダメージの倍率（数字）。1.5 から 2.4 くらい"],
    "enemies": ["敵の リスト。use_skill の引数の中から えらぶ → enemies（s が つく ほう）",
                "敵1体ずつへの 倍率（数字）。0.8 から 2.0 くらい"],
    "ally": ["回復する 仲間。use_skill の引数の中の「えらんだ相手」→ target",
             "回復する HPの 量（数字）。20 から 40 くらい"],
    "allies": ["仲間の リスト。use_skill の引数の中から えらぶ → allies",
               "1人ずつ 回復する HPの 量（数字）。10 から 25 くらい"],
}


def job_text(job):
    sample, mine = JOBS[job.key]
    return f'''# {job.job_name}の クラスを つくろう！（継承）
#  ＿ の 穴を うめると 完成。Tab キーで つぎの 穴へ。

class {job.class_name}(＿1＿):
    def job_name(self):
        return "＿2＿"

    def skills(self):
        return [
            Skill("{sample[0]}", 2, "enemy", "お手本の技",
                  "{sample[2]}"),
            Skill("＿3＿", {mine[0]}, "{mine[1]}", "{mine[2]}",
                  ＿4＿),
        ]

    def use_skill(self, number, target, enemies, allies):
        # 0番の技（お手本）
        if number == 0:
            if not self.use_mp(2):
                return False
            say(f"{{self.name}}の {sample[0]}！")
            self.hit(target, {sample[1]})
            return True

        # 1番の技（お手本を まねして うめよう）
        if number == 1:
            if not self.use_mp(＿5＿):
                return False
            say(f"{{self.name}}の ＿6＿！")
{JOB_BODY[mine[1]]}            return ＿9＿
        return False
'''


def job_hints(job):
    sample, mine = JOBS[job.key]
    return [
        "親クラスの 名前。味方の キャラは みんな Hero を 継承する",
        f"職業の 名前（例：{job.job_name}）",
        f"自分で 考えた 技の 名前（例：{mine[3]}）",
        f"技の アイコン。ここに カーソルを おいて、右の「{mine[4]}」などを クリックすると 入る",
        f"使う MP。上の skills で この技に 書いてある 数字と 同じ → {mine[0]}",
        "メッセージに 出す 技の 名前（さっき つけた 名前）",
    ] + JOB_BODY_HINTS[mine[1]] + [
        "技が 使えたことを 知らせる 値。お手本の 最後の return と 同じ → True",
    ]


# ---------- 試練2：転職 ----------
PROMOTIONS = {
    "promote_warrior": ("self.hit(target, ＿6＿)", "2回目の こうげきの 倍率（数字）。0.5 から 0.8 くらい",
                        "1回目の こうげきの 倍率（数字）。0.5 から 0.8 くらい", "れんぞくぎり"),
    "promote_mage": ("self.recover_mp(＿6＿)", "こうげきの あとで 回復する 自分の MP（数字）。1 から 5 くらい",
                     "こうげきの 倍率（数字）。1.0 から 1.5 くらい", "まりょくの つえ"),
    "promote_priest": ("self.recover_hp(＿6＿)", "こうげきの あとで 回復する 自分の HP（数字）。5 から 15 くらい",
                       "こうげきの 倍率（数字）。1.0 から 1.5 くらい", "いのりの 一撃"),
}


def promotion_text(lesson):
    return f'''# 転職の試練：{lesson.new_job}に なろう！（オーバーライド）
#  オーバーライド … 親に ある メソッドを、同じ名前で 書きなおす。
#  書かなかった skills・use_skill は 親から 受けつぐ。

class {lesson.class_name}(＿1＿):
    def job_name(self):
        return "＿2＿"

    def ＿3＿(self, target):
        say(f"{{self.name}}の ＿4＿！")
        self.hit(target, ＿5＿)
        {PROMOTIONS[lesson.key][0]}
'''


def promotion_hints(lesson):
    line, last, rate, name = PROMOTIONS[lesson.key]
    return [
        f"親クラスの 名前。今の職業の クラス → {lesson.parent.__name__}",
        f"新しい 職業の 名前（例：{lesson.new_job}）",
        "書きなおす メソッドの 名前。「ふつうのこうげき」→ normal_attack",
        f"新しい こうげきの 名前（例：{name}）",
        rate,
        last,
    ]


# ---------- 試練3〜7 ----------
TEXTS = {}
HINTS = {}

TEXTS["magic_sword"] = '''# 魔法剣の試練（カプセル化 ＋ 継承）
#  super()  … 親クラスの メソッドを 呼ぶ
#  self.__変数 … 外から さわれない「非公開」の変数（_ は2つ）

class MagicSword(＿1＿):
    def __init__(self, name, image, price, power, description,
                 element):
        ＿2＿.__init__(name, image, price, power, description)
        self.__element = element
        self.＿3＿ = 1

    # ゲッター：中身を 読むだけの メソッド
    def element(self):
        return self.__element

    def level(self):
        return ＿4＿

    # きたえる：レベル5まで
    def forge(self):
        if self.__level >= ＿5＿:
            return False
        self.__level = self.__level + 1
        self.power = self.power + ＿6＿
        return ＿7＿

    # そうび：親の そうびを してから、メッセージを 足す
    def equip(self, hero):
        super().＿8＿(hero)
        say(f"{self.name}に {self.__element}の力が やどる！")
'''
HINTS["magic_sword"] = [
    "親クラスの 名前。魔法剣は 武器の なかま → Weapon",
    "親クラスの __init__ を 呼ぶための ことば → super()（かっこも 書く）",
    "きたえた回数を 入れる 非公開の変数。上の __element を まねする → __level",
    "今の レベルを 返す。非公開の変数を 読む → self.__level",
    "きたえられる 上限の レベル（数字）→ 5",
    "1回 きたえると ふえる こうげき力（数字）→ 3",
    "きたえられたことを 知らせる 値 → True",
    "親クラスの「そうびする」メソッドの 名前。この メソッドと 同じ 名前 → equip",
]

TEXTS["charms"] = '''# お守りの試練（ポリモーフィズム）
#  同じ effect() を 呼ぶだけで、お守りごとに ちがう 効果が 出る。

class HealCharm(Charm):
    def effect(self, allies, enemies):
        say(f"{self.name}が あたたかく 光った！")
        for ally in allies:
            ally.recover_hp(＿1＿)


class ManaCharm(＿2＿):
    def ＿3＿(self, allies, enemies):
        say(f"{self.name}が 青く 光った！")
        for ally in allies:
            ally.recover_mp(＿4＿)


class ThunderCharm(Charm):
    def effect(self, allies, enemies):
        say(f"{self.name}から いなずまが 走った！")
        for enemy in ＿5＿:
            enemy.take_damage(＿6＿)


# お守りぶくろ：お守りを リストで 持つ
class CharmBag:
    def __init__(self):
        self.charms = [
            HealCharm("いやしのお守り", "skill_bard_heart.png"),
            ManaCharm("まりょくのお守り", ＿7＿),
            ＿8＿("いかずちのお守り", "star.png"),
        ]

    def activate_all(self, allies, enemies):
        for charm in self.charms:
            charm.＿9＿(allies, enemies)
'''
HINTS["charms"] = [
    "仲間が 回復する HP（数字）。3 から 20 くらい",
    "親クラスの 名前。上の HealCharm と 同じ → Charm",
    "オーバーライドする メソッドの 名前。上の HealCharm と 同じ → effect",
    "仲間が 回復する MP（数字）。1 から 5",
    "いなずまを あてる 相手の リスト。引数の中から えらぶ → enemies",
    "敵1体への ダメージ（数字）。5 から 25",
    "お守りの 画像。ここに カーソルを おいて、右の 画像を クリックすると 入る",
    "いなずまの お守りを 作る クラスの 名前 → ThunderCharm",
    "どの お守りにも ある、効果を 出す メソッドの 名前 → effect",
]

TEXTS["abstract_charms"] = '''# 進化した お守りの試練（抽象クラス）
#  @abstractmethod … 子クラスが「かならず 書く」メソッドの 印
#  書きわすれると、オブジェクトを 作るときに エラーで 気づける。

from abc import ABC, abstractmethod


class AbstractCharm(＿1＿):
    def __init__(self, name, icon):
        self.name = name
        self.icon = icon

    @abstractmethod
    def message(self):
        pass

    @＿2＿
    def effect(self, allies, enemies):
        pass

    # ふつうの メソッド：どの お守りも 同じ 流れで 動く
    def activate(self, allies, enemies):
        say(self.message())
        self.＿3＿(allies, enemies)


class HealCharm(AbstractCharm):
    def message(self):
        return f"{self.name}が あたたかく 光った！"

    def effect(self, allies, enemies):
        for ally in allies:
            ally.recover_hp(15)


class ManaCharm(＿4＿):
    def message(self):
        return f"{self.name}が ＿5＿！"

    def effect(self, allies, enemies):
        for ally in allies:
            ally.recover_mp(＿6＿)


class ThunderCharm(AbstractCharm):
    def ＿7＿(self):
        return f"{self.name}から いなずまが 走った！"

    def effect(self, allies, enemies):
        for enemy in enemies:
            enemy.take_damage(＿8＿)


class CharmBag:
    def __init__(self):
        self.charms = [
            HealCharm("いやしのお守り", "skill_bard_heart.png"),
            ManaCharm("まりょくのお守り", "skill_bard_song.png"),
            ThunderCharm("いかずちのお守り", "star.png"),
        ]

    def activate_all(self, allies, enemies):
        for charm in self.charms:
            charm.＿9＿(allies, enemies)
'''
HINTS["abstract_charms"] = [
    "抽象クラスに するために 継承する もの。上で import した → ABC",
    "「子クラスが かならず 書く」印。上の message と 同じ → abstractmethod",
    "ことばを 出したあとに 呼ぶ メソッド。お守りの 効果 → effect",
    "親クラスの 名前。上の HealCharm と 同じ → AbstractCharm",
    "お守りが 発動したときの ことば（例：青く 光った）",
    "仲間が 回復する MP（数字）。1 から 6",
    "かならず 書く 約束の メソッドの うち、ことばを 返す ほう → message",
    "敵1体への ダメージ（数字）。5 から 35",
    "ことばと 効果を まとめて 動かす メソッドの 名前 → activate",
]

TEXTS["ultimate"] = '''# 必殺技の試練（デコレーター）
#  デコレーター … メソッドの 上に @名前 と 書いて、働きを つけ足す。
#  @property   … メソッドを 変数のように 読めるように する。

def announce(func):
    def wrapper(self, user, enemies):
        say(f"{user.name}の 必殺技！ {self.name}！！")
        ＿1＿(self, user, enemies)
    return ＿2＿


class Ultimate:
    def __init__(self):
        self.name = "＿3＿"
        self.__gauge = 0

    # 技.gauge と 書くと 読める
    @＿4＿
    def gauge(self):
        return self.__gauge

    # 技.gauge = 50 と 書くと ここが 動く
    @gauge.setter
    def gauge(self, value):
        self.__gauge = max(0, min(＿5＿, value))

    @property
    def ready(self):
        return self.__gauge >= ＿6＿

    @＿7＿
    def strike(self, user, enemies):
        for enemy in enemies:
            user.hit(enemy, ＿8＿)
'''
HINTS["ultimate"] = [
    "もとの 関数を 呼ぶ。announce が 受けとった 引数の 名前 → func",
    "新しく 作った 関数を 返す。かっこは つけない → wrapper",
    "自分で 考えた 必殺技の 名前（例：スターバースト）",
    "変数のように 読めるように する デコレーター → property",
    "ゲージの 上限（数字）→ 100",
    "必殺技が 使える ゲージの 量（数字）→ 100",
    "上で 自分で作った デコレーターの 名前 → announce",
    "敵1体への ダメージの 倍率（数字）。2.0 から 3.5",
]

TEXTS["arena_final"] = '''# 闘技場チャレンジ（オブジェクト指向の 総まとめ）
#  自分の まものを 設計して、闘技場で 戦おう！

from abc import ABC, abstractmethod


# 自分の デコレーター（試練6）
def announce(func):
    def wrapper(self, members):
        say(f"―― {self.name}の いかりが ばくはつ！ ――")
        ＿1＿(self, members)
    return wrapper


# まものの 親クラス（抽象クラス：試練5）
class ArenaMonster(Monster, ＿2＿):
    def __init__(self, name, image, hp, attack, defense, speed,
                 rank):
        ＿3＿.__init__(name, image, hp, 0, attack, defense,
                         speed, rank * 10, rank * 15)
        self.set_skill("ひっかき", 1.3, 20, False)
        self.__rage = 0

    @property
    def rage(self):
        return ＿4＿

    # いかりを ふやす（0 から 100 の 間）
    def add_rage(self, amount):
        self.__rage = max(0, min(100, self.__rage + ＿5＿))

    # ダメージを うけると いかりが たまる（試練2）
    def take_damage(self, damage):
        dealt = super().take_damage(damage)
        self.add_rage(＿6＿)
        return dealt

    @＿7＿
    def special(self, members):
        pass

    # いかりが たまったら 必殺技、ふだんは 親と 同じ 行動
    def act(self, members):
        if self.rage >= 50:
            self.＿8＿(members)
            self.add_rage(-50)
        else:
            super().act(members)


class FireLizard(ArenaMonster):
    @announce
    def special(self, members):
        for member in members:
            self.hit(member, 0.8)


class RockGolem(＿9＿):
    def special(self, members):
        say(f"{self.name}は 岩を なげつけた！")
        self.hit(members[0], ＿10＿)


# 闘技場は まものを「持つ」（コンポジション）
class Arena:
    def __init__(self):
        self.__monsters = [
            FireLizard("＿11＿", "goblin.png", 120, 18, 8, 9, 3),
            RockGolem("ゴーレム", "golem.png", 150, 20, 12, 4, 4),
        ]

    def monsters(self):
        return self.__monsters

    def title(self):
        return "＿12＿"
'''
HINTS["arena_final"] = [
    "もとの 関数を 呼ぶ。announce が 受けとった 引数の 名前 → func",
    "抽象クラスに するために、もう1つ 継承する もの → ABC",
    "親クラスの __init__ を 呼ぶための ことば → super()（かっこも 書く）",
    "今の いかりを 返す。非公開の変数を 読む → self.__rage",
    "いかりを どれだけ ふやすか。引数の 名前 → amount",
    "うけたダメージの ぶん いかりが たまる → dealt（10 などの 数字でも よい）",
    "「子クラスが かならず 書く」印 → abstractmethod",
    "いかりが たまったときに 呼ぶ 必殺技の メソッド → special",
    "親クラスの 名前。上の FireLizard と 同じ → ArenaMonster",
    "岩の ダメージの 倍率（数字）。1.0 から 2.0 くらい",
    "まものの 名前を つけよう（例：ほのおトカゲ）",
    "闘技場の 名前を つけよう（例：ほのおの闘技場）",
]


# ---------- 使うところ ----------
def guided(lesson):
    """lesson の 穴うめの文章"""
    if lesson.key in JOBS:
        return job_text(lesson.job)
    if lesson.key in PROMOTIONS:
        return promotion_text(lesson)
    return TEXTS[lesson.key]


def hints(lesson):
    if lesson.key in JOBS:
        return job_hints(lesson.job)
    if lesson.key in PROMOTIONS:
        return promotion_hints(lesson)
    return HINTS[lesson.key]


def hint(lesson, number):
    """number 番の 穴の説明（ヒント画面から 写した ＿＿＿ なら None）"""
    texts = hints(lesson)
    if number is None or not 1 <= number <= len(texts):
        return "ここを うめよう"
    return texts[number - 1]


def find_holes(lines):
    """のこっている 穴の リスト：[行, はじまり, おわり, 番号]"""
    found = []
    for row in range(len(lines)):
        for match in HOLE.finditer(lines[row]):
            number = int(match.group(1)) if match.group(1) else None
            found.append([row, match.start(), match.end(), number])
    return found
