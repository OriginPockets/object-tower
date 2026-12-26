# ==============================================
# job_lab.py  ゲーム内コーディングの仕組み（先生用）
#
#   ・Job        … 作れる職業のデータ（5つ）
#   ・check_code … 生徒が書いたクラスをチェックして、合格ならクラスを返す
#
# ※ この中身は授業の範囲（クラス・継承）をこえています。読まなくてOKです。
# ==============================================
import ast
import inspect
import builtins
import os
import random
import sys
import traceback

import messages
from characters import Character, Hero, Warrior, Mage, Priest, Monster, Skill
from messages import say

HERE = os.path.dirname(os.path.abspath(__file__))
DRAFT_DIR = os.path.join(HERE, "my_jobs")
ASSET_DIR = os.path.join(HERE, "assets")
CODE_NAME = "<あなたのコード>"
reading_save = False   # セーブを 読んでいる間だけ True（前に 合格した 仲間を、名前が 空なだけで 外さない）
TARGETS = ["enemy", "enemies", "ally", "allies", "fallen"]


class Job:
    """作れる職業1つぶんのデータ"""

    def __init__(self, key, class_name, job_name, image, stats, default_name, description, icons):
        self.key = key                    # ファイル名などに使う英語の名前
        self.class_name = class_name      # 生徒が作るクラスの名前
        self.job_name = job_name          # 職業名
        self.image = image                # 顔の画像
        self.stats = stats                # (HP, MP, 攻撃, 防御, 素早さ)
        self.default_name = default_name  # キャラの名前の例
        self.description = description    # 職業の説明
        self.icons = icons                # [(画像ファイル名, 説明), ...]


JOBS = [
    Job("thief", "Thief", "盗賊", "thief.png", (48, 14, 13, 7, 15), "ロイ",
        "素早い ダガー使い。敵から 盗んだり、影から 襲ったりする。",
        [("skill_thief_steal.png", "盗む"), ("skill_thief_shadow.png", "かげうち"),
         ("equip_twin_daggers.png", "二刀流"), ("equip_key.png", "カギ")]),
    Job("monk", "Monk", "武闘家", "monk.png", (58, 10, 16, 8, 10), "リュウ",
        "拳で 戦う。気をためて 強力な一撃を 放つ。",
        [("skill_monk_punch.png", "パンチ"), ("skill_monk_burst.png", "気の一撃"),
         ("skill_monk_rock.png", "岩くだき"), ("equip_gauntlets.png", "こて")]),
    Job("archer", "Archer", "弓使い", "archer.png", (44, 16, 13, 6, 13), "リーフ",
        "遠くから 弓で 狙う。矢の雨で 敵全体を 攻撃できる。",
        [("skill_archer_aim.png", "ねらいうち"), ("skill_archer_rain.png", "矢の雨"),
         ("skill_archer_arrows.png", "れんしゃ"), ("equip_bow.png", "弓")]),
    Job("knight", "Knight", "聖騎士", "knight.png", (70, 16, 11, 13, 5), "ガイル",
        "盾で 仲間を 守る。聖なる光で 回復も できる。",
        [("skill_knight_guard.png", "守る"), ("skill_knight_holy_guard.png", "聖なる盾"),
         ("skill_knight_light.png", "聖なる光"), ("equip_shield.png", "盾"), ("equip_mace.png", "メイス")]),
    Job("bard", "Bard", "吟遊詩人", "bard.png", (42, 28, 8, 6, 11), "フィン",
        "歌で 仲間を 励まし、癒やす。",
        [("skill_bard_song.png", "はげましの歌"), ("skill_bard_heart.png", "いやしの歌"),
         ("skill_bard_wind.png", "風の歌"), ("equip_lyre.png", "たてごと")]),
]


