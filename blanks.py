# ==============================================
# blanks.py  コーディングの試練の「穴埋め」のひな形（先生用）
#
#   ＿1＿ ＿2＿ … が 穴。HINTS の 同じ番号の 説明が、画面の下に 出る。
#   guided(lesson, level) … 穴うめの文章 / hint(lesson, level, number) … 穴の説明
#
#   進むほど 自分で 書く量が 増える：
#     試練1    1人目 言葉 → 2人目 1行ずつ → 3人目 メソッドごと → 4人目から 全部
#     試練2〜6 1行ずつ → メソッドごと → クラスごと と 穴が 大きくなる
#     試練7    全部 自分で 書く（穴うめは なし）
#
#   問題を かえたいときは、下の 文章の 穴と、説明の リストを 直す。
#   （説明は 穴1、穴2 … の 順番に 並べる）
# ==============================================
import re

HOLE = re.compile(r"＿(\d+)＿|＿＿＿")


# ---------- 試練1：職業 ----------
# 職業ごとの 違い
#   お手本の技   (名前, アイコン, 説明, 効果の コード)  … MPは 2、敵1体に 使う
#   自分で作る技 (MP, 誰に, 説明, 名前の例, アイコンの例, 効果の 形)
JOBS = {
    # 盗賊：体力を ぬすむ
    "thief": (("ぬすみぎり", "skill_thief_steal.png", "切って HPをぬすむ", """
say(f"{self.name}の ぬすみぎり！")
self.hit(target, 1.3)
say("すばやく 体力を ぬすんだ！")
self.recover_hp(6)
"""), (3, "enemy", "影から 急所をつく", "かげうち", "かげうち", "enemy")),
    # 武闘家：小細工なしの 強い 一撃
    "monk": (("せいけんづき", "skill_monk_punch.png", "強い 拳の一撃", """
say(f"{self.name}は 腰を 落として かまえた！")
say("せいけんづき！")
self.hit(target, 1.8)
"""), (3, "enemy", "すばやく 2回攻撃", "ばくれつけん", "気の一撃", "twice")),
    # 弓使い：ときどき 急所に 当たる
    "archer": (("ねらいうち", "skill_archer_aim.png", "急所なら 大ダメージ", """
say(f"{self.name}の ねらいうち！")
if random.randint(1, 100) <= 30:
    say("急所に 当たった！")
    self.hit(target, 2.4)
else:
    self.hit(target, 1.3)
"""), (5, "enemies", "敵全員に 矢の雨", "矢の雨", "矢の雨", "enemies")),
    # 聖騎士：攻撃しながら 守りを かためる
    "knight": (("せいなる一撃", "skill_knight_light.png", "攻撃して 防御アップ", """
say(f"{self.name}の せいなる一撃！")
self.hit(target, 1.3)
say("聖なる光が 体を 守る！")
self.defense = self.defense + 2
"""), (3, "ally", "光で 1人を回復", "まもりの光", "聖なる盾", "ally")),
    # 吟遊詩人：敵の 力を 弱める
    "bard": (("かぜの歌", "skill_bard_wind.png", "敵の 攻撃を下げる", """
say(f"{self.name}の かぜの歌！")
say(f"{target.name}の 力が 弱まった！")
target.attack = target.attack - 2
self.hit(target, 1.2)
"""), (5, "allies", "歌で 全員を回復", "いやしの歌", "いやしの歌", "allies")),
}


def sample_code(job):
    """お手本の技の 効果の コード（use_skill の 中の 字下げに そろえる）"""
    lines = JOBS[job.key][0][3].strip().split("\n")
    return "\n".join("            " + line for line in lines)


