# ==============================================
# slides.py  試練の 前に 出る 説明スライド
#
#   SLIDES … 試練の番号 → スライドの リスト（文章を 直すときは ここ）
#   SlideScene … スライドを 見せる画面
#
#   1まいの スライド
#     title … 見出し / text … 下の 説明（1行ずつの リスト）/ code … 右の コード
#     actors … 左の 舞台に 出る 絵   : pic(画像, x, 足もとのy, 高さ, 名前, hp)
#     boxes  … 左の 舞台に 出る 箱   : box(文字, x, y, はば)   / lines … 箱と箱を つなぐ線
#     steps  … 動き。1つ 終わると つぎへ、さいごまで いくと くりかえす
#              step(光らせる コードの行, 動き…, wait=フレーム数)  行は 0 から。[1, 2] のように 何行でも
#     動き … ("show", 絵) ("run", だれ, あいて) ("pop", 絵, 文字, 色) ("hp", 絵, 増減)
#            ("say", 文字) ("light", 箱) ("name", 絵, 名前) ("glow", 絵) ("ng", 絵)
#     hp は 今の HP。へっている ところから 始めるときは (今, 最大)
# ==============================================
import math

import pygame

import lessons
import ui
from editor import code_font, draw_code_line
from ui import make_button

STAGE = pygame.Rect(20, 104, 440, 316)
CODE = pygame.Rect(470, 104, 470, 316)
TEXT = pygame.Rect(20, 430, 920, 130)
RED = (255, 120, 110)
GREEN = (140, 240, 140)
BLUE = (140, 190, 255)


def pic(image, x, y, height, name="", hp=None, hidden=False):
    return {"image": image, "x": x, "y": y, "height": height, "name": name, "hp": hp, "hidden": hidden}


def box(text, x, y, width=150):
    return {"text": text, "rect": pygame.Rect(x, y, width, 38)}


def step(rows, *moves, wait=70):
    return {"rows": rows if isinstance(rows, list) else [rows], "moves": moves, "wait": wait}


def slide(title, text, code, steps, actors=(), boxes=(), lines=()):
    return {"title": title, "text": text, "code": code.strip("\n").split("\n"), "steps": steps,
            "actors": actors, "boxes": boxes, "lines": lines}


SLIDES = {}

# ---------- 試練1：クラス・コンストラクタ・継承 ----------
SLIDES[1] = [
    slide("クラスは「設計図」、インスタンスは「実物」",
          ["塔で スライムが 3体 出たとき、ゲームは 1つの 設計図から 3体の 実物を 作っています。",
           "設計図を クラス、そこから 作った 実物を インスタンス（オブジェクト）と いいます。",
           "同じ 設計図でも、名前や HPは 1体ずつ べつべつに 持てます。"],
          '''
# 設計図は 1つ
class Monster(Character):
    ...


# 実物は 何体でも 作れる
a = Monster("スライムA", "slime.png", 18, …)
b = Monster("スライムB", "slime.png", 18, …)
c = Monster("スライムC", "slime.png", 18, …)

# 1体だけ ダメージを うける
b.take_damage(10)
''',
          [step([0, 1, 2], ("light", 0)), step(6, ("show", 0)), step(7, ("show", 1)), step(8, ("show", 2)),
           step(11, ("pop", 1, "10", ui.WHITE), ("hp", 1, -10), wait=100)],
          actors=[pic("slime.png", 85, 270, 90, "スライムA", 18, True), pic("slime.png", 220, 270, 90, "スライムB", 18, True),
                  pic("slime.png", 355, 270, 90, "スライムC", 18, True)],
          boxes=[box("設計図 Monster", 130, 20, 180)]),
    slide("__init__ が、生まれた ときの 値を 入れる",
          ["実物を 作ると、さいしょに __init__（コンストラクタ）が 自動で 動きます。",
           "かっこに 書いた 値が、self.name や self.hp に 入って、その キャラの ものに なります。",
           "画面に 出ている 名前・絵・HPバーは、この 変数を 見て かいています。"],
          '''
class Character:
    def __init__(self, name, image, max_hp, …):
        self.name = name
        self.image = image
        self.max_hp = max_hp
        self.hp = max_hp


allen = Warrior("アレン", "allen.png", 60, …)
''',
          [step([8]), step([1]), step(2, ("name", 0, "アレン")), step(3, ("show", 0)),
           step([4, 5], ("hp", 0, 60), wait=110)],
          actors=[pic("allen_idle.png", 220, 262, 170, "", (0, 60), True)]),
    slide("継承：同じことを 何回も 書かない",
          ["どの 仲間も、HPが あって、けいけんちで レベルが 上がります。職業ごとに 書くと たいへん！",
           "そこで 共通の ことは 親クラスの Hero に 1回だけ 書きます。",
           "class Thief(Hero): と 書けば、盗賊は それを ぜんぶ 受けつぎます。"],
          '''
class Hero(Character):
    def gain_exp(self, amount):
        ...
    def level_up(self):
        ...

class Thief(Hero):
    def job_name(self):
        return "盗賊"

# 書いていない level_up も 使える！
thief.level_up()
''',
          [step([0, 1, 2, 3, 4], ("light", 0)), step(6, ("light", 0), ("light", 3)), step([7, 8], ("light", 3), ("name", 2, "盗賊")),
           step([11, 3], ("light", 0), ("light", 3), ("glow", 2), ("pop", 2, "レベルアップ！", ui.YELLOW), wait=110)],
          actors=[pic("allen_idle.png", 80, 290, 105), pic("mina_idle.png", 220, 290, 110), pic("thief_idle.png", 360, 290, 105)],
          boxes=[box("Hero（親）", 145, 24), box("Warrior", 20, 120, 120), box("Mage", 160, 120, 120), box("Thief", 300, 120, 120)],
          lines=[(0, 1), (0, 2), (0, 3)]),
    slide("あなたの コードで、仲間が 動く",
          ["戦闘で とくぎを えらぶと、ゲームは その仲間の use_skill を 呼びます。",
           "だから、ここに 書いた とおりに MPが へって、文章が 出て、ダメージが 入ります。",
           "これから 5人の 仲間を 作ります。はじめは 穴うめ、だんだん 自分で 書く ところが ふえます。"],
          '''
class Thief(Hero):
    def use_skill(self, number, target, …):
        if number == 0:
            if not self.use_mp(3):
                return False
            say("かげうち！")
            self.hit(target, 1.5)
            return True
''',
          [step([1, 2]), step(3, ("pop", 0, "MP -3", BLUE)), step(5, ("say", "かげうち！")),
           step(6, ("say", "かげうち！"), ("run", 0, 1), ("pop", 1, "18", ui.WHITE), ("hp", 1, -18), wait=80), step(7, wait=50)],
          actors=[pic("thief_idle.png", 90, 280, 130, "盗賊"), pic("goblin.png", 340, 280, 130, "ゴブリン", 40)]),
]