def template(job):
    """エディタに最初から入っている文章"""
    return f'''# ==========================================
#  {job.job_name}の クラスを 作ろう！
# ==========================================
#  ルール
#   ・Hero を継承する（class {job.class_name}(Hero):）
#   ・__init__ は書かない（親のコンストラクタを使う）
#   ・次の3つのメソッドを「追加」する
#       job_name(self)  … 職業名を返す
#       skills(self)    … Skill のリストを返す
#       use_skill(self, number, target, enemies, allies)
#                       … number番目の特技を使う。使えたら True
#  親クラスの中身は「クラスを見る（F1）」で見よう。
#  右のアイコンをクリックすると、ファイル名を入力できるよ。

class {job.class_name}(Hero):
    pass
'''


def hint_text(job):
    """ヒント画面の文章"""
    return f'''【使える道具】
  self.use_mp(MP)          MPを使う。足りなければ False が返る
  self.hit(相手, 倍率)     攻撃力 × 倍率 のダメージ（例：1.5）
     倍率の上限：MP3 なら 2.4倍、MP5 なら 3倍 くらい（MPを使うほど 強くできる）
  self.normal_attack(相手) 普通の攻撃
  self.name / self.level / self.attack / self.defense / self.speed
  相手.recover_hp(量)      HPを回復      相手.recover_mp(量)  MPを回復
  相手.is_alive()          生きていれば True
  相手.hp / 相手.max_hp   相手の今のHP・最大HP
  say("文章")               メッセージ欄に文章を出す
  random.randint(1, 10)     1〜10 のどれか（ランダム）
  Skill(名前, MP, 誰に, 説明, アイコン)   特技1つぶん
     誰に："enemy"(敵1体) "enemies"(敵全体) "ally"(仲間1人)
            "allies"(仲間全員) "fallen"(倒れた仲間)

【use_skill の引数】
  number  … skills() のリストの何番目の特技か（0 から）
  target  … 選んだ相手（全体の特技では None）
  enemies … 生きている敵のリスト    allies … 仲間全員のリスト

【形（＿＿＿を埋めよう）】
class {job.class_name}(Hero):
    def job_name(self):
        return ＿＿＿

    def skills(self):
        return [
            Skill(＿＿＿, 3, "enemy", ＿＿＿, "{job.icons[0][0]}"),
        ]

    def use_skill(self, number, target, enemies, allies):
        if number == 0:
            if not self.use_mp(3):
                return False
            say(＿＿＿)
            self.hit(target, ＿＿＿)
            return True
        return False
'''


def draft_path(job):
    return os.path.join(DRAFT_DIR, job.key + ".py")


def load_draft(job):
    """保存してあるコードを読む（なければ最初の文章）"""
    path = draft_path(job)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    return template(job)


def save_draft(job, source):
    if source.strip() == template(job).strip():
        # 何も書いていないときは 保存しない（あとで最初の文章を直しても 古いまま残らないように）
        if os.path.exists(draft_path(job)):
            os.remove(draft_path(job))
        return
    os.makedirs(DRAFT_DIR, exist_ok=True)
    with open(draft_path(job), "w", encoding="utf-8") as f:
        f.write(source)


# ----------------------------------------------
# 無限ループで止まらないようにする
# ----------------------------------------------
class TooLong(Exception):
    pass


def run_limited(func, *args, seen=None, limit=300000):
    """func(*args) を実行する。長すぎたら TooLong。
    seen に set を わたすと、実行された 関数（コードオブジェクト）を 記録する"""
    count = [0]

    def tracer(frame, event, arg):
        if event == "call" and seen is not None:
            seen.add(frame.f_code)
        if event == "line":
            count[0] = count[0] + 1
            if count[0] > limit:
                raise TooLong()
        return tracer

    sys.settrace(tracer)
    try:
        return func(*args)
    finally:
        sys.settrace(None)


def run_in_game(func, *args):
    """冒険の 途中で 生徒の コードを 動かす。無限ループでも 画面が 止まらない（TooLong に なる）"""
    return run_limited(func, *args, limit=60000)


def trouble(error):
    """冒険の 途中の エラーを 短く 書く"""
    if isinstance(error, TooLong):
        return "処理が 終わらない。無限ループかも"
    return f"{type(error).__name__}: {error}"