JOB_BODY = {
    "enemy": """            self.hit(＿7＿, ＿8＿)
""",
    "twice": """            for count in range(2):
                if target.is_alive():
                    self.hit(＿7＿, ＿8＿)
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
    "enemy": ["攻撃する 相手。use_skill の引数の中の「選んだ相手」→ target",
              "ダメージの倍率（数字）。1.5 から 2.4 くらい"],
    "twice": ["攻撃する 相手。use_skill の引数の中の「選んだ相手」→ target",
              "1回ぶんの 倍率（数字）。2回 当たるので 0.8 から 1.1 くらい"],
    "enemies": ["敵の リスト。use_skill の引数の中から 選ぶ → enemies（s が つく ほう）",
                "敵1体ずつへの 倍率（数字）。0.8 から 2.0 くらい"],
    "ally": ["回復する 仲間。use_skill の引数の中の「選んだ相手」→ target",
             "回復する HPの 量（数字）。20 から 40 くらい"],
    "allies": ["仲間の リスト。use_skill の引数の中から 選ぶ → allies",
               "1人ずつ 回復する HPの 量（数字）。10 から 25 くらい"],
}


def job_words(job):
    """1人目：言葉を 埋める"""
    sample, mine = JOBS[job.key]
    return f'''# {job.job_name}の クラスを 作ろう！（継承）
#  ＿ の 穴を 埋めると 完成。Tab キーで 次の 穴へ。

class {job.class_name}(＿1＿):
    def job_name(self):
        return "＿2＿"

    def skills(self):
        return [
            Skill("{sample[0]}", 2, "enemy", "{sample[2]}",
                  "{sample[1]}"),
            Skill("＿3＿", {mine[0]}, "{mine[1]}", "{mine[2]}",
                  ＿4＿),
        ]

    def use_skill(self, number, target, enemies, allies):
        # 0番の技（お手本：{sample[2]}）
        if number == 0:
            if not self.use_mp(2):
                return False
{sample_code(job)}
            return True

        # 1番の技（お手本を 真似して 埋めよう）
        if number == 1:
            if not self.use_mp(＿5＿):
                return False
            say(f"{{self.name}}の ＿6＿！")
{JOB_BODY[mine[5]]}            return ＿9＿
        return False
'''


def job_words_hints(job):
    sample, mine = JOBS[job.key]
    return [
        "親クラスの 名前。味方の キャラは みんな Hero を 継承する",
        f"職業の 名前（例：{job.job_name}）",
        f"自分で 考えた 技の 名前（例：{mine[3]}）",
        f"技の アイコン。ここに カーソルを おいて、右の「{mine[4]}」などを クリックすると 入る",
        f"使う MP。上の skills で この技に 書いてある 数字と 同じ → {mine[0]}",
        "メッセージに 出す 技の 名前（さっき つけた 名前）",
    ] + JOB_BODY_HINTS[mine[5]] + [
        "技が 使えたことを 知らせる 値。お手本の 最後の return と 同じ → True",
    ]


# 自分で作る技の 中身の 書きかた（2人目・3人目の説明）
JOB_ACTION = {
    "enemy": "選んだ相手（target）を 攻撃 → self.hit(target, 1.5 から 2.4 くらいの倍率)",
    "twice": "選んだ相手（target）を 2回 攻撃 → for count in range(2): と 書いて、次の行で self.hit(target, 0.8 から 1.1 くらいの倍率)",
    "enemies": "敵 全員を 攻撃 → for enemy in enemies: と 書いて、次の行で self.hit(enemy, 0.8 から 2.0 くらいの倍率)",
    "ally": "選んだ仲間（target）を 回復 → target.recover_hp(20 から 40 くらいの量)",
    "allies": "仲間 全員を 回復 → for ally in allies: と 書いて、次の行で ally.recover_hp(10 から 25 くらいの量)",
}


def job_sample(job):
    """0番の技（お手本）の 部分"""
    sample, mine = JOBS[job.key]
    return f'''        # 0番の技（お手本：{sample[2]}）
        if number == 0:
            if not self.use_mp(2):
                return False
{sample_code(job)}
            return True
'''


def job_lines(job):
    """2人目：1行ずつ 書く"""
    sample, mine = JOBS[job.key]
    return f'''# {job.job_name}の クラスを 作ろう！（継承）
#  こんどは 1行ずつ 自分で 書こう。Tab キーで 次の 穴へ。

＿1＿
    def job_name(self):
        ＿2＿

    def skills(self):
        return [
            Skill("{sample[0]}", 2, "enemy", "{sample[2]}",
                  "{sample[1]}"),
            ＿3＿
        ]

    def use_skill(self, number, target, enemies, allies):
{job_sample(job)}
        # 1番の技（{mine[2]}）
        if number == 1:
            if not self.use_mp({mine[0]}):
                ＿4＿
            ＿5＿
            ＿6＿
            ＿7＿
        return False
'''


def job_lines_hints(job):
    sample, mine = JOBS[job.key]
    return [
        f"クラスの 1行目。名前は {job.class_name}、親クラスは Hero。最後の コロン（:）も 忘れずに",
        f"職業の 名前を 返す。return のあとに \"{job.job_name}\"（文字列は \" で かこむ）",
        f"2つ目の 特技。Skill(\"技の名前\", {mine[0]}, \"{mine[1]}\", \"{mine[2]}\", アイコン), の 形。アイコンは 右の 画像を クリック",
        "MPが 足りなかったときに 返す 値。お手本の 同じ ところを 見よう",
        "メッセージ欄に 技の 名前を 出す。お手本の say(…) を 真似しよう",
        JOB_ACTION[mine[5]],
        "技が 使えたことを 知らせる。お手本の 最後の 行と 同じ",
    ]


def job_methods(job):
    """3人目：メソッドを まるごと 書く"""
    sample, mine = JOBS[job.key]
    return f'''# {job.job_name}の クラスを 作ろう！（継承）
#  こんどは メソッドを まるごと 自分で 書こう。
#  1つの 穴に 何行 書いても いい（Enter で 次の行）。

＿1＿
    # job_name(self) … 職業の 名前を 返す
    ＿2＿

    # skills(self) … Skill を 2つ 入れた リストを 返す
    #   0番 "{sample[0]}"（MP2・敵1体・{sample[2]}）
    #   1番 自分で 考えた 技（MP{mine[0]}・{mine[2]}）
    ＿3＿

    def use_skill(self, number, target, enemies, allies):
{job_sample(job)}
        # 1番の技を、お手本と 同じ 形で 全部 書こう
        ＿4＿
        return False
'''


def job_methods_hints(job):
    sample, mine = JOBS[job.key]
    return [
        f"クラスの 1行目。名前は {job.class_name}。親クラスは これまでの 仲間と 同じ",
        "def で 始まる 1行と、return の 1行。引数は self だけ",
        f"def の 次に return [ … ]。中に Skill(名前, MP, 誰に, 説明, アイコン) を 2つ。誰には \"enemy\" と \"{mine[1]}\"。アイコンは 右の 画像を クリック",
        f"if number == 1: から はじめて、MPを 使う → say → 効果 → return True。効果は {JOB_ACTION[mine[5]]}",
    ]


# ---------- 試練2：転職 ----------
# 職業ごとの 違い：新しい 攻撃の 名前の 例, 1回目の 攻撃, そのあとの 1行
PROMOTIONS = {
    "promote_warrior": ("れんぞくぎり",
                        "1回目の 攻撃 → self.hit(target, 倍率)。倍率は 0.5 から 0.8 くらい",
                        "2回目の 攻撃。上の 行と 同じ 形で もう1回"),
    "promote_mage": ("まりょくの つえ",
                     "攻撃 → self.hit(target, 倍率)。倍率は 1.0 から 1.5 くらい",
                     "自分の MPを 回復 → self.recover_mp(量)。量は 1 から 5 くらい"),
    "promote_priest": ("いのりの 一撃",
                       "攻撃 → self.hit(target, 倍率)。倍率は 1.0 から 1.5 くらい",
                       "自分の HPを 回復 → self.recover_hp(量)。量は 5 から 15 くらい"),
}


def promotion_text(lesson):
    return f'''# 転職の試練：{lesson.new_job}に なろう！（オーバーライド）
#  オーバーライド … 親に ある メソッドを、同じ名前で 書き直す。
#  書かなかった skills・use_skill は 親から 受け継ぐ。

class {lesson.class_name}(＿1＿):
    def job_name(self):
        return "＿2＿"

    # 「普通の攻撃」を 書き直す
    def ＿3＿(self, target):
        say(f"{{self.name}}の ＿4＿！")
        ＿5＿
        ＿6＿
'''


def promotion_hints(lesson):
    name, first, second = PROMOTIONS[lesson.key]
    return [
        f"親クラスの 名前。今の職業の クラス → {lesson.parent.__name__}",
        f"新しい 職業の 名前（例：{lesson.new_job}）",
        "書き直す メソッドの 名前。「普通の攻撃」→ normal_attack",
        f"新しい 攻撃の 名前（例：{name}）",
        first,
        second,
    ]


# ---------- 試練3〜6（試練7は 全部 自分で 書く） ----------
TEXTS = {}
HINTS = {}

TEXTS["magic_sword"] = '''# 魔法剣の試練（カプセル化 ＋ 継承）
#  super()  … 親クラスの メソッドを 呼ぶ
#  self.__変数 … 外から 触れない「非公開」の変数（_ は2つ）

class MagicSword(＿1＿):
    def __init__(self, name, image, price, power, description,
                 element):
        ＿2＿
        self.__element = element
        ＿3＿

    # ゲッター：中身を 読むだけの メソッド
    def element(self):
        return self.__element

    # level(self) … 上の element を 真似して 今の レベルを 返す
    ＿4＿

    # 鍛える：レベルが 5 より 小さければ レベルを 1、
    #           power を 3 増やして True。もう 5 なら False
    # forge(self)
    ＿5＿

    # 装備：親の 装備を してから、メッセージを 足す
    def equip(self, hero):
        ＿6＿
        say(f"{self.name}に {self.__element}の力が やどる！")
'''
HINTS["magic_sword"] = [
    "親クラスの 名前。魔法剣は 武器の 仲間 → Weapon",
    "親クラスの __init__ を 呼ぶ → super().__init__(…)。かっこには name, image, price, power, description を 入れる",
    "鍛えた回数 level を、非公開の変数に して 1 を 入れる。上の __element を 真似しよう",
    "ゲッターを まるごと 書く（2行）。def の 行と、self.__level を 返す 行",
    "def forge(self): から まるごと 書く。もし self.__level が 5 以上なら return False。そうでなければ self.__level に 1、self.power に 3 を 足して、return True",
    "親クラスの equip を 呼ぶ。super() を 使う。かっこには hero を 入れる",
]

TEXTS["charms"] = '''# お守りの試練（ポリモーフィズム）
#  同じ effect() を 呼ぶだけで、お守りごとに 違う 効果が 出る。

# お手本：仲間 全員の HPを 回復
class HealCharm(Charm):
    def effect(self, allies, enemies):
        say(f"{self.name}が あたたかく 光った！")
        for ally in allies:
            ally.recover_hp(10)


# ManaCharm … 仲間 全員の MPを 回復（1 から 5）
＿1＿


# ThunderCharm … 敵 全員に ダメージ（5 から 25）
＿2＿


# お守りぶくろ：お守りを リストで 持つ
class CharmBag:
    def __init__(self):
        self.charms = [
            HealCharm("いやしのお守り", "skill_bard_heart.png"),
            ＿3＿
            ＿4＿
        ]

    # 全部の お守りの effect を 呼ぶ（種類は 調べない）
    def activate_all(self, allies, enemies):
        ＿5＿
'''
HINTS["charms"] = [
    "class ManaCharm(Charm): から まるごと 書く。お手本の HealCharm と 同じ 形で、MPの 回復は ally.recover_mp(量)",
    "class ThunderCharm(Charm): から まるごと 書く。for enemy in enemies: で 繰り返して enemy.take_damage(量)",
    "ManaCharm の オブジェクトを 1つ 作る。上の 行を 真似して ManaCharm(\"名前\", アイコン), と 書く（最後に コンマ）",
    "ThunderCharm の オブジェクトを 1つ 作る。上の 行と 同じ 形で",
    "2行 書く。for charm in self.charms: で 1つずつ 取り出して、charm.effect(…) を 呼ぶ",
]

TEXTS["abstract_charms"] = '''# 進化した お守りの試練（抽象クラス）
#  @abstractmethod … 子クラスが「必ず 書く」メソッドの 印
#  書き忘れると、オブジェクトを 作るときに エラーで 気づける。

from abc import ABC, abstractmethod


class AbstractCharm(ABC):
    # __init__(self, name, icon) … name と icon を 変数に 入れる
    ＿1＿

    # 発動の 言葉（中身は 子クラスが 書く）
    @abstractmethod
    def message(self):
        pass

    # effect(self, allies, enemies) も 同じように「必ず 書く」
    ＿2＿

    # activate(self, allies, enemies) … 普通の メソッド
    #   message() の 言葉を say で 出してから、effect を 呼ぶ
    ＿3＿


# HealCharm … message と effect（仲間の HPを 回復）
class HealCharm(AbstractCharm):
    def message(self):
        return f"{self.name}が あたたかく 光った！"

    ＿4＿


# ManaCharm … message と effect（仲間の MPを 回復）
＿5＿


# ThunderCharm … message と effect（敵 全員に ダメージ）
＿6＿


class CharmBag:
    def __init__(self):
        self.charms = [
            HealCharm("いやしのお守り", "skill_bard_heart.png"),
            ManaCharm("まりょくのお守り", "skill_bard_song.png"),
            ThunderCharm("いかずちのお守り", "star.png"),
        ]

    # activate_all … 全部の お守りの activate を 呼ぶ
    ＿7＿
'''
HINTS["abstract_charms"] = [
    "コンストラクタを まるごと 書く（3行）。def __init__(self, name, icon): のあとに self.name と self.icon",
    "3行 書く。上の message と 同じ 形で、印（@…）、def の 行、pass",
    "3行 書く。def の 行 → say(self.message()) → 自分の effect を 呼ぶ",
    "effect を まるごと 書く。試練4の HealCharm と 同じ 中身で よい。HPは 25 まで",
    "class から まるごと 書く。親クラスは AbstractCharm。message は 言葉を return、effect は MPを 回復（6 まで）",
    "class から まるごと 書く。形は ManaCharm と 同じ。effect は 敵 全員に ダメージ（35 まで）",
    "3行 書く。試練4の activate_all と 同じ 形で、effect の 代わりに activate を 呼ぶ",
]

TEXTS["ultimate"] = '''# 必殺技の試練（デコレーター）
#  デコレーター … メソッドの 上に @名前 と 書いて、働きを つけ足す。
#  @property   … メソッドを 変数のように 読めるように する。

# 元の 関数 func に「演出」を つけ足した 関数を 返す
def announce(func):
    ＿1＿


class Ultimate:
    # name（技の名前）と、非公開の __gauge（最初は 0）
    ＿2＿

    # 技.gauge と 書くと 読める（@property を つける）
    ＿3＿

    # 技.gauge = 50 と 書くと ここが 動く。0 から 100 に おさめる
    @gauge.setter
    def gauge(self, value):
        ＿4＿

    # ready … ゲージが 100 以上なら True（@property を つける）
    ＿5＿

    # strike(self, user, enemies) … 敵 全員を 攻撃
    #   上で 作った デコレーターを つける
    ＿6＿
'''
HINTS["ultimate"] = [
    "4行 書く。def wrapper(self, user, enemies): の中で、say(…) の 演出 → func(self, user, enemies)。最後に 字下げを 戻して return wrapper",
    "コンストラクタを 書く（3行）。引数は self だけ。self.name に 自分で 考えた 技の 名前、self.__gauge に 0",
    "3行 書く。印（@property）→ def gauge(self): → 非公開の ゲージを 返す",
    "value を 0 から 100 に おさめて self.__gauge に 入れる。max(0, min(100, value)) が 使える",
    "3行 書く。gauge と 同じ 形。self.__gauge >= 100 を そのまま 返すと True か False に なる",
    "@announce → def の 行 → for で 敵を 1体ずつ → user.hit(enemy, 倍率)。倍率は 2.0 から 3.5",
]


# ---------- 使うところ ----------
JOB_LEVELS = [(job_words, job_words_hints), (job_lines, job_lines_hints), (job_methods, job_methods_hints)]
ALONE = 4         # この レベルからは 全部 自分で 書く
OLD = 0           # 前の 版で 書きかけた コード（穴の 番号が 今と 違う）


def written_alone(lesson, level):
    """穴うめが なくて、全部 自分で 書くなら True"""
    if lesson.key in JOBS:
        return level >= ALONE
    return lesson.key not in PROMOTIONS and lesson.key not in TEXTS


def guided(lesson, level):
    """lesson の はじめの 文章"""
    if written_alone(lesson, level):
        return lesson.template()
    if lesson.key in JOBS:
        return JOB_LEVELS[max(1, level) - 1][0](lesson.job)
    if lesson.key in PROMOTIONS:
        return promotion_text(lesson)
    return TEXTS[lesson.key]


def hints(lesson, level):
    if level == OLD or written_alone(lesson, level):
        return []
    if lesson.key in JOBS:
        return JOB_LEVELS[level - 1][1](lesson.job)
    if lesson.key in PROMOTIONS:
        return promotion_hints(lesson)
    return HINTS[lesson.key]


def hint(lesson, level, number):
    """number 番の 穴の説明（説明が ない 穴なら「ここを 埋めよう」）"""
    texts = hints(lesson, level)
    if number is None or not 1 <= number <= len(texts):
        return "ここを 埋めよう"
    return texts[number - 1]


def amount(lesson, level):
    """自分で 書く量の 言葉（試練の カードに 出す）"""
    if written_alone(lesson, level):
        return "全部 自分で 書く"
    if lesson.key in JOBS:
        return ["言葉を 埋める", "1行ずつ 書く", "メソッドを 書く"][max(1, level) - 1]
    return {"magic_sword": "行と メソッドを 書く", "charms": "クラスも 書く", "abstract_charms": "ほとんど 書く",
            "ultimate": "ほぼ 全部 書く"}.get(lesson.key, "言葉と 行を 書く")


def hint_lines(lesson, level, lines):
    """ヒント画面の 文章。答えが 見えてしまう「形」は、1人目の仲間の ときだけ 出す"""
    if lesson.key in JOBS and level <= 1:
        return lines
    kept = []
    hidden = False
    for line in lines:
        if line.startswith("【"):
            hidden = line.startswith("【形")
        if not hidden:
            kept.append(line)
    return kept


def find_holes(lines):
    """残っている 穴の リスト：[行, 始まり, 終わり, 番号]"""
    found = []
    for row in range(len(lines)):
        for match in HOLE.finditer(lines[row]):
            number = int(match.group(1)) if match.group(1) else None
            found.append([row, match.start(), match.end(), number])
    return found