# ---------- 試練2：オーバーライド ----------
SLIDES[2] = [
    slide("こまった！ こうげきが みんな 同じ",
          ["「こうげき」を 押すと normal_attack が 動きます。これは 親の Character に 1回だけ 書いてあります。",
           "だから 今は、だれの こうげきも 同じ 1回の ダメージです。",
           "剣の 達人には、もっと 達人らしい こうげきを させたい！"],
          '''
class Character:
    def normal_attack(self, target):
        say(f"{self.name}の こうげき！")
        self.hit(target, 1.0)


# 「こうげき」ボタンを 押したとき
allen.normal_attack(target)
''',
          [step(7), step([1, 2], ("say", "アレンの こうげき！")),
           step(3, ("say", "アレンの こうげき！"), ("run", 0, 1), ("pop", 1, "12", ui.WHITE), ("hp", 1, -12), wait=100)],
          actors=[pic("allen_idle.png", 90, 280, 130, "アレン（戦士）"), pic("skeleton.png", 340, 280, 135, "がいこつ", 40)]),
    slide("オーバーライド：同じ 名前で 書きなおす",
          ["子クラスに、親と 同じ 名前の メソッドを 書くと、子クラスの ほうが 使われます。",
           "これを オーバーライドと いいます。ゲームの「こうげき」ボタンの コードは 変えていません。",
           "呼び方は 同じ normal_attack のまま、動きだけが 変わります。"],
          '''
class Swordmaster(Warrior):
    def normal_attack(self, target):
        say(f"{self.name}の れんぞくぎり！")
        self.hit(target, 0.7)
        self.hit(target, 0.7)


# ボタンの コードは 同じ
allen.normal_attack(target)
''',
          [step(8), step([1, 2], ("say", "アレンの れんぞくぎり！")),
           step(3, ("say", "アレンの れんぞくぎり！"), ("run", 0, 1), ("pop", 1, "8", ui.WHITE), ("hp", 1, -8), wait=60),
           step(4, ("say", "アレンの れんぞくぎり！"), ("run", 0, 1), ("pop", 1, "9", ui.WHITE), ("hp", 1, -9), wait=90)],
          actors=[pic("allen_idle.png", 90, 280, 130, "アレン（剣聖）"), pic("skeleton.png", 340, 280, 135, "がいこつ", 40)]),
    slide("Python は 子から 親へ さがしていく",
          ["メソッドを 呼ぶと、まず 自分の クラスを さがします。なければ 親、その親と 上へ さがします。",
           "書きなおした ものは 自分の クラスで 見つかり、書かなかった ものは 親の ものが 使われます。",
           "だから、変えたい ところだけ 書けば いいのです。"],
          '''
# 自分の クラスに ある → それを 使う
allen.normal_attack(target)

# ない → 親の Warrior に あった
allen.use_skill(0, target, …)

# ない → ない → Hero に あった
allen.gain_exp(30)
''',
          [step([0, 1], ("light", 3), ("say", "normal_attack 見つけた！"), wait=100),
           step(4, ("light", 3), ("say", "use_skill … ない"), wait=50), step([3, 4], ("light", 2), ("say", "use_skill 見つけた！"), wait=90),
           step(7, ("light", 3), ("say", "gain_exp … ない"), wait=45), step(7, ("light", 2), ("say", "gain_exp … ない"), wait=45),
           step([6, 7], ("light", 1), ("say", "gain_exp 見つけた！"), wait=90)],
          actors=[pic("allen_idle.png", 345, 285, 150)],
          boxes=[box("Character", 40, 62, 200), box("Hero", 40, 122, 200), box("Warrior", 40, 182, 200), box("Swordmaster（自分）", 40, 242, 200)],
          lines=[(0, 1), (1, 2), (2, 3)]),
]