# ----------------------------------------------
# エラーを日本語にする
# ----------------------------------------------
SYNTAX_WORDS = [
    ("expected ':'", "行の終わりに「:」（コロン）が 足りません"),
    ("unexpected indent", "字下げ（行の始まりのスペース）が 多すぎます"),
    ("expected an indented block", "字下げが 足りません。この行はスペース4つぶん 下げよう"),
    ("unindent does not match", "字下げの位置が 上の行と そろっていません"),
    ("unterminated string", "「\"」が 閉じていません"),
    ("was never closed", "かっこが 閉じていません"),
    ("unmatched", "閉じかっこが 多すぎます"),
    ("Perhaps you forgot a comma", "「,」（カンマ）を 忘れていませんか？"),
    ("invalid character", "全角の文字や記号が まざっています（スペースや かっこ を半角に）"),
    ("invalid syntax", "書き方が 間違っています"),
]


def syntax_message(error):
    for word, text in SYNTAX_WORDS:
        if word in str(error.msg):
            return text
    return f"書き方が 間違っています（{error.msg}）"


def runtime_message(error):
    name = type(error).__name__
    text = str(error)
    if isinstance(error, TooLong):
        return "処理が 終わりません。無限ループに なっていませんか？"
    if name == "NameError":
        word = text.split("'")[1] if "'" in text else text
        return f"「{word}」という名前が 見つかりません。つづりや 大文字・小文字を 確かめよう"
    if name == "AttributeError":
        word = text.split("'")[-2] if text.count("'") >= 2 else text
        return f"「{word}」という メソッド・変数は ありません。つづりを 確かめよう"
    if name == "TypeError" and "Skill.__init__" in text:
        return "Skill(...) の引数の数が 違います。（名前, MP, 誰に, 説明, アイコン）の5つです"
    if name == "TypeError" and ("positional argument" in text or "takes" in text):
        return f"メソッドの引数の数が 合っていません（{text}）"
    if name == "IndexError":
        return "リストの番号が 範囲の外です"
    if name == "ZeroDivisionError":
        return "0 で わり算を しています"
    return f"{name}: {text}"


def error_line(error):
    """生徒のコードの何行目でエラーになったか"""
    line = None
    for frame in traceback.extract_tb(error.__traceback__):
        if frame.filename == CODE_NAME:
            line = frame.lineno
    return line


# ----------------------------------------------
# チェック
# ----------------------------------------------
class CheckResult:
    def __init__(self):
        self.items = []       # [("ok" / "ng" / "info", 文章), ...]
        self.passed = False
        self.line = None      # 間違っている行
        self.job_class = None  # 合格したときのクラス

    def ok(self, text):
        self.items.append(("ok", text))

    def ng(self, text, line):
        self.items.append(("ng", text))
        if self.line is None:
            self.line = line


def parent_methods():
    """Character と Hero が持っているメソッドの名前（オーバーライド禁止）"""
    names = []
    for cls in [Character, Hero]:
        for name in cls.__dict__:
            if callable(cls.__dict__[name]) and name != "__init__":
                names.append(name)
    return names


def make_test_world(job_class, job):
    """テスト用の仲間と敵"""
    hp, mp, attack, defense, speed = job.stats
    hero = job_class("テスト" + job.default_name, job.image, hp, mp, attack, defense, speed, 0, 0)
    hero.max_mp = 999
    hero.mp = 999
    allies = [
        Warrior("テスト戦士", "allen.png", 60, 10, 14, 9, 8, 0, 0),
        Mage("テスト魔法使い", "mina.png", 38, 30, 7, 5, 11, 0, 0),
        hero,
    ]
    enemies = []
    for mark in ["A", "B"]:
        enemy = Monster("テストスライム" + mark, "slime.png", 500, 0, 9, 3, 5, 4, 5)
        enemy.set_skill("たいあたり", 1.4, 20, False)
        enemies.append(enemy)
    return hero, allies, enemies


def snapshot(characters):
    states = []
    for character in characters:
        states.append(dict(vars(character)))
    return states


def check_code(job, source):
    """source（生徒のコード）をチェックする"""
    result = CheckResult()

    # 1. 書き方
    try:
        tree = ast.parse(source, CODE_NAME)
    except SyntaxError as error:
        result.ng(f"{error.lineno}行目：{syntax_message(error)}", error.lineno)
        return result
    result.ok("書き方（文法）")

    for sub in ast.walk(tree):
        if isinstance(sub, (ast.Import, ast.ImportFrom)):
            result.ng(f"{sub.lineno}行目：import は いりません（random は 最初から使えます）", sub.lineno)
            return result

    # 2. クラスと継承
    classes = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            classes.append(node)
        elif not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)):
            result.ng(f"{node.lineno}行目：クラスの外には 何も書かないでね（コメントはOK）", node.lineno)
            return result
    if len(classes) != 1:
        result.ng(f"クラスを1つだけ 書こう（class {job.class_name}(Hero):）", None)
        return result
    node = classes[0]
    if node.name != job.class_name:
        result.ng(f"{node.lineno}行目：クラスの名前は {job.class_name} にしよう（今は {node.name}）", node.lineno)
        return result
    bases = []
    for base in node.bases:
        if isinstance(base, ast.Name):
            bases.append(base.id)
    if bases != ["Hero"]:
        result.ng(f"{node.lineno}行目：Hero を継承しよう → class {job.class_name}(Hero):", node.lineno)
        return result
    result.ok(f"class {job.class_name}(Hero) … Hero を継承している")

    # 3. 学習ルール
    methods = {}
    for item in node.body:
        if isinstance(item, ast.FunctionDef):
            methods[item.name] = item
    for sub in ast.walk(tree):
        if isinstance(sub, ast.Name) and sub.id == "super":
            result.ng(f"{sub.lineno}行目：super() は まだ使いません", sub.lineno)
            return result
    if "__init__" in methods:
        line = methods["__init__"].lineno
        result.ng(f"{line}行目：__init__ は書かないでね。親（Character）のコンストラクタを そのまま使います", line)
        return result
    forbidden = parent_methods()
    for name in methods:
        if name in forbidden:
            line = methods[name].lineno
            result.ng(f"{line}行目：{name} は 親クラスに もうあるメソッドです。同じ名前で書き直す（オーバーライド）のは まだ使いません。別の名前にしよう", line)
            return result
    result.ok("__init__ なし・オーバーライドなし")

    # 4. 3つのメソッド
    for name in ["job_name", "skills", "use_skill"]:
        if name not in methods:
            result.ng(f"メソッド {name} を 追加しよう", None)
            return result
    argument_count = len(methods["use_skill"].args.args)
    if argument_count != 5:
        line = methods["use_skill"].lineno
        result.ng(f"{line}行目：use_skill の引数は (self, number, target, enemies, allies) の5つです", line)
        return result
    for name in ["job_name", "skills"]:
        if len(methods[name].args.args) != 1:
            line = methods[name].lineno
            result.ng(f"{line}行目：{name} の引数は self だけです", line)
            return result
    result.ok("job_name・skills・use_skill の3つがある")

    # 5. 動かしてみる
    saved_log = list(messages.LOG)   # LOG は 200行で 古い行が 消えるので、まるごと とっておく
    messages.LOG.clear()
    try:
        job_class = run_class(source, job)
        hero, allies, enemies = make_test_world(job_class, job)
        name = run_limited(hero.job_name)
        if type(name) != str or name == "":
            result.ng(f"{methods['job_name'].lineno}行目：job_name は 職業名の文字列を return しよう", methods["job_name"].lineno)
            return result
        result.ok(f"job_name() → 「{name}」")

        skills = run_limited(hero.skills)
        line = methods["skills"].lineno
        if type(skills) != list or len(skills) == 0:
            result.ng(f"{line}行目：skills は Skill の リスト を return しよう（1つ以上）", line)
            return result
        if len(skills) > 5:
            result.ng(f"{line}行目：特技は 5つまでに しよう", line)
            return result
        for skill in skills:
            if type(skill) != Skill:
                result.ng(f"{line}行目：リストの中身は Skill(...) で 作ろう", line)
                return result
            if not reading_save and (type(skill.name) != str or skill.name.strip() == ""):
                result.ng(f"{line}行目：技の 名前が 空です。Skill の 1つ目に 技の名前を 書こう", line)
                return result
            if skill.target not in TARGETS:
                result.ng(f"{line}行目：{skill.name} の「誰に」が「{skill.target}」になっています。enemy / enemies / ally / allies / fallen から 選ぼう", line)
                return result
            if type(skill.mp) != int or skill.mp < 0:
                result.ng(f"{line}行目：{skill.name} の MP は 0 以上の整数に しよう", line)
                return result
            if skill.icon is not None and not os.path.exists(os.path.join(ASSET_DIR, str(skill.icon))):
                result.ng(f"{line}行目：アイコン「{skill.icon}」が 見つかりません。右のアイコンを クリックして入力しよう", line)
                return result
        names = []
        for skill in skills:
            names.append(skill.name)
        result.ok("skills() → " + "・".join(names))

        for number in range(len(skills)):
            message = try_skill(job_class, job, number)
            if message is not None:
                result.ng(message, methods["use_skill"].lineno)
                return result
            message = skill_too_strong(job_class, job, number)
            if message is not None:
                result.ng(message, methods["use_skill"].lineno)
                return result
            result.ok(f"use_skill({number}) … {skills[number].name} が使えた")
    except Exception as error:
        line = error_line(error)
        where = f"{line}行目：" if line is not None else ""
        result.ng(where + runtime_message(error), line)
        return result
    finally:
        # テストで出たメッセージは、メッセージ欄から消す
        messages.LOG[:] = saved_log

    result.passed = True
    result.job_class = job_class
    return result