# ---------- 試練3：カプセル化・super ----------
SLIDES[3] = [
    slide("こまった！ だれでも 書きかえられる",
          ["魔法剣は「きたえると 1ずつ 強くなる、レベルは 5まで」という きまりです。",
           "でも、変数が そのまま 見えていると、どこからでも 好きな 数字を 入れられます。",
           "うっかり まちがえた コードが 1行 あるだけで、ゲームの きまりが こわれます。"],
          '''
class MagicSword(Weapon):
    def __init__(self, …):
        self.level = 1      # 外から 見える


# どこかの コードが うっかり…
sword.level = 999
''',
          [step(2, ("name", 0, "レベル 1")), step([5, 6], ("name", 0, "レベル 999"), ("ng", 0), ("pop", 0, "きまりが こわれた！", RED), wait=130)],
          actors=[pic("hagane_no_tsurugi.png", 220, 250, 150, "レベル 1")]),
    slide("カプセル化：大事な 変数を しまう",
          ["変数の 名前を __（アンダーバー2つ）で はじめると、クラスの 外から そのままでは 使えなくなります。",
           "外からは、用意された メソッドだけを 使います。読むときは level()、きたえるときは forge() です。",
           "forge() の 中で「5まで」を 守るので、うっかり こわすことが なくなります。"],
          '''
class MagicSword(Weapon):
    def __init__(self, …):
        self.__level = 1    # しまった！

    def level(self):        # 読むための まど口
        return self.__level

    def forge(self):        # きたえる まど口
        if self.__level >= 5:
            return False
        self.__level = self.__level + 1
        ...
        return True
''',
          [step(2, ("name", 0, "レベル 1")), step([4, 5], ("say", "level() → 1")),
           step([7, 10, 12], ("say", "forge()"), ("glow", 0), ("name", 0, "レベル 2"), wait=60),
           step([7, 10, 12], ("say", "forge()"), ("glow", 0), ("name", 0, "レベル 3"), wait=45),
           step([7, 10, 12], ("say", "forge()"), ("glow", 0), ("name", 0, "レベル 4"), wait=45),
           step([7, 10, 12], ("say", "forge()"), ("glow", 0), ("name", 0, "レベル 5"), wait=60),
           step([8, 9], ("say", "forge()"), ("name", 0, "レベル 5"), ("pop", 0, "False（もう 上がらない）", RED), wait=110)],
          actors=[pic("hagane_no_tsurugi.png", 220, 260, 150, "レベル 1")]),
    slide("super()：親の 仕事に、ちょっと 足す",
          ["親の equip は、こうげき力を 上げる 仕事を しています。オーバーライドすると それが 消えてしまいます。",
           "super().equip(hero) と 書くと、親の 仕事を 呼べます。そのあとに 自分の 仕事を 足せます。",
           "合格すると、この 剣が 手に入り、ギルドの「きたえる」が あなたの forge() を 呼びます。"],
          '''
class MagicSword(Weapon):
    def equip(self, hero):
        super().equip(hero)
        say(f"{self.__element}の力が やどる！")


class Weapon(Item):
    def equip(self, hero):
        hero.attack = …     # こうげき力が 上がる
''',
          [step([1], ("light", 1)), step([2, 6, 7, 8], ("light", 0), ("light", 1), ("pop", 0, "こうげき力 アップ", GREEN), wait=100),
           step(3, ("light", 1), ("glow", 0), ("say", "ほしの力が やどる！"), wait=110)],
          actors=[pic("allen_idle.png", 130, 290, 150), pic("hagane_no_tsurugi.png", 320, 285, 105, "魔法剣")],
          boxes=[box("Weapon（親）", 20, 66, 180), box("MagicSword", 240, 66, 180)], lines=[(0, 1)]),
]