ALLOWED_BUILTINS = ["range", "len", "int", "str", "float", "min", "max", "abs", "round",
                    "list", "dict", "tuple", "bool", "sum", "enumerate", "type", "isinstance",
                    "issubclass", "hasattr", "super", "property", "sorted", "any", "all", "zip",
                    "__build_class__"]


def safe_import(name, *args):
    """生徒のコードで 使える import は abc だけ（抽象クラスの試練）"""
    if name != "abc":
        raise ImportError(f"{name} は 使えません")
    return __import__("abc")


def run_code(source, names):
    """生徒のコードを実行して、できた名前の辞書を返す。names … 最初から使える名前"""
    allowed = {}
    for name in ALLOWED_BUILTINS:
        allowed[name] = getattr(builtins, name)
    allowed["print"] = say
    allowed["__import__"] = safe_import
    space = {"__builtins__": allowed, "__name__": "my_code", "say": say, "random": random}
    space.update(names)
    code = compile(source, CODE_NAME, "exec")
    run_limited(exec, code, space)
    return space


def run_class(source, job):
    """生徒のコードを実行して、クラスを取り出す"""
    space = run_code(source, {"Hero": Hero, "Skill": Skill})
    return space[job.class_name]


def try_skill(job_class, job, number):
    """number 番目の特技を テスト用の世界で使ってみる。問題があれば文章を返す"""
    hero, allies, enemies = make_test_world(job_class, job)
    skill = hero.skills()[number]
    target = None
    if skill.target == "enemy":
        target = enemies[0]
    elif skill.target == "ally":
        target = allies[0]
        target.hp = target.max_hp // 2
    elif skill.target == "fallen":
        target = allies[0]
        target.hp = 0
    elif skill.target == "allies":
        for ally in allies:
            ally.hp = ally.max_hp // 2
    before = snapshot(allies + enemies)
    answer = run_limited(hero.use_skill, number, target, enemies, allies)
    if answer is None:
        return f"use_skill({number})（{skill.name}）が 何も return していません。使えたら True を返そう"
    if type(answer) != bool:
        return f"use_skill({number})（{skill.name}）は True か False を return しよう"
    if answer is False:
        return f"use_skill({number})（{skill.name}）：MPは たっぷりあるのに False が返りました。number の番号・if の条件・return True を 忘れていないか 確かめよう"
    if snapshot(allies + enemies) == before:
        return f"use_skill({number})（{skill.name}）を使っても、何も 変わりませんでした。ダメージや回復を 入れよう"
    return None


# ----------------------------------------------
# 技の強さを はかる（強すぎる技で ボスが すぐ 倒れないように）
# ----------------------------------------------
TOLERANCE = 1.15          # 会心の一撃などの ばらつきの ぶん、少し おおめに見る
MEASURE_TIMES = 24        # 何回 ためして 平均を とるか
MAX_HEAL_FREE = 20        # 攻撃（MPなし）での HP回復の上限（1人あたり）
MAX_MP_GAIN = 10          # 1回で 増やしてよい MP（1人あたり）


def rate_limit(mp):
    """MPを mp 使う技の、攻撃倍率の上限（敵1体）"""
    if mp <= 0:
        return 1.2
    return min(3.5, 1.5 + 0.3 * mp)


def measure(job_class, job, level, action):
    """action(hero, allies, enemies) を 何回も ためして、平均を 調べる。
    (敵1体への ダメージの倍率, 使ったMP, HP回復の最大, MP回復の最大) を返す"""
    saved = random.getstate()
    damage = 0
    spent = 0
    heal = 0
    mp_gain = 0
    try:
        for i in range(MEASURE_TIMES):
            random.seed(i)
            hero, allies, enemies = make_test_world(job_class, job)
            if level > 1:
                hero.gain_exp((level - 1) * (level - 1) * 12)
                hero.max_mp = 999
            hero.mp = 500
            for ally in allies:
                ally.hp = ally.max_hp // 2
                if ally is not hero:
                    ally.mp = 0
            hp_before = [ally.hp for ally in allies]
            base = max(hero.attack, 14 + 3 * (level - 1))   # 攻撃力が 低い職業でも 技は 強くできる
            random.seed(1000 + i)
            run_limited(action, hero, allies, enemies)
            worst = max(enemy.max_hp - enemy.hp for enemy in enemies)
            damage = damage + worst / base
            spent = spent + 500 - hero.mp
            for k in range(len(allies)):
                heal = max(heal, allies[k].hp - hp_before[k])
                if allies[k] is not hero:
                    mp_gain = max(mp_gain, allies[k].mp)
    finally:
        random.setstate(saved)
    spent = spent / MEASURE_TIMES
    return damage / MEASURE_TIMES, spent, heal, max(mp_gain, -spent)


def skill_too_strong(job_class, job, number):
    """特技が 強すぎれば 文章を返す。レベル1 と レベル10 の 両方で はかる"""
    def action(hero, allies, enemies):
        skill = hero.skills()[number]
        target = None
        if skill.target == "enemy":
            target = enemies[0]
        elif skill.target == "ally":
            target = allies[0]
        elif skill.target == "fallen":
            target = allies[0]
            target.hp = 0
        hero.use_skill(number, target, enemies, allies)

    hero = make_test_world(job_class, job)[0]
    skill = hero.skills()[number]
    for level in [1, 10]:
        rate, spent, heal, mp_gain = measure(job_class, job, level, action)
        mp = int(spent + 0.5)
        limit = rate_limit(mp)
        if skill.target == "enemies":
            limit = limit * 0.7
        if rate > limit * TOLERANCE:
            return (f"{skill.name}が 強すぎます（攻撃力の 約{rate:.1f}倍）。MPを {mp} 使う技は {limit:.1f}倍 くらいまで。"
                    "倍率を 下げるか、self.use_mp の MP を 増やそう")
        if mp < 2 and (heal > MAX_HEAL_FREE or (heal > 0 and skill.target != "enemy")):
            return f"{skill.name}は HPを回復するのに、MPを {mp} しか 使っていません。self.use_mp で MPを 2 以上 使おう"
        if mp_gain > MAX_MP_GAIN:
            return f"{skill.name}で 増える MP が 多すぎます。1人あたり {MAX_MP_GAIN} までに しよう"
    return None