# ---------- 試練4：ポリモーフィズム ----------
SLIDES[4] = [
    slide("こまった！ お守りが ふえるたびに 書きなおし",
          ["お守りの 種類を 1つずつ しらべて 動かすと、if が どんどん 長くなります。",
           "新しい お守りを 作るたびに、戦闘の コードまで 書きなおさないと いけません。",
           "書きわすれると、せっかくの お守りが 動きません。"],
          '''
for charm in charms:
    if charm.kind == "heal":
        ally.recover_hp(10)
    elif charm.kind == "mana":
        ally.recover_mp(3)
    elif charm.kind == "thunder":
        enemy.take_damage(15)
    elif …     # ふえるたびに 書きたす
''',
          [step([1, 2], ("glow", 0)), step([3, 4], ("glow", 1)), step([5, 6], ("glow", 2)),
           step(7, ("show", 3), ("ng", 3), ("pop", 3, "これも？", RED), wait=110)],
          actors=[pic("skill_bard_heart.png", 80, 160, 70, "いやし"), pic("skill_bard_song.png", 220, 160, 70, "まりょく"),
                  pic("star.png", 360, 160, 74, "いかずち"), pic("skill_knight_guard.png", 220, 300, 64, "新しい お守り", None, True)]),
    slide("ポリモーフィズム：呼び方は 1つ、動きは それぞれ",
          ["どの お守りも Charm を 継承して、同じ 名前の effect を オーバーライドして おきます。",
           "すると、呼ぶ ほうは charm.effect(…) だけで いい！ 種類を しらべる 必要が ありません。",
           "同じ 呼び方でも、オブジェクトごとに ちがう 動きを する。これが ポリモーフィズムです。"],
          '''
for charm in self.charms:
    charm.effect(allies, enemies)

class HealCharm(Charm):
    def effect(self, allies, enemies):
        …  ally.recover_hp(10)

class ManaCharm(Charm):
    def effect(self, allies, enemies):
        …  ally.recover_mp(3)

class ThunderCharm(Charm):
    def effect(self, allies, enemies):
        …  enemy.take_damage(15)
''',
          [step([0, 1, 3, 4, 5], ("glow", 0), ("pop", 3, "HP +10", GREEN), ("hp", 3, 10), wait=90),
           step([0, 1, 7, 8, 9], ("glow", 1), ("pop", 3, "MP +3", BLUE), wait=90),
           step([0, 1, 11, 12, 13], ("glow", 2), ("pop", 4, "15", ui.WHITE), ("hp", 4, -15), wait=100)],
          actors=[pic("skill_bard_heart.png", 90, 110, 56), pic("skill_bard_song.png", 220, 110, 56), pic("star.png", 350, 110, 60),
                  pic("sera_idle.png", 100, 290, 125, "", (30, 46)), pic("bat.png", 330, 285, 110, "", 40)]),
    slide("じつは、戦闘も この しくみで 動いている",
          ["「とくぎ」を 押すと、ゲームは だれの 番でも 同じ use_skill(…) を 呼ぶだけです。",
           "それでも、アレンは 剣、ミナは 魔法と、その人の クラスに 書かれた 動きを します。",
           "合格すると、毎ターンの はじめに あなたの お守りが 光って 発動します。"],
          '''
# 「とくぎ」を 押したとき（だれでも 同じ）
member.use_skill(number, target, enemies, allies)


class Warrior(Hero):
    def use_skill(self, …):   # かぶとわり
        return self.power_slash(target)

class Mage(Hero):
    def use_skill(self, …):   # ファイア
        return self.fire(target)
''',
          [step([1, 4, 5, 6], ("say", "アレンの かぶとわり！"), ("run", 0, 2), ("pop", 2, "22", ui.WHITE), ("hp", 2, -20), wait=100),
           step([1, 8, 9, 10], ("say", "ミナの ファイア！"), ("glow", 1), ("pop", 2, "19", (255, 170, 90)), ("hp", 2, -19), wait=110)],
          actors=[pic("allen_idle.png", 70, 270, 115), pic("mina_idle.png", 165, 290, 115), pic("skeleton.png", 350, 285, 135, "", 55)]),
]

# ---------- 試練5：抽象クラス ----------
SLIDES[5] = [
    slide("こまった！ 書きわすれに 気づけない",
          ["試練4の お守りは、effect を 書きわすれても エラーに なりません。",
           "親の effect が 動いて、光るだけ。戦闘に 出てから「あれ、きかない？」と なります。",
           "まちがいは、使う 前に 気づきたい！"],
          '''
class IceCharm(Charm):
    pass        # effect を 書きわすれた！


charm = IceCharm("こおりのお守り", …)
charm.effect(allies, enemies)
''',
          [step([0, 1]), step(4, ("show", 0)), step(5, ("ng", 0), ("say", "お守りは しずかに 光っている。"), ("pop", 1, "？", ui.GRAY), wait=130)],
          actors=[pic("star.png", 120, 230, 90, "こおりのお守り", None, True), pic("goblin.png", 330, 280, 130, "ゴブリン", 40)]),
    slide("抽象クラス：「かならず 書く」の 約束",
          ["@abstractmethod を つけると、「子クラスは これを かならず 書く」という 約束に なります。",
           "約束を 守らない クラスは、オブジェクトを 作る ところで すぐ エラーに なります。",
           "戦闘の 前に まちがいが 見つかる ので、安心して お守りを ふやせます。"],
          '''
class AbstractCharm(ABC):
    @abstractmethod
    def effect(self, allies, enemies):
        pass


class IceCharm(AbstractCharm):
    pass        # effect を 書きわすれた！

charm = IceCharm("こおりのお守り", …)
# → TypeError：effect が ありません
''',
          [step([1, 2, 3], ("light", 0)), step([6, 7], ("light", 0), ("light", 1)),
           step([9, 10], ("light", 1), ("show", 0), ("ng", 0), ("pop", 0, "作れない！", RED), wait=130)],
          actors=[pic("star.png", 330, 290, 90, "", None, True)],
          boxes=[box("AbstractCharm：effect を 書くこと！", 40, 50, 360), box("IceCharm", 130, 130, 180)], lines=[(0, 1)]),
    slide("流れは 親が 決めて、中身は 子が 書く",
          ["親の activate は「ことばを 出す → 効果を 出す」という 流れだけを 決めます。",
           "ことば（message）と 効果（effect）の 中身は、お守りごとに 子クラスが 書きます。",
           "合格すると、お守りが 進化して、1つずつ ちがう ことばで 発動します。"],
          '''
class AbstractCharm(ABC):
    def activate(self, allies, enemies):
        say(self.message())
        self.effect(allies, enemies)


class HealCharm(AbstractCharm):
    def message(self):
        return "お守りが あたたかく 光った！"
    def effect(self, allies, enemies):
        …  ally.recover_hp(15)
''',
          [step([1], ("glow", 0)), step([2, 7, 8], ("glow", 0), ("say", "お守りが あたたかく 光った！"), wait=100),
           step([3, 9, 10], ("pop", 1, "HP +15", GREEN), ("hp", 1, 15), wait=110)],
          actors=[pic("skill_bard_heart.png", 110, 230, 80, "いやしのお守り"), pic("allen_idle.png", 320, 285, 140, "アレン", (30, 60))]),
]

# ---------- 試練6：デコレーター ----------
SLIDES[6] = [
    slide("こまった！ 全部の 技に 演出を つけたい",
          ["必殺技の 前に「必殺技！」と 出したい。技ごとに 書きたすと、同じ 行が 何回も 出てきます。",
           "演出を 変えたく なったら、全部の 技を 直さないと いけません。",
           "技の 中身を さわらずに、外から 演出だけ つけられたら いいのに！"],
          '''
def strike(self, user, enemies):
    say(f"{user.name}の 必殺技！")   # 演出
    for enemy in enemies:
        user.hit(enemy, 3.0)

def heal(self, user, allies):
    say(f"{user.name}の 必殺技！")   # また 演出
    ...
''',
          [step(1, ("say", "アレンの 必殺技！")), step([2, 3], ("run", 0, 1), ("pop", 1, "36", ui.YELLOW), ("hp", 1, -30), wait=80),
           step(6, ("ng", 0), ("pop", 0, "また 同じ 行…", RED), wait=110)],
          actors=[pic("allen_idle.png", 90, 285, 130), pic("golem.png", 335, 290, 145, "", 80)]),
    slide("デコレーター：外から 働きを つけ足す",
          ["announce は、もとの 関数 func を うけとって、「演出 ＋ func」の 新しい 関数 wrapper を 返します。",
           "技の 上に @announce と 書くだけで、技が wrapper で つつまれます。",
           "技の 中身は そのまま。べつの 技にも @announce の 1行で 同じ 演出が つきます。"],
          '''
def announce(func):
    def wrapper(self, user, enemies):
        say(f"{user.name}の 必殺技！")
        func(self, user, enemies)
    return wrapper


@announce
def strike(self, user, enemies):
    for enemy in enemies:
        user.hit(enemy, 3.0)
''',
          [step(7, ("light", 0)), step([1, 2], ("light", 0), ("say", "アレンの 必殺技！"), wait=80),
           step([3, 8, 9, 10], ("light", 1), ("run", 0, 1), ("pop", 1, "36", ui.YELLOW), ("hp", 1, -30), wait=110)],
          actors=[pic("allen_idle.png", 90, 290, 115), pic("golem.png", 335, 295, 130, "", 80)],
          boxes=[box("wrapper：演出 を 出してから…", 60, 46, 320), box("もとの strike", 140, 92, 160)]),
    slide("@property：変数のように 使える メソッド",
          ["行動するたびに、ゲームは ゲージを ふやします。そのとき 動くのが あなたの @gauge.setter です。",
           "0 から 100 に おさめるので、500 を 入れても 100で 止まります。試練3の カプセル化と 同じです。",
           "ready が True に なると、戦闘の「必殺技」ボタンが 押せるように なります。"],
          '''
@property
def gauge(self):
    return self.__gauge

@gauge.setter
def gauge(self, value):
    self.__gauge = max(0, min(100, value))

@property
def ready(self):
    return self.__gauge >= 100

技.gauge = 技.gauge + 10    # 行動したとき
''',
          [step([12, 4, 5, 6], ("name", 0, "ゲージ 80"), ("hp", 0, 80), wait=60), step([12, 4, 5, 6], ("name", 0, "ゲージ 90"), ("hp", 0, 10), wait=60),
           step([12, 4, 5, 6], ("name", 0, "ゲージ 100"), ("hp", 0, 10), wait=60),
           step([8, 9, 10], ("name", 0, "ゲージ 100"), ("glow", 0), ("light", 0), ("pop", 0, "ready！", ui.YELLOW), wait=120)],
          actors=[pic("allen_idle.png", 220, 270, 150, "ゲージ 0", (0, 100))],
          boxes=[box("必殺技！", 150, 24, 140)]),
]