def attack_too_strong(job_class, job):
    """書き直した normal_attack が 強すぎれば 文章を返す"""
    def action(hero, allies, enemies):
        hero.normal_attack(enemies[0])

    for level in [1, 10]:
        rate, spent, heal, mp_gain = measure(job_class, job, level, action)
        limit = max(1.7, rate_limit(int(spent + 0.5)))
        if rate > limit * TOLERANCE:
            return (f"攻撃が 強すぎます（攻撃力の 約{rate:.1f}倍）。何回か 攻撃するときも、"
                    f"あわせて {limit:.1f}倍 くらいまでに しよう（例：0.8 を 2回）")
        if level == 1 and heal > MAX_HEAL_FREE:
            return f"攻撃で 回復する HP が 多すぎます。1人あたり {MAX_HEAL_FREE} までに しよう"
        if mp_gain > MAX_MP_GAIN:
            return f"攻撃で 回復する MP が 多すぎます。1人あたり {MAX_MP_GAIN} までに しよう"
    return None


def create_member(job, job_class, name, level_from):
    """合格したクラスから、新しい仲間を作る（レベルは level_from に合わせる）"""
    hp, mp, attack, defense, speed = job.stats
    member = job_class(name, job.image, hp, mp, attack, defense, speed, 0, 0)
    if level_from is not None and level_from.exp > 0:
        member.gain_exp(level_from.exp)
    member.full_recover()
    return member


# ----------------------------------------------
# 親クラスを見る画面に出すもの
# ----------------------------------------------
def class_source(cls):
    """クラスのコードと、characters.py の何行目から始まるか"""
    lines, start = inspect.getsourcelines(cls)
    text = "".join(lines).rstrip("\n")
    return text.split("\n"), start


def width_of(text):
    """全角を2、半角を1 と数えた 幅"""
    total = 0
    for ch in text:
        total = total + (2 if ord(ch) > 0x2000 else 1)
    return total


def pad(text, size):
    return text + " " * max(1, size - width_of(text))


def inherited_summary(job):
    """job のクラスが 親から受け継ぐもの の一覧（文章の行のリスト）"""
    hp, mp, attack, defense, speed = job.stats
    name = job.class_name
    lines = [
        "【継承の関係】",
        "  Character            … 味方・敵すべての 親クラス",
        "   └ Hero              … 味方の 親クラス（Character を継承）",
        f"      ├ Warrior / Mage / Priest   … できあがっている職業",
        f"      └ {pad(name, 22)}… あなたが作るクラス（Hero を継承）",
        "",
        f"  {name} は、Character と Hero のメソッド・変数を 全部 受け継ぎます。",
        "  自分で書かなくても self.〇〇 で 使えます。",
        "",
        "【コンストラクタ】 Character の __init__ を そのまま使う（書かない）",
        f"  {name}(名前, 画像, HP, MP, 攻撃, 防御, 素早さ, 経験値, お金)",
        f"  例：{name}(\"{job.default_name}\", \"{job.image}\", {hp}, {mp}, {attack}, {defense}, {speed}, 0, 0)",
        "",
        "【受け継ぐ変数】 Character の __init__ で作られる",
    ]
    source = inspect.getsource(Character.__init__)
    for line in source.split("\n"):
        line = line.strip()
        if line.startswith("self.") and "=" in line:
            variable = line.split("=")[0].strip()
            comment = line.split("#")[1].strip() if "#" in line else ""
            lines.append("  " + pad(variable, 22) + comment)
    for cls in [Character, Hero]:
        lines.append("")
        lines.append(f"【{cls.__name__} から受け継ぐ メソッド】")
        for method_name in cls.__dict__:
            method = cls.__dict__[method_name]
            if not callable(method) or method_name == "__init__":
                continue
            parameters = list(inspect.signature(method).parameters)[1:]   # self は書かずに呼ぶ
            doc = inspect.getdoc(method) or ""
            call = f"self.{method_name}(" + ", ".join(parameters) + ")"
            lines.append("  " + pad(call, 30) + doc.split("\n")[0])
    lines.append("")
    lines.append("【注意】上のメソッドと 同じ名前の def を書くと「オーバーライド」に なります。")
    lines.append("        この教材では まだ使わないので、チェックで ✖ に なります。")
    lines.append("")
    lines.append("【あなたが 追加する メソッド】（Hero には ありません）")
    lines.append("  job_name(self) / skills(self) / use_skill(self, number, target, enemies, allies)")
    return lines