# ---------- 試練7：総まとめ ----------
SLIDES[7] = [
    slide("総まとめ：いままでの ぜんぶで、まものを 作る",
          ["ArenaMonster は「いかりが たまると 必殺技を 出す」まものの 設計図です。",
           "いかりを しまう カプセル化、行動を 変える オーバーライド、必殺技を 約束する 抽象クラス。",
           "いままでの 6つの 試練で 書いたことを、1つずつ 思い出しながら 組み立てましょう。"],
          '''
class ArenaMonster(Monster, ABC):  # 継承・抽象クラス
    def __init__(self, …):
        super().__init__(…)         # 親の 仕事
        self.__rage = 0             # カプセル化

    def act(self, members):         # オーバーライド
        # いかりが たまったら … 必殺技
        # そうでなければ … 親と 同じ 行動
''',
          [step([3], ("name", 1, "いかり 0")), step([5, 7], ("run", 1, 0), ("pop", 0, "8", ui.WHITE), ("hp", 0, -8), ("name", 1, "いかり 0"), wait=80),
           step([3], ("name", 1, "いかり 60"), ("ng", 1), ("pop", 1, "ダメージを うけた！", RED), wait=80),
           step([5, 6], ("name", 1, "いかり 60"), ("glow", 1), ("say", "いかりが ばくはつ！"), ("pop", 0, "25", RED), ("hp", 0, -25), wait=110)],
          actors=[pic("allen_idle.png", 90, 285, 125, "", 60), pic("golem.png", 335, 290, 150, "いかり 0")]),
    slide("コンポジション：闘技場は、まものを「持つ」",
          ["Arena は まものでは ありません。まものたちを 中に 持って います。これを コンポジションと いいます。",
           "「〜は 〜の なかま」なら 継承、「〜は 〜を 持つ」なら コンポジションです。",
           "こんどは 穴うめは ありません。ぜんぶ 自分で 書いて、作った 闘技場で 戦いましょう！"],
          '''
class Arena:
    def __init__(self):
        self.__monsters = [
            1ぴき目の まもの,
            2ひき目の まもの,
        ]

    def monsters(self):
        return self.__monsters
''',
          [step([0, 1, 2], ("light", 0)), step(3, ("light", 0), ("show", 0)), step(4, ("light", 0), ("show", 1)),
           step([7, 8], ("light", 0), ("say", "いざ、しょうぶ！"), ("glow", 0), ("glow", 1), wait=120)],
          actors=[pic("goblin.png", 130, 280, 130, "1ぴき目", None, True), pic("golem.png", 310, 285, 145, "2ひき目", None, True)],
          boxes=[box("Arena（闘技場）", 120, 50, 200)]),
]


# ----------------------------------------------
# どの試練の スライドを 見たか
# ----------------------------------------------
def was_seen(number):
    return number in lessons.load_progress().get("slides", [])


def mark_seen(number):
    progress = lessons.load_progress()
    seen = progress.setdefault("slides", [])
    if number not in seen:
        seen.append(number)
        lessons.save_progress(progress)


# ----------------------------------------------
# 画面
# ----------------------------------------------
class SlideScene:
    """after … 見おわったら 呼ぶ 関数（つぎの 画面へ 行く）"""

    def __init__(self, game, stage, after, last_label="試練へ すすむ"):
        self.game = game
        self.stage = stage
        self.after = after
        self.last_label = last_label
        self.slides = SLIDES[stage.number]
        self.page = 0
        self.open_page(0)

    def open_page(self, page):
        self.page = page
        self.step = 0
        self.frame = 0
        self.restart()
        last = page == len(self.slides) - 1
        self.buttons = [make_button("とばす", (20, 576, 110, 46), "end")]
        if page > 0:
            self.buttons.append(make_button("まえへ", (550, 576, 150, 46), "back"))
        self.buttons.append(make_button(self.last_label if last else "つぎへ ▶", (720, 576, 220, 46), "end" if last else "next"))

    def restart(self):
        """舞台を はじめの ようすに もどす"""
        self.names = [actor["name"] for actor in self.slides[self.page]["actors"]]
        self.hidden = [actor["hidden"] for actor in self.slides[self.page]["actors"]]
        self.hps = [actor["hp"][0] if isinstance(actor["hp"], tuple) else actor["hp"] for actor in self.slides[self.page]["actors"]]
        self.begin_step()

    def begin_step(self):
        for move in self.now()["moves"]:
            if move[0] == "show":
                self.hidden[move[1]] = False
            elif move[0] == "ng" or move[0] == "glow":
                self.hidden[move[1]] = False
            elif move[0] == "name":
                self.names[move[1]] = move[2]

    def now(self):
        return self.slides[self.page]["steps"][self.step]

    # ---------- 操作 ----------
    def press(self, action):
        if action == "end":
            mark_seen(self.stage.number)
            self.after()
        elif action == "next":
            self.open_page(self.page + 1)
        elif action == "back":
            self.open_page(self.page - 1)

    def click(self, pos):
        for button in self.buttons:
            if button.hit(pos):
                self.press(button.action)
                return

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        # さいごの ページは クリックだけ（押しっぱなしの キーが 試練の コードに 入らないように）
        if event.key in [pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE] and self.buttons[-1].action == "next":
            self.press("next")
        elif event.key == pygame.K_LEFT and self.page > 0:
            self.press("back")

    def update(self):
        self.frame = self.frame + 1
        if self.frame == self.hit_frame():
            for move in self.now()["moves"]:
                if move[0] == "hp":
                    self.hps[move[1]] = self.hps[move[1]] + move[2]
        if self.frame >= self.now()["wait"]:
            self.frame = 0
            self.step = self.step + 1
            if self.step >= len(self.slides[self.page]["steps"]):
                self.step = 0
                self.restart()
            else:
                self.begin_step()

    def hit_frame(self):
        """数字が 出る フレーム（走るときは とどいた とき）"""
        for move in self.now()["moves"]:
            if move[0] == "run":
                return 18
        return 8

    # ---------- 描画 ----------
    def draw(self, screen):
        page = self.slides[self.page]
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 170)
        ui.text(screen, f"試練{self.stage.number}：{self.stage.title}【{self.stage.theme}】", 24, 14, 17, (110, 220, 210))
        ui.text(screen, page["title"], 24, 46, 28, ui.YELLOW)
        for i in range(len(self.slides)):
            color = ui.YELLOW if i == self.page else (90, 96, 120)
            pygame.draw.circle(screen, color, (936 - (len(self.slides) - 1 - i) * 24, 26), 7)
        self.draw_stage(screen, page)
        self.draw_code(screen, page)
        ui.panel(screen, TEXT, 235)
        y = TEXT.y + 14
        for line in page["text"]:
            ui.text(screen, line, TEXT.x + 18, y, 18)
            y = y + 37
        for button in self.buttons:
            button.draw(screen, pygame.mouse.get_pos())
        ui.text(screen, "キーボードの 矢印でも めくれます", 150, 590, 14, ui.GRAY)

    def draw_stage(self, screen, page):
        hall = ui.remember(("slide hall", self.stage.number), self.make_hall)
        screen.blit(hall, STAGE.topleft)
        clip = screen.get_clip()
        screen.set_clip(STAGE)
        moves = self.now()["moves"]
        lit = [move[1] for move in moves if move[0] == "light"]
        for a, b in page["lines"]:
            start = page["boxes"][a]["rect"].move(STAGE.topleft)
            goal = page["boxes"][b]["rect"].move(STAGE.topleft)
            side = start.centery == goal.centery
            pygame.draw.line(screen, ui.GOLD, start.midright if side else start.midbottom, goal.midleft if side else goal.midtop, 3)
        for i in range(len(page["boxes"])):
            rect = page["boxes"][i]["rect"].move(STAGE.topleft)
            pygame.draw.rect(screen, (90, 80, 30) if i in lit else (24, 30, 50), rect, border_radius=8)
            pygame.draw.rect(screen, ui.YELLOW if i in lit else ui.GOLD, rect, 3 if i in lit else 1, border_radius=8)
            ui.text(screen, page["boxes"][i]["text"], rect.centerx, rect.centery, 16, ui.YELLOW if i in lit else ui.WHITE, center=True)
        for i in range(len(page["actors"])):
            if not self.hidden[i]:
                self.draw_actor(screen, page["actors"], i, moves)
        for move in moves:
            if move[0] == "pop" and self.frame >= self.hit_frame():
                actor = page["actors"][move[1]]
                up = min(22, (self.frame - self.hit_frame()) * 2)
                width = ui.font(24).size(move[2])[0] // 2 + 8
                x = max(width, min(STAGE.width - width, actor["x"]))
                ui.text(screen, move[2], STAGE.x + x, STAGE.y + max(62, actor["y"] - actor["height"] + 8 - up), 24, move[3], center=True)
            elif move[0] == "say":
                bar = pygame.Rect(STAGE.x + 20, STAGE.y + 10, STAGE.width - 40, 34)
                ui.panel(screen, bar, 235)
                ui.text(screen, move[1], bar.centerx, bar.centery, 17, center=True)
        screen.set_clip(clip)
        pygame.draw.rect(screen, ui.GOLD, STAGE, 2, border_radius=6)

    def make_hall(self):
        name = ["bg_hall_lower.jpg", "bg_hall_lower.jpg", "bg_hall_middle.jpg", "bg_hall_middle.jpg",
                "bg_hall_upper.jpg", "bg_hall_upper.jpg", "bg_hall_top.jpg"][self.stage.number - 1]
        hall = ui.background(name).subsurface((200, 30, 440, 316)).copy()
        shade = pygame.Surface(hall.get_size())
        shade.set_alpha(90)
        hall.blit(shade, (0, 0))
        return hall

    def draw_actor(self, screen, actors, i, moves):
        actor = actors[i]
        x = actor["x"]
        y = actor["y"]
        name = actor["image"]
        for move in moves:
            if move[0] == "run" and move[1] == i:
                near = min(1.0, self.frame / 18) - max(0.0, min(1.0, (self.frame - 32) / 14))
                goal = actors[move[2]]["x"]
                stop = goal - 90 if goal > x else goal + 90
                x = x + int((stop - x) * near)
                y = y - int(math.sin(near * math.pi) * 24)
                if 14 <= self.frame < 32 and ui.has_image(name.replace("_idle", "_act")) and "_idle" in name:
                    name = name.replace("_idle", "_act")
            elif move[0] == "glow" and move[1] == i:
                from effects import draw_glow
                draw_glow(screen, STAGE.x + x, STAGE.y + y - actor["height"] // 2,
                          int(actor["height"] * 0.8 + math.sin(self.frame / 6) * 8), (150, 130, 60))
            elif move[0] in ["pop", "ng"] and move[1] == i and self.hit_frame() <= self.frame < self.hit_frame() + 16:
                hurt = move[0] == "ng" or move[2].isdigit()
                if hurt:
                    x = x + int(math.sin(self.frame * 1.8) * 6)
        height = actor["height"]
        if name != actor["image"]:
            height = height * 5 // 6
        picture = ui.image(name, height=height)
        x = x + STAGE.x
        y = y + STAGE.y
        screen.blit(picture, (x - picture.get_width() // 2, y - picture.get_height()))
        if actor["hp"] is not None:
            top = actor["hp"][1] if isinstance(actor["hp"], tuple) else actor["hp"]
            color = ui.GREEN if self.hps[i] * 3 > top else ui.RED
            ui.bar(screen, x - 45, y + 4, 90, 7, max(0, min(top, self.hps[i])), top, color)
        if self.names[i] != "":
            ui.text(screen, self.names[i], x, min(STAGE.bottom - 13, y + (24 if actor["hp"] is not None else 14)), 15, center=True)

    def draw_code(self, screen, page):
        pygame.draw.rect(screen, (16, 20, 32), CODE, border_radius=6)
        lines = page["code"]
        size = 15
        y = CODE.y + 12
        for i in range(len(lines)):
            if i in self.now()["rows"]:
                pygame.draw.rect(screen, (70, 64, 30), (CODE.x + 4, y - 2, CODE.width - 8, 21))
                pygame.draw.rect(screen, ui.YELLOW, (CODE.x + 4, y - 2, 4, 21))
            draw_code_line(screen, lines[i], CODE.x + 16, y, size)
            y = y + 21
        pygame.draw.rect(screen, ui.GOLD, CODE, 2, border_radius=6)
