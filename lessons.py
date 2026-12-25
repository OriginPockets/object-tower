# ==============================================
# lessons.py  コーディングの試練（先生用）
#
#   試練1 継承          … 5つの職業の仲間を つくる（job_lab.py）
#   試練2 オーバーライド … 転職（Warrior → 剣聖 など）
#   試練3 カプセル化＋継承 … 魔法剣 MagicSword(Weapon)
#   試練4 ポリモーフィズム … お守り Charm と お守りぶくろ CharmBag
#   試練5 抽象クラス     … 進化した お守り AbstractCharm（@abstractmethod）
#   試練6 デコレーター   … 必殺技 Ultimate（@property と 自作の デコレーター）
#   試練7 チャレンジ     … 闘技場（自分で設計した まものと 戦う）
#
#   前の試練に合格すると、次の試練が開放される。
#   進み具合は my_jobs/progress.json に保存される。
#     python lessons.py unlock … 全部 開放（先生の確認用）
#     python lessons.py reset  … 進み具合を 消す
#
# ※ この中身は授業の範囲をこえています。読まなくてOKです。
# ==============================================
import ast
import json
import os
import random
import sys

import blanks
import job_lab
import messages
from characters import Character, Hero, Warrior, Mage, Priest, Monster, Boss, Skill
from charms import Charm
from items import Item, Weapon, Armor
from job_lab import CheckResult, run_code, run_limited, runtime_message, error_line, snapshot
from messages import say

PROGRESS_PATH = os.path.join(job_lab.DRAFT_DIR, "progress.json")


# ----------------------------------------------
# 進み具合
# ----------------------------------------------
def load_progress():
    if os.path.exists(PROGRESS_PATH):
        try:
            with open(PROGRESS_PATH, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return {"passed": []}


def save_progress(progress):
    os.makedirs(job_lab.DRAFT_DIR, exist_ok=True)
    with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def is_passed(key):
    return key in load_progress()["passed"]


def mark_passed(key):
    progress = load_progress()
    if key not in progress["passed"]:
        progress["passed"].append(key)
        save_progress(progress)


# ----------------------------------------------
# 下書き
# ----------------------------------------------
def draft_path(lesson):
    return os.path.join(job_lab.DRAFT_DIR, lesson.key + ".py")


def start_level(lesson):
    """はじめから 書くときの レベル（1 から）。仲間は 1人 合格するたびに 自分で 書く量が ふえる"""
    if lesson.key not in blanks.JOBS:
        return 1
    level = 1
    for key in load_progress()["passed"]:
        if key == lesson.key:
            break
        if key in blanks.JOBS:
            level = level + 1
    return min(level, blanks.ALONE)


def draft_level(lesson):
    """今の コードの レベル（書きかけが あれば、書きはじめたときの レベル）"""
    if not os.path.exists(draft_path(lesson)):
        return start_level(lesson)
    old = 1 if lesson.key in blanks.JOBS else blanks.OLD
    return load_progress().get("levels", {}).get(lesson.key, old)


def load_draft(lesson):
    if os.path.exists(draft_path(lesson)):
        with open(draft_path(lesson), encoding="utf-8") as f:
            return f.read()
    return blanks.guided(lesson, draft_level(lesson))


def save_draft(lesson, level, source):
    if source.strip() == blanks.guided(lesson, level).strip():
        if os.path.exists(draft_path(lesson)):
            os.remove(draft_path(lesson))
        return
    os.makedirs(job_lab.DRAFT_DIR, exist_ok=True)
    with open(draft_path(lesson), "w", encoding="utf-8") as f:
        f.write(source)
    progress = load_progress()
    levels = progress.setdefault("levels", {})
    if levels.get(lesson.key) != level:
        levels[lesson.key] = level
        save_progress(progress)


# ----------------------------------------------
# コードを しらべる道具（ast）
# ----------------------------------------------
def parse_classes(source, result, allow_abc=False, functions=None):
    """文法・import・クラスの外のコードを しらべて、{クラス名: ClassDef} を返す。だめなら None
    allow_abc … from abc import ABC, abstractmethod を 書いてよいか
    functions … 辞書を わたすと、クラスの外の 関数も 書いてよくなり、{関数名: FunctionDef} が 入る"""
    try:
        tree = ast.parse(source, job_lab.CODE_NAME)
    except SyntaxError as error:
        result.ng(f"{error.lineno}行目：{job_lab.syntax_message(error)}", error.lineno)
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if allow_abc:
                if is_abc_import(node) and node in tree.body:
                    continue
                result.ng(f"{node.lineno}行目：この試練で 使える import は from abc import ABC, abstractmethod だけです", node.lineno)
                return None
            result.ng(f"{node.lineno}行目：import は いりません（random・say は 最初から使えます）", node.lineno)
            return None
    classes = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            if node.name in classes:
                result.ng(f"{node.lineno}行目：クラス {node.name} が 2つあります", node.lineno)
                return None
            classes[node.name] = node
        elif isinstance(node, ast.FunctionDef) and functions is not None:
            functions[node.name] = node
        elif allow_abc and isinstance(node, ast.ImportFrom):
            continue
        elif not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)):
            result.ng(f"{node.lineno}行目：クラスの外には 何も書かないでね（コメントはOK）", node.lineno)
            return None
    result.ok("書き方（文法）")
    return classes


def is_abc_import(node):
    """from abc import ABC, abstractmethod の 形か（as は 使わない）"""
    if not isinstance(node, ast.ImportFrom) or node.module != "abc" or node.level != 0:
        return False
    for item in node.names:
        if item.name not in ["ABC", "abstractmethod"] or item.asname is not None:
            return False
    return True


def bases_of(node):
    names = []
    for base in node.bases:
        if isinstance(base, ast.Name):
            names.append(base.id)
    return names


def methods_of(node):
    methods = {}
    for item in node.body:
        if isinstance(item, ast.FunctionDef):
            methods[item.name] = item
    return methods


def argument_count(function):
    return len(function.args.args)


def calls_super(function, method_name):
    """function の中に super().method_name(...) があるか"""
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == method_name:
            inner = node.func.value
            if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name) and inner.func.id == "super":
                return True
    return False


def private_assigns(function):
    """function の中で self.__〇〇 = … としている名前"""
    names = []
    for node in ast.walk(function):
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                        and target.value.id == "self" and target.attr.startswith("__")
                        and not target.attr.endswith("__")):
                    names.append(target.attr)
    return names


def public_assigns(function):
    """function の中で self.〇〇 = … としている（_ で始まらない）名前"""
    names = []
    for node in ast.walk(function):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                        and target.value.id == "self" and not target.attr.startswith("_")):
                    names.append(target.attr)
    return names


def uses_type_check(function):
    """isinstance・type()・__class__ で 種類を しらべているか"""
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ["isinstance", "type"]:
            return node.lineno
        if isinstance(node, ast.Attribute) and node.attr == "__class__":
            return node.lineno
    return None


def has_call(function, method_name):
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == method_name:
            return True
    return False


def has_for(function):
    for node in ast.walk(function):
        if isinstance(node, ast.For):
            return True
    return False


def decorators_of(function):
    """@abstractmethod → "abstractmethod"、@gauge.setter → "gauge.setter" のリスト"""
    names = []
    for item in function.decorator_list:
        if isinstance(item, ast.Name):
            names.append(item.id)
        elif isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name):
            names.append(item.value.id + "." + item.attr)
        else:
            names.append("?")
    return names


def decorated_method(node, name, decorator):
    """クラス node の中の、@decorator が ついた メソッド name（同じ名前が 2つあっても さがせる）"""
    for item in node.body:
        if isinstance(item, ast.FunctionDef) and item.name == name and decorator in decorators_of(item):
            return item
    return None


def check_method(result, methods, name, count, form, node):
    """メソッド name が あって、引数が count 個か"""
    if name not in methods:
        result.ng(f"{node.name} に {form} を 書こう", node.lineno)
        return False
    if argument_count(methods[name]) != count:
        line = methods[name].lineno
        result.ng(f"{line}行目：引数は {form} に しよう", line)
        return False
    return True


def check_abc_import(source, result):
    names = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.ImportFrom):
            for item in node.names:
                names.append(item.name)
    if "ABC" not in names or "abstractmethod" not in names:
        result.ng("いちばん上に from abc import ABC, abstractmethod を 書こう", None)
        return False
    return True


def check_decorator(result, function):
    """自分で作った デコレーターの 形：中に 関数を 作って、それを return しているか"""
    line = function.lineno
    if argument_count(function) != 1:
        result.ng(f"{line}行目：デコレーターの 引数は もとの関数 1つです → def {function.name}(func):", line)
        return False
    func_name = function.args.args[0].arg
    inner = None
    for item in function.body:
        if isinstance(item, ast.FunctionDef):
            inner = item
    if inner is None:
        result.ng(f"{line}行目：{function.name} の中に、新しい関数 def wrapper(...): を 作ろう", line)
        return False
    calls_func = False
    other_calls = 0
    for node in ast.walk(inner):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == func_name:
                calls_func = True
            else:
                other_calls = other_calls + 1
    if not calls_func:
        result.ng(f"{inner.lineno}行目：{inner.name} の中で もとの関数 {func_name}(...) を 呼ぼう", inner.lineno)
        return False
    if other_calls == 0:
        result.ng(f"{inner.lineno}行目：{inner.name} に、つけ足す 働き（say で 演出 など）を 書こう", inner.lineno)
        return False
    last = function.body[-1]
    if isinstance(last, ast.Return) and isinstance(last.value, ast.Call):
        result.ng(f"{last.lineno}行目：return {inner.name}() ではなく return {inner.name} に しよう（かっこを つけると その場で 動いてしまう）", last.lineno)
        return False
    if not (isinstance(last, ast.Return) and isinstance(last.value, ast.Name) and last.value.id == inner.name):
        result.ng(f"{line}行目：{function.name} の 最後に return {inner.name} を 書こう", line)
        return False
    return True


def real_code(function):
    """デコレーターで つつまれた メソッドの、もとの関数の コード"""
    while getattr(function, "__closure__", None):
        inner = None
        for cell in function.__closure__:
            if type(cell.cell_contents) == type(real_code):
                inner = cell.cell_contents
        if inner is None:
            break
        function = inner
    return function.__code__


def try_charm_bag(bag, max_damage, max_hp, max_mp, seen):
    """お守りぶくろを 何回か 発動してみる。何も起きない・強すぎる なら 文章を返す"""
    saved = random.getstate()
    changed = False
    try:
        for i in range(10):
            random.seed(i)
            hero, allies, enemies = job_lab.make_test_world(Warrior, job_lab.JOBS[0])
            for ally in allies:
                ally.max_hp = 200
                ally.hp = 100
                ally.max_mp = 200
                ally.mp = 100
            before = snapshot(allies + enemies)
            run_limited(bag.activate_all, allies, enemies, seen=seen)
            if snapshot(allies + enemies) != before:
                changed = True
            for enemy in enemies:
                damage = enemy.max_hp - enemy.hp
                if damage > max_damage:
                    return f"お守りが 強すぎます（敵1体に {damage} ダメージ）。1ターンに 敵1体あたり {max_damage} までに しよう"
            for ally in allies:
                if ally.hp - 100 > max_hp:
                    return f"お守りの 回復が 強すぎます（HP {ally.hp - 100}）。1ターンに 仲間1人あたり HP {max_hp} までに しよう"
                if ally.mp - 100 > max_mp:
                    return f"お守りの 回復が 強すぎます（MP {ally.mp - 100}）。1ターンに 仲間1人あたり MP {max_mp} までに しよう"
    finally:
        random.setstate(saved)
    if not changed:
        return "お守りを 発動しても、何も かわりませんでした。回復や ダメージを 入れよう"
    return None


def descendants(classes, root_names):
    """root_names のどれかを（何代か先でも）継承している 生徒のクラスの名前"""
    found = []
    changed = True
    roots = list(root_names)
    while changed:
        changed = False
        for name in classes:
            if name in found or name in root_names:
                continue
            for base in bases_of(classes[name]):
                if base in roots:
                    found.append(name)
                    roots.append(name)
                    changed = True
                    break
    return found


def image_exists(name):
    return isinstance(name, str) and os.path.exists(os.path.join(job_lab.ASSET_DIR, name))


def private_keys(obj, class_name):
    """obj が持っている「_クラス名__〇〇」の変数（非公開の変数）"""
    keys = []
    for key in vars(obj):
        if key.startswith("_" + class_name + "__"):
            keys.append(key)
    return keys


class QuietLog:
    """チェック中に出たメッセージを、あとで メッセージ欄から消す"""

    def __init__(self):
        self.saved = list(messages.LOG)   # LOG は 200行で 古い行が 消えるので、まるごと とっておく
        messages.LOG.clear()

    def clear(self):
        messages.LOG[:] = self.saved


def runtime_ng(result, error):
    line = error_line(error)
    text = runtime_message(error)
    if "skill_" in str(error):
        text = "とくぎが 決まっていません。ArenaMonster の __init__ で self.set_skill(名前, 倍率, 確率, 全体なら True) を 呼ぼう"
    if isinstance(error, AttributeError) and "'name'" in str(error):
        text = text + "。親の __init__ が 動いていないかも。super().__init__(...) を 書いたか たしかめよう"
    if "abstract class" in str(error):
        text = abstract_message(str(error))
    result.ng((f"{line}行目：" if line else "") + text, line)


def abstract_message(text):
    """抽象クラスの エラー（Python の 版によって 文が ちがう）を 日本語にする"""
    name = text.split("abstract class ")[1].split(" ")[0]
    rest = text.split("method")[-1].lstrip("s").replace("'", "").strip()
    return (f"{name} の オブジェクトは 作れません。@abstractmethod の {rest.replace(', ', '・')} を "
            f"{name} に 書きわすれていませんか？（抽象クラスが 教えてくれた まちがいです）")


# ----------------------------------------------
# 「受けつぐもの」の一覧（どの親クラスでも使える版）
# ----------------------------------------------
def method_lines(cls):
    lines = []
    for name in cls.__dict__:
        method = cls.__dict__[name]
        if not callable(method):
            continue
        import inspect
        parameters = list(inspect.signature(method).parameters)[1:]
        doc = inspect.getdoc(method) or ""
        call = ("__init__(" if name == "__init__" else f"self.{name}(") + ", ".join(parameters) + ")"
        lines.append("  " + job_lab.pad(call, 34) + doc.split("\n")[0])
    return lines


def chain_summary(child_name, chain, notes):
    """chain … [一番上の親, …, すぐ上の親]"""
    import inspect
    lines = ["【継承の関係】"]
    indent = "  "
    for i in range(len(chain)):
        mark = "" if i == 0 else "└ "
        lines.append(indent + mark + chain[i].__name__)
        indent = indent + ("   " if i > 0 else " ")
    lines.append(indent + "└ " + child_name + "   … あなたが作るクラス")
    lines.append("")
    for cls in chain:
        if "__init__" in cls.__dict__:
            lines.append(f"【受けつぐ変数】 {cls.__name__} の __init__ で作られる")
            for line in inspect.getsource(cls.__init__).split("\n"):
                line = line.strip()
                if line.startswith("self.") and "=" in line:
                    variable = line.split("=")[0].strip()
                    comment = line.split("#")[1].strip() if "#" in line else ""
                    lines.append("  " + job_lab.pad(variable, 22) + comment)
            lines.append("")
    for cls in chain:
        lines.append(f"【{cls.__name__} の メソッド】（{child_name} が 受けつぐ）")
        lines = lines + method_lines(cls)
        lines.append("")
    return lines + notes


def code_tab(cls, note):
    lines, start = job_lab.class_source(cls)
    end = start + len(lines) - 1
    filename = os.path.basename(sys.modules[cls.__module__].__file__)
    return [cls.__name__, lines, start, f"{filename} {start}〜{end}行目　{note}"]


# ----------------------------------------------
# 試練の共通部分
# ----------------------------------------------
class Lesson:
    def __init__(self, key, title, class_line, image, description, icons):
        self.key = key
        self.title = title              # 右の パネルに出す 名前
        self.class_line = class_line    # 例：class Thief(Hero)
        self.image = image
        self.description = description
        self.icons = icons              # [(画像, 説明), ...] クリックで入力できる
        self.parent_tab = "Hero"        # 「▶ 親クラスを見る」で開くタブ

    def info_lines(self):
        return []

    def reference_tabs(self):
        return [["ヒント", self.hint_lines(), None, f"ヒント：{self.title}"]]

    def after_pass(self, game, result):
        """合格するたびに 呼ばれる（作りなおしたクラスに 入れかえる など）"""

    def action_label(self, game, result):
        """合格したときに 出すボタン（なければ None）"""
        return None

    def act(self, game, scene, result):
        pass

    def pass_note(self, game):
        return ""


# ---------- 試練1：継承（職業） ----------
class JobLesson(Lesson):
    def __init__(self, job):
        Lesson.__init__(self, job.key, job.job_name, f"class {job.class_name}(Hero)", job.image,
                        job.description, job.icons)
        self.job = job

    def info_lines(self):
        hp, mp, attack, defense, speed = self.job.stats
        return [f"HP{hp} MP{mp}", f"攻{attack} 防{defense} 速{speed}"]

    def template(self):
        return job_lab.template(self.job)

    def hint_lines(self):
        return job_lab.hint_text(self.job).split("\n")

    def reference_tabs(self):
        tabs = [
            ["ヒント", self.hint_lines(), None, f"ヒント：{self.job.job_name}（class {self.job.class_name}）の かたち"],
            ["受けつぐもの", job_lab.inherited_summary(self.job), None,
             f"{self.job.class_name} が 親クラスから 受けつぐもの（characters.py から自動で作った一覧）"],
            code_tab(Character, "親の親クラス：コンストラクタ（__init__）はここだけ"),
            code_tab(Hero, "親クラス：あなたのクラスは これを継承する"),
            code_tab(Skill, "とくぎ1つぶんの クラス"),
            code_tab(Warrior, "見本：Hero を継承した 戦士"),
            code_tab(Mage, "見本：Hero を継承した 魔法使い"),
            code_tab(Priest, "見本：Hero を継承した 僧侶"),
        ]
        return tabs

    def check(self, source):
        return job_lab.check_code(self.job, source)

    def member(self, game):
        for member in game.roster:
            if member.image == self.job.image:
                return member
        return None

    def after_pass(self, game, result):
        member = self.member(game)
        if member is not None:
            member.__class__ = result.job_class
            say(f"{member.name}の とくぎを 新しいコードに 入れかえた！")

    def action_label(self, game, result):
        return "仲間にする！" if self.member(game) is None else None

    def act(self, game, scene, result):
        import guild_scenes
        scene.leave(guild_scenes.NameScene(game, self.job, result.job_class))

    def pass_note(self, game):
        return "新しい仲間が つくれます" if self.member(game) is None else "仲間の とくぎを 入れかえました"


# ---------- 試練2：オーバーライド（転職） ----------
class PromotionLesson(Lesson):
    def __init__(self, key, parent, class_name, new_job, member_image, member_name, stats, attack_idea):
        Lesson.__init__(self, key, f"{member_name}：{parent.__name__} → {new_job}", f"class {class_name}({parent.__name__})",
                        member_image, f"{member_name}を {new_job}に 転職させる。job_name と normal_attack を オーバーライドしよう。{attack_idea}", [])
        self.parent = parent
        self.class_name = class_name
        self.new_job = new_job
        self.member_name = member_name
        self.parent_tab = parent.__name__
        self.job = job_lab.Job(key, class_name, new_job, member_image, stats, member_name, "", [])

    def info_lines(self):
        return [f"親：{self.parent.__name__}", f"今の職業：{self.parent_job()}"]

    def parent_job(self):
        hp, mp, attack, defense, speed = self.job.stats
        return self.parent("x", self.image, hp, mp, attack, defense, speed, 0, 0).job_name()

    def template(self):
        p = self.parent.__name__
        return f'''# ==========================================
#  転職の試練：{self.parent_job()} → {self.new_job}（オーバーライド）
# ==========================================
#  オーバーライド … 親クラスに ある メソッドを、子クラスで
#                   同じ名前・同じ引数で 書きなおすこと。
#  ルール
#   ・{p} を継承する（class {self.class_name}({p}):）
#   ・次の2つを オーバーライドする
#       job_name(self)    … 新しい職業名を返す（「{self.parent_job()}」以外）
#       normal_attack(self, target) … 新しい「こうげき」
#   ・skills・use_skill などは 書かなければ {p} から 受けつぐ
#   ・__init__ と super() は まだ使わない（次の試練で 習います）
#  合格すると {self.member_name}が 転職して、戦闘の「こうげき」が
#  あなたの normal_attack で 動きます。

class {self.class_name}({p}):
    pass
'''

    def hint_lines(self):
        p = self.parent.__name__
        return f'''【オーバーライドとは】
  親（{p}）にも Character にも normal_attack がある。
  子（{self.class_name}）に 同じ名前の normal_attack を書くと、
  {self.member_name}.normal_attack(敵) で 子の ほうが 呼ばれる。
  → 戦闘画面は 何も変えていないのに、「こうげき」の 動きが かわる！

【親の normal_attack（Character）】
    def normal_attack(self, target):
        say(f"{{self.name}}の こうげき！")
        self.hit(target, 1.0)

【かたち（＿＿＿をうめよう）】
class {self.class_name}({p}):
    def job_name(self):
        return ＿＿＿

    def normal_attack(self, target):
        say(f"{{self.name}}の ＿＿＿！")
        self.hit(target, ＿＿＿)
        self.hit(target, ＿＿＿)      # 2回こうげき など、くふうしよう

【くふうの例】
  ・2回 こうげき（倍率を 0.7 ずつ）
  ・こうげきの あとで 自分の MP を 回復（self.recover_mp(2)）
  ・random.randint(1, 4) == 1 なら 大ダメージ
  ※ 強さの上限：平均で こうげき力の 1.7倍 くらいまで
'''.split("\n")

    def reference_tabs(self):
        return [
            ["ヒント", self.hint_lines(), None, f"ヒント：{self.title}"],
            ["受けつぐもの", chain_summary(self.class_name, [Character, Hero, self.parent], [
                "【この試練の ポイント】",
                "  上の一覧に ある名前（job_name・normal_attack）を 子クラスに書くと オーバーライド。",
                f"  job_name は {self.parent.__name__} に、normal_attack は Character に あります。",
            ]), None, f"{self.class_name} が 受けつぐもの（自動で作った一覧）"],
            code_tab(Character, "normal_attack は ここにある"),
            code_tab(Hero, "Hero"),
            code_tab(self.parent, f"親クラス：job_name は ここにある"),
        ]

    def check(self, source):
        result = CheckResult()
        classes = parse_classes(source, result)
        if classes is None:
            return result
        if self.class_name not in classes or len(classes) != 1:
            result.ng(f"クラスを1つだけ 書こう（class {self.class_name}({self.parent.__name__}):）", None)
            return result
        node = classes[self.class_name]
        if bases_of(node) != [self.parent.__name__]:
            result.ng(f"{node.lineno}行目：{self.parent.__name__} を継承しよう → class {self.class_name}({self.parent.__name__}):", node.lineno)
            return result
        result.ok(f"class {self.class_name}({self.parent.__name__}) … {self.parent.__name__} を継承している")
        methods = methods_of(node)
        if "__init__" in methods:
            line = methods["__init__"].lineno
            result.ng(f"{line}行目：この試練では __init__ は書きません（次の試練で 習います）", line)
            return result
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and sub.id == "super":
                result.ng(f"{sub.lineno}行目：super() は 次の試練で 習います。今回は 使わずに 書こう", sub.lineno)
                return result
        for name, count, form in [("job_name", 1, "job_name(self)"), ("normal_attack", 2, "normal_attack(self, target)")]:
            if name not in methods:
                result.ng(f"{name} を オーバーライドしよう（def {form}:）", None)
                return result
            if argument_count(methods[name]) != count:
                line = methods[name].lineno
                result.ng(f"{line}行目：オーバーライドするときは 親と 同じ引数に しよう → def {form}:", line)
                return result
        result.ok(f"job_name を オーバーライド（{self.parent.__name__} の job_name → {self.class_name} の job_name）")
        result.ok(f"normal_attack を オーバーライド（Character の normal_attack → {self.class_name} の normal_attack）")
        log = QuietLog()
        try:
            space = run_code(source, {"Hero": Hero, "Skill": Skill, "Warrior": Warrior, "Mage": Mage, "Priest": Priest})
            job_class = space[self.class_name]
            hero, allies, enemies = job_lab.make_test_world(job_class, self.job)
            name = run_limited(hero.job_name)
            if type(name) != str or name == "":
                result.ng(f"{methods['job_name'].lineno}行目：job_name は 職業名の文字列を return しよう", methods["job_name"].lineno)
                return result
            if name == self.parent_job():
                result.ng(f"{methods['job_name'].lineno}行目：職業名が 親と同じ「{name}」です。新しい職業名に しよう", methods["job_name"].lineno)
                return result
            result.ok(f"{self.member_name}.job_name() → 「{name}」（親の「{self.parent_job()}」ではなく 子の メソッドが 呼ばれた）")
            before = snapshot(allies + enemies)
            seen = set()
            run_limited(hero.normal_attack, enemies[0], seen=seen)
            if job_class.__dict__["normal_attack"].__code__ not in seen:
                result.ng("normal_attack が 呼ばれませんでした", methods["normal_attack"].lineno)
                return result
            if snapshot(allies + enemies) == before:
                result.ng(f"{methods['normal_attack'].lineno}行目：normal_attack で 何も かわりませんでした。self.hit(target, 倍率) などで こうげきしよう",
                          methods["normal_attack"].lineno)
                return result
            message = job_lab.attack_too_strong(job_class, self.job)
            if message is not None:
                result.ng(f"{methods['normal_attack'].lineno}行目：{message}", methods["normal_attack"].lineno)
                return result
            result.ok(f"{self.member_name}.normal_attack(敵) → {self.class_name} の normal_attack が 動いた")
            for number in range(len(hero.skills())):
                message = job_lab.try_skill(job_class, self.job, number)
                if message is not None:
                    result.ng(message, None)
                    return result
            result.ok("skills・use_skill は 親から 受けついで そのまま 使える")
        except Exception as error:
            runtime_ng(result, error)
            return result
        finally:
            log.clear()
        result.passed = True
        result.job_class = job_class
        return result

    def member(self, game):
        for member in game.roster:
            if member.image == self.image:
                return member
        return None

    def promoted(self, game):
        member = self.member(game)
        return member is not None and type(member).__name__ == self.class_name

    def after_pass(self, game, result):
        member = self.member(game)
        if self.promoted(game):
            member.__class__ = result.job_class
            say(f"{member.name}の 動きを 新しいコードに 入れかえた！")

    def action_label(self, game, result):
        if self.member(game) is None or self.promoted(game):
            return None
        return "転職する！"

    def act(self, game, scene, result):
        member = self.member(game)
        member.__class__ = result.job_class
        say(f"{member.name}は {member.job_name()}に 転職した！")

    def pass_note(self, game):
        if self.member(game) is None:
            return f"{self.member_name}が いません"
        return "転職しました！" if self.promoted(game) else "転職できます"


# ---------- 試練3：カプセル化＋継承（魔法剣） ----------
class SwordLesson(Lesson):
    def __init__(self):
        Lesson.__init__(self, "magic_sword", "魔法剣 MagicSword", "class MagicSword(Weapon)", "hagane_no_tsurugi.png",
                        "Weapon を継承して 魔法剣を 作る。super() で 親の 力を 使い、大事な 変数は 非公開に して 守ろう。",
                        [])
        self.parent_tab = "Weapon"

    def info_lines(self):
        return ["親：Weapon（武器）", "その親：Item"]

    def template(self):
        return '''# ==========================================
#  魔法剣の試練：カプセル化 ＋ 継承
# ==========================================
#  Weapon（武器）を継承して、MagicSword（魔法剣）を 作ろう。
#  1. __init__(self, name, image, price, power, description, element)
#       ・super().__init__(name, image, price, power, description) で
#         親（Item）の __init__ を 呼ぶ
#       ・属性 element と、きたえた回数 level（最初は 1）を
#         外から さわれない「非公開」の変数に する
#         → self.__element  self.__level（_ は2つ）
#  2. ゲッター（中身を 読むだけの メソッド）
#       element(self) … 属性を返す
#       level(self)   … レベルを返す
#  3. forge(self) … きたえる
#       ・level が 5 より 小さければ、level を 1、
#         power を 3 上げて True を返す
#       ・もう 5 なら 何もしないで False を返す
#  4. equip(self, hero) を オーバーライドする
#       ・super().equip(hero) で 親の「そうび」を してから、
#         属性の メッセージを 出す
#  合格すると 魔法剣が 手に入り、ギルドで きたえられます。

class MagicSword(Weapon):
    pass
'''

    def hint_lines(self):
        return '''【カプセル化とは】
  大事な データを 外から 直接 書きかえられないように かくして、
  メソッド（ゲッター・forge）を 通してだけ 使わせること。
    sword.__level = 9999   ← 外から こう書いても、クラスの中の __level は かわらない
    sword.forge()          ← 決められた ルール（5まで）でしか ふえない

【super() とは】
  親クラスの メソッドを 呼ぶ。子に __init__ を書くと 親の __init__ は 自動で 動かないので、
  super().__init__(...) で 呼ぶ必要がある（理解度チェック 問題5・6・8）。

【かたち（＿＿＿をうめよう）】
class MagicSword(Weapon):
    def __init__(self, name, image, price, power, description, element):
        super().__init__(＿＿＿)
        self.__element = element
        self.__level = 1

    def element(self):
        return self.__element

    def level(self):
        return ＿＿＿

    def forge(self):
        if self.__level >= 5:
            return False
        self.__level = self.__level + 1
        self.power = ＿＿＿
        return True

    def equip(self, hero):
        super().equip(hero)
        say(f"{self.name}に {self.__element}の 力が やどっている！")
'''.split("\n")

    def reference_tabs(self):
        return [
            ["ヒント", self.hint_lines(), None, "ヒント：魔法剣（カプセル化＋継承）"],
            ["受けつぐもの", chain_summary("MagicSword", [Item, Weapon], [
                "【この試練の ポイント】",
                "  ・__init__ を書くので、super().__init__(…) で Item の __init__ を 呼ぶ",
                "  ・equip を オーバーライドして、中で super().equip(hero) を 呼ぶ",
            ]), None, "MagicSword が 受けつぐもの（自動で作った一覧）"],
            code_tab(Item, "親の親クラス：コンストラクタは ここ"),
            code_tab(Weapon, "親クラス：equip は ここ"),
            code_tab(Armor, "見本：Item を継承した 防具（Weapon の きょうだい）"),
        ]

    def check(self, source):
        result = CheckResult()
        classes = parse_classes(source, result)
        if classes is None:
            return result
        if "MagicSword" not in classes or len(classes) != 1:
            result.ng("クラスを1つだけ 書こう（class MagicSword(Weapon):）", None)
            return result
        node = classes["MagicSword"]
        if bases_of(node) != ["Weapon"]:
            result.ng(f"{node.lineno}行目：Weapon を継承しよう → class MagicSword(Weapon):", node.lineno)
            return result
        result.ok("class MagicSword(Weapon) … Weapon を継承している")
        methods = methods_of(node)
        if "__init__" not in methods:
            result.ng("__init__(self, name, image, price, power, description, element) を 書こう", None)
            return result
        init = methods["__init__"]
        if argument_count(init) != 7:
            result.ng(f"{init.lineno}行目：__init__ の引数は (self, name, image, price, power, description, element) の7つです", init.lineno)
            return result
        if not calls_super(init, "__init__"):
            result.ng(f"{init.lineno}行目：__init__ の中で super().__init__(name, image, price, power, description) を 呼ぼう。"
                      "呼ばないと 親の __init__ が 動かず、self.name などが 作られません", init.lineno)
            return result
        result.ok("__init__ で super().__init__(...) を 呼んでいる")
        private = private_assigns(init)
        public = public_assigns(init)
        for name in ["element", "level"]:
            if name in public:
                result.ng(f"{init.lineno}行目：self.{name} は 外から 書きかえられます。self.__{name}（_ を2つ）に して かくそう", init.lineno)
                return result
        if "__element" not in private or "__level" not in private:
            result.ng(f"{init.lineno}行目：非公開の変数 self.__element と self.__level を 作ろう", init.lineno)
            return result
        result.ok("非公開の変数 self.__element・self.__level がある（カプセル化）")
        for name, count, form in [("element", 1, "element(self)"), ("level", 1, "level(self)"),
                                  ("forge", 1, "forge(self)"), ("equip", 2, "equip(self, hero)")]:
            if name not in methods:
                result.ng(f"メソッド {form} を 書こう", None)
                return result
            if argument_count(methods[name]) != count:
                result.ng(f"{methods[name].lineno}行目：引数は {form} に しよう", methods[name].lineno)
                return result
        if not calls_super(methods["equip"], "equip"):
            line = methods["equip"].lineno
            result.ng(f"{line}行目：equip の中で super().equip(hero) を 呼ぼう（親の そうびの しくみを 使う）", line)
            return result
        result.ok("equip を オーバーライドして、super().equip(hero) を 呼んでいる")
        log = QuietLog()
        try:
            space = run_code(source, {"Weapon": Weapon, "Item": Item})
            sword_class = space["MagicSword"]
            sword = run_limited(sword_class, "テストの剣", "hagane_no_tsurugi.png", 100, 10, "テスト", "ほのお")
            if not hasattr(sword, "name") or not hasattr(sword, "power"):
                result.ng(f"{init.lineno}行目：self.name・self.power が ありません。super().__init__ に 引数を 正しく わたそう", init.lineno)
                return result
            if sword.name != "テストの剣" or sword.power != 10 or sword.price != 100:
                result.ng(f"{init.lineno}行目：super().__init__ に わたす 引数の 順番を たしかめよう（name, image, price, power, description）", init.lineno)
                return result
            if len(private_keys(sword, "MagicSword")) < 2:
                result.ng(f"{init.lineno}行目：非公開の変数が 作られていません（self.__element = element など）", init.lineno)
                return result
            element = run_limited(sword.element)
            level = run_limited(sword.level)
            if element != "ほのお":
                result.ng(f"{methods['element'].lineno}行目：element() は 属性（self.__element）を return しよう", methods["element"].lineno)
                return result
            if level != 1:
                result.ng(f"{methods['level'].lineno}行目：level() は self.__level を return しよう（最初は 1）", methods["level"].lineno)
                return result
            result.ok("ゲッター element()・level() で 中身を 読める")
            answers = []
            for i in range(6):
                answers.append(run_limited(sword.forge))
            line = methods["forge"].lineno
            if answers != [True, True, True, True, False, False]:
                result.ng(f"{line}行目：forge() を6回 呼ぶと {answers} でした。レベル5 までは True、5 からは False に しよう", line)
                return result
            if run_limited(sword.level) != 5:
                result.ng(f"{line}行目：forge() で self.__level を 1 ずつ 上げよう（今 {run_limited(sword.level)}）", line)
                return result
            if sword.power <= 10:
                result.ng(f"{line}行目：forge() で self.power（こうげき力）も 上げよう", line)
                return result
            if sword.power > 10 + 20:
                result.ng(f"{line}行目：forge() で 上がる power が 大きすぎます（10 → {sword.power}）。1回に 3 ずつ 上げよう", line)
                return result
            result.ok(f"forge() で レベル5まで きたえられた（power 10 → {sword.power}）")
            sword.__level = 9999   # 外から 書きかえようとしてみる
            if run_limited(sword.level) != 5:
                result.ng("外から sword.__level = 9999 と 書くと level() が かわってしまいました。self.__level を 使おう", None)
                return result
            result.ok("外から sword.__level = 9999 と 書いても、level() は 5 のまま（カプセル化で 守られている）")
            hero = Warrior("テスト戦士", "allen.png", 60, 10, 14, 9, 8, 0, 0)
            seen = set()
            run_limited(sword.equip, hero, seen=seen)
            if hero.weapon_name != sword.name or hero.attack != 14 + sword.power:
                line = methods["equip"].lineno
                result.ng(f"{line}行目：そうびが できていません。equip の中で super().equip(hero) を 呼ぼう", line)
                return result
            if Weapon.equip.__code__ not in seen:
                result.ng("super().equip(hero) が 呼ばれていません", methods["equip"].lineno)
                return result
            result.ok(f"equip(hero) → 子の equip から super().equip で 親の equip も 動いた（こうげき 14 → {hero.attack}）")
        except Exception as error:
            runtime_ng(result, error)
            return result
        finally:
            log.clear()
        result.passed = True
        result.job_class = sword_class
        return result

    def after_pass(self, game, result):
        if game.magic_sword is not None:
            game.magic_sword.__class__ = result.job_class
            say("魔法剣を 新しいコードに 入れかえた！")

    def action_label(self, game, result):
        return "魔法剣を 受けとる" if game.magic_sword is None else None

    def act(self, game, scene, result):
        sword = result.job_class("ほしくだきの剣", "hagane_no_tsurugi.png", 0, 18, "星の力が やどる 魔法剣", "ひかり")
        holder = game.party.members[0]
        sword.equip(holder)
        game.magic_sword = sword
        game.magic_sword_holder = holder
        say("ギルドで 魔法剣を きたえられるように なった！")

    def pass_note(self, game):
        return "魔法剣を 受けとれます" if game.magic_sword is None else "魔法剣を 持っています"


# ---------- 試練4：ポリモーフィズム（お守り） ----------
CHARM_ICONS = [("star.png", "星"), ("skill_bard_heart.png", "ハート"), ("skill_bard_song.png", "音符"),
               ("skill_knight_light.png", "光"), ("skill_monk_burst.png", "気"), ("skill_archer_rain.png", "雨")]


def charms_in(bag, base=None):
    """お守りぶくろが 持っている お守りの リスト"""
    for value in vars(bag).values():
        if isinstance(value, list) and len(value) > 0:
            ok = True
            for item in value:
                if base is None:
                    if not hasattr(item, "icon") or not hasattr(item, "effect"):
                        ok = False
                elif not isinstance(item, base):
                    ok = False
            if ok:
                return value
    return []


class CharmLesson(Lesson):
    def __init__(self):
        Lesson.__init__(self, "charms", "お守り Charm", "class 〇〇Charm(Charm)", "star.png",
                        "ちがう効果の お守りを 3種類 作り、お守りぶくろで まとめて 発動させる。同じ呼び方で ちがう動き＝ポリモーフィズム。",
                        CHARM_ICONS)
        self.parent_tab = "Charm"

    def info_lines(self):
        return ["親：Charm（charms.py）", "3種類以上 + CharmBag"]

    def template(self):
        return '''# ==========================================
#  お守りの試練：ポリモーフィズム
# ==========================================
#  ポリモーフィズム … 同じ メソッド名で 呼んでも、
#    オブジェクトの クラスごとに ちがう動きを すること。
#  お守りの親クラス Charm は 用意してあります
#  （「クラスを見る」→ Charm）
#     Charm(名前, アイコン)
#     effect(self, allies, enemies) … ターンのはじめの効果
#  1. Charm を継承した お守りを 3種類 以上 作り、
#     それぞれ effect を オーバーライドする
#       例：仲間の HP を回復／仲間の MP を回復／敵全体に 小ダメージ
#  2. CharmBag（お守りぶくろ）クラスを 作る
#       __init__(self) … お守りの オブジェクトを リストで 持つ
#       activate_all(self, allies, enemies)
#         … for で 全部の お守りの effect を 呼ぶ
#         ※ if や isinstance で 種類を しらべない！
#           同じ 呼び方で 全部が それぞれ 動くのが ポリモーフィズム
#  合格すると、戦闘の 毎ターンのはじめに お守りが 発動します。
#  右の アイコンを クリックすると、ファイル名を 入力できるよ。

class HealCharm(Charm):
    pass


class CharmBag:
    pass
'''

    def hint_lines(self):
        return '''【ポリモーフィズムとは】
  for charm in self.charms:
      charm.effect(allies, enemies)    ← 呼び方は 1つだけ
  HealCharm なら 回復、ThunderCharm なら ダメージ … と、
  オブジェクトの クラスによって 動きが かわる。
  新しい お守りを 増やしても、activate_all は 書きなおさなくて いい！

【使える道具】
  仲間.recover_hp(量) / 仲間.recover_mp(量) / 仲間.max_hp / 仲間.hp
  敵.take_damage(量)
  1ターンの上限：敵1体に 25 ダメージ、仲間1人に HP 20・MP 5 回復
  say("文章")           メッセージ欄に 出す

【かたち（＿＿＿をうめよう）】
class HealCharm(Charm):
    def effect(self, allies, enemies):
        say(f"{self.name}が 光った！")
        for ally in allies:
            ally.recover_hp(＿＿＿)


class ManaCharm(Charm):
    def effect(self, allies, enemies):
        ＿＿＿


class ThunderCharm(Charm):
    def effect(self, allies, enemies):
        ＿＿＿


class CharmBag:
    def __init__(self):
        self.charms = [
            HealCharm("いやしの お守り", "skill_bard_heart.png"),
            ＿＿＿,
            ＿＿＿,
        ]

    def activate_all(self, allies, enemies):
        for charm in self.charms:
            charm.effect(＿＿＿)
'''.split("\n")

    def reference_tabs(self):
        import battle as battle_module
        return [
            ["ヒント", self.hint_lines(), None, "ヒント：お守り（ポリモーフィズム）"],
            ["受けつぐもの", chain_summary("〇〇Charm", [Charm], [
                "【この試練の ポイント】",
                "  ・effect を オーバーライドする（親と 同じ引数 self, allies, enemies）",
                "  ・CharmBag は 何も継承しない ふつうの クラス。お守りを「持つ」",
            ]), None, "お守りが 受けつぐもの（自動で作った一覧）"],
            code_tab(Charm, "親クラス：effect を オーバーライドしよう"),
            code_tab(Character, "仲間・敵の もと：recover_hp・take_damage など"),
            code_tab(battle_module.Battle, "参考：ゲームの中の クラス（alive_enemies など）"),
        ]

    def check(self, source):
        result = CheckResult()
        classes = parse_classes(source, result)
        if classes is None:
            return result
        charm_names = descendants(classes, ["Charm"])
        with_effect = []
        for name in charm_names:
            methods = methods_of(classes[name])
            if "effect" in methods:
                if argument_count(methods["effect"]) != 3:
                    line = methods["effect"].lineno
                    result.ng(f"{line}行目：effect の引数は 親と同じ (self, allies, enemies) に しよう", line)
                    return result
                with_effect.append(name)
        if len(with_effect) < 3:
            result.ng(f"Charm を継承して effect を オーバーライドした お守りを 3種類 作ろう（今 {len(with_effect)}種類：{'・'.join(with_effect)}）", None)
            return result
        result.ok(f"Charm の子クラス {len(with_effect)}種類（{'・'.join(with_effect)}）が effect を オーバーライド")
        if "CharmBag" not in classes:
            result.ng("class CharmBag: を 作ろう", None)
            return result
        bag_node = classes["CharmBag"]
        methods = methods_of(bag_node)
        for name, count, form in [("__init__", 1, "__init__(self)"), ("activate_all", 3, "activate_all(self, allies, enemies)")]:
            if name not in methods:
                result.ng(f"CharmBag に {form} を 書こう", bag_node.lineno)
                return result
            if argument_count(methods[name]) != count:
                result.ng(f"{methods[name].lineno}行目：引数は {form} に しよう", methods[name].lineno)
                return result
        activate = methods["activate_all"]
        line = uses_type_check(activate)
        if line is not None:
            result.ng(f"{line}行目：activate_all で お守りの 種類を しらべています。種類を しらべずに、"
                      "全部 同じ charm.effect(allies, enemies) で 呼ぼう（それが ポリモーフィズム）", line)
            return result
        if not has_for(activate) or not has_call(activate, "effect"):
            result.ng(f"{activate.lineno}行目：activate_all では for で 1つずつ 取り出して .effect(allies, enemies) を 呼ぼう", activate.lineno)
            return result
        result.ok("activate_all は 種類を しらべずに for で effect を 呼んでいる")
        log = QuietLog()
        try:
            space = run_code(source, {"Charm": Charm})
            bag = run_limited(space["CharmBag"])
            charms = charms_in(bag, Charm)
            if len(charms) == 0:
                result.ng(f"{methods['__init__'].lineno}行目：CharmBag の __init__ で、お守りの オブジェクトの リストを self.〇〇 に 入れよう",
                          methods["__init__"].lineno)
                return result
            kinds = []
            for charm in charms:
                if not hasattr(charm, "name"):
                    result.ng("お守りに name が ありません。Charm(名前, アイコン) で 作ろう（__init__ を書いたなら super().__init__ も）", None)
                    return result
                if charm.icon is not None and not image_exists(charm.icon):
                    result.ng(f"アイコン「{charm.icon}」が 見つかりません。右の アイコンを クリックして 入力しよう", None)
                    return result
                if type(charm).__name__ not in kinds:
                    kinds.append(type(charm).__name__)
            if len(kinds) < 3:
                result.ng(f"お守りぶくろには ちがう種類の お守りを 3つ以上 入れよう（今 {len(kinds)}種類）", methods["__init__"].lineno)
                return result
            result.ok(f"CharmBag は {len(charms)}個の お守りを 持っている（{len(kinds)}種類）")
            hero, allies, enemies = job_lab.make_test_world(Warrior, job_lab.JOBS[0])
            for ally in allies:
                ally.hp = ally.max_hp // 2
                ally.mp = ally.max_mp // 2
            before = snapshot(allies + enemies)
            seen = set()
            run_limited(bag.activate_all, allies, enemies, seen=seen)
            missing = []
            for charm in charms:
                code = None
                for cls in type(charm).__mro__:
                    if "effect" in cls.__dict__:
                        code = cls.__dict__["effect"].__code__
                        break
                if code not in seen and type(charm).__name__ not in missing:
                    missing.append(type(charm).__name__)
            if len(missing) > 0:
                result.ng(f"{activate.lineno}行目：activate_all で {'・'.join(missing)} の effect が 呼ばれていません", activate.lineno)
                return result
            if snapshot(allies + enemies) == before:
                result.ng("お守りを 発動しても、何も かわりませんでした。回復や ダメージを 入れよう", None)
                return result
            problem = try_charm_bag(bag, 25, 20, 5, set())
            if problem is not None:
                result.ng(problem, None)
                return result
            result.ok(f"bag.activate_all(...) の 1回で、{'・'.join(kinds)} の ちがう effect が 動いた（ポリモーフィズム）")
        except Exception as error:
            runtime_ng(result, error)
            return result
        finally:
            log.clear()
        result.passed = True
        result.job_class = space["CharmBag"]
        return result

    def after_pass(self, game, result):
        if game.charm_bag_key == self.key:
            game.charm_bag = result.job_class()
            say("お守りぶくろを 新しいコードに 入れかえた！")

    def action_label(self, game, result):
        return "お守りを 持つ" if game.charm_bag is None else None

    def act(self, game, scene, result):
        game.charm_bag = result.job_class()
        game.charm_bag_key = self.key
        say("お守りぶくろを 手に入れた！ 戦闘の 毎ターン、お守りが 発動する。")

    def pass_note(self, game):
        return "お守りを 持てます" if game.charm_bag is None else "お守りを 持っています"


# ---------- 試練5：抽象クラス（進化した お守り） ----------
class AbstractLesson(Lesson):
    def __init__(self):
        Lesson.__init__(self, "abstract_charms", "進化した お守り", "class AbstractCharm(ABC)", "star.png",
                        "「かならず 書くこと」を 決めた 抽象クラスを 作り、書きわすれた お守りは 作れないように する。",
                        CHARM_ICONS)
        self.parent_tab = "Charm"

    def info_lines(self):
        return ["親：ABC（Pythonの部品）", "3種類以上 + CharmBag"]

    def template(self):
        return '''# ==========================================
#  進化した お守りの試練：抽象クラス
# ==========================================
#  試練4の Charm は、子クラスが effect を 書きわすれても
#  エラーに ならず、何も起きない お守りが できてしまう。
#  抽象クラス … そのままでは オブジェクトを 作れない クラス。
#   「子クラスは これを かならず 書くこと」と 約束させる。
#  1. class AbstractCharm(ABC):
#       __init__(self, name, icon) … self.name と self.icon
#       @abstractmethod を つけた メソッドを 2つ（中身は pass）
#         message(self)  … 発動のことば（文字列を返す）
#         effect(self, allies, enemies) … 効果
#       activate(self, allies, enemies) … ふつうの メソッド
#         say で message() を 出してから、effect を 呼ぶ
#  2. AbstractCharm を継承した お守りを 3種類 以上
#       message と effect を 両方 書く
#  3. class CharmBag:（試練4と 同じ 形）
#       __init__(self) … お守りの リストを 持つ
#       activate_all(self, allies, enemies)
#         … for で 全部の お守りの activate を 呼ぶ
#  1ターンの上限：敵1体に 35 ダメージ・
#                 仲間1人に HP 25 / MP 6 回復
#  合格すると、お守りぶくろが 進化します。

from abc import ABC, abstractmethod


class AbstractCharm(ABC):
    pass
'''

    def hint_lines(self):
        return '''【抽象クラスとは】
  ABC を継承して、@abstractmethod を つけた メソッドを 持つ クラス。
    AbstractCharm("x", None)     ← エラー！ そのままでは 作れない
  子クラスが message か effect を 書きわすれたときも、作るときに エラーになる。
  → まちがいに すぐ 気づける。「かならず ある」と 安心して 呼べる。

【試練4の Charm との ちがい】
  Charm         … effect を わすれても 作れる（何も起きない お守りに なる）
  AbstractCharm … effect を わすれると 作れない

【かたち（＿＿＿をうめよう）】
from abc import ABC, abstractmethod


class AbstractCharm(ABC):
    def __init__(self, name, icon):
        self.name = name
        self.icon = icon

    @abstractmethod
    def message(self):
        pass

    @abstractmethod
    def effect(self, allies, enemies):
        ＿＿＿

    def activate(self, allies, enemies):
        say(self.message())
        self.＿＿＿


class HealCharm(AbstractCharm):
    def message(self):
        return f"{self.name}が あたたかく 光った！"

    def effect(self, allies, enemies):
        for ally in allies:
            ally.recover_hp(15)


class CharmBag:
    def __init__(self):
        self.charms = [HealCharm("いやしの お守り", "skill_bard_heart.png"), ＿＿＿]

    def activate_all(self, allies, enemies):
        for charm in self.charms:
            charm.＿＿＿
'''.split("\n")

    def reference_tabs(self):
        return [
            ["ヒント", self.hint_lines(), None, "ヒント：進化した お守り（抽象クラス）"],
            code_tab(Charm, "くらべてみよう：試練4の親クラス（effect を わすれても 作れる）"),
            code_tab(Character, "仲間・敵の もと：recover_hp・take_damage など"),
        ]

    def check(self, source):
        result = CheckResult()
        classes = parse_classes(source, result, allow_abc=True)
        if classes is None:
            return result
        if not check_abc_import(source, result):
            return result
        if "AbstractCharm" not in classes:
            result.ng("class AbstractCharm(ABC): を 作ろう", None)
            return result
        base = classes["AbstractCharm"]
        if bases_of(base) != ["ABC"]:
            result.ng(f"{base.lineno}行目：ABC を継承しよう → class AbstractCharm(ABC):", base.lineno)
            return result
        methods = methods_of(base)
        for name, count, form in [("__init__", 3, "__init__(self, name, icon)"), ("message", 1, "message(self)"),
                                  ("effect", 3, "effect(self, allies, enemies)"),
                                  ("activate", 3, "activate(self, allies, enemies)")]:
            if not check_method(result, methods, name, count, form, base):
                return result
        for name in ["message", "effect"]:
            if "abstractmethod" not in decorators_of(methods[name]):
                line = methods[name].lineno
                result.ng(f"{line}行目：def {name} の すぐ上に @abstractmethod を つけよう", line)
                return result
        activate = methods["activate"]
        if "abstractmethod" in decorators_of(activate):
            result.ng(f"{activate.lineno}行目：activate は 全部の お守りで 同じ動きなので、@abstractmethod を つけずに 中身を 書こう", activate.lineno)
            return result
        for name in ["message", "effect"]:
            if not has_call(activate, name):
                result.ng(f"{activate.lineno}行目：activate の中で self.{name}(…) を 呼ぼう", activate.lineno)
                return result
        result.ok("AbstractCharm(ABC)：message と effect が @abstractmethod、activate は 共通の 動き")
        kinds = descendants(classes, ["AbstractCharm"])
        if len(kinds) < 3:
            result.ng(f"AbstractCharm を継承した お守りを 3種類 作ろう（今 {len(kinds)}種類）", None)
            return result
        for name in kinds:
            sub_methods = methods_of(classes[name])
            for method, count, form in [("message", 1, "message(self)"), ("effect", 3, "effect(self, allies, enemies)")]:
                if method in sub_methods and argument_count(sub_methods[method]) != count:
                    line = sub_methods[method].lineno
                    result.ng(f"{line}行目：引数は 親と同じ {form} に しよう", line)
                    return result
        if "CharmBag" not in classes:
            result.ng("class CharmBag: を 作ろう", None)
            return result
        bag_methods = methods_of(classes["CharmBag"])
        for name, count, form in [("__init__", 1, "__init__(self)"), ("activate_all", 3, "activate_all(self, allies, enemies)")]:
            if not check_method(result, bag_methods, name, count, form, classes["CharmBag"]):
                return result
        activate_all = bag_methods["activate_all"]
        line = uses_type_check(activate_all)
        if line is not None:
            result.ng(f"{line}行目：種類を しらべずに、全部 同じ charm.activate(allies, enemies) で 呼ぼう", line)
            return result
        if not has_for(activate_all) or not has_call(activate_all, "activate"):
            result.ng(f"{activate_all.lineno}行目：activate_all では for で 1つずつ 取り出して .activate(allies, enemies) を 呼ぼう", activate_all.lineno)
            return result
        log = QuietLog()
        try:
            space = run_code(source, {})
            abstract = space["AbstractCharm"]
            forgot = type("ForgotCharm", (abstract,), {})   # 何も書いていない 子クラス
            for cls, label in [(abstract, "AbstractCharm"), (forgot, "message・effect を 書きわすれた 子クラス")]:
                try:
                    run_limited(cls, "テスト", None)
                    result.ng(f"{base.lineno}行目：{label}の オブジェクトが 作れてしまいました。@abstractmethod を たしかめよう", base.lineno)
                    return result
                except TypeError as error:
                    if "abstract" not in str(error):
                        raise
                result.ok(f"{label} … 作ろうとすると エラーになる（約束を 守らせている）")
            bag = run_limited(space["CharmBag"])
            charms = charms_in(bag, abstract)
            kinds = []
            for charm in charms:
                if not hasattr(charm, "name") or not hasattr(charm, "icon"):
                    result.ng(f"{methods['__init__'].lineno}行目：お守りに self.name・self.icon が ありません", methods["__init__"].lineno)
                    return result
                if charm.icon is not None and not image_exists(charm.icon):
                    result.ng(f"アイコン「{charm.icon}」が 見つかりません。右の アイコンを クリックして 入力しよう", None)
                    return result
                if type(charm).__name__ not in kinds:
                    kinds.append(type(charm).__name__)
            if len(kinds) < 3:
                line = bag_methods["__init__"].lineno
                result.ng(f"{line}行目：お守りぶくろの リストに、ちがう種類の お守りを 3つ以上 入れよう（今 {len(kinds)}種類）", line)
                return result
            for charm in charms:
                text = run_limited(charm.message)
                if type(text) != str or text == "":
                    line = classes[type(charm).__name__].lineno
                    result.ng(f"{line}行目：{type(charm).__name__} の message は 文字列を return しよう", line)
                    return result
            seen = set()
            problem = try_charm_bag(bag, 35, 25, 6, seen)
            for charm in charms:
                if real_code(type(charm).effect) not in seen:
                    result.ng(f"{type(charm).__name__} の effect が 呼ばれていません。activate の 中を たしかめよう", activate.lineno)
                    return result
            if problem is not None:
                result.ng(problem, None)
                return result
            result.ok(f"activate_all → 共通の activate → {'・'.join(kinds)} の それぞれの effect が 動いた")
        except Exception as error:
            runtime_ng(result, error)
            return result
        finally:
            log.clear()
        result.passed = True
        result.job_class = space["CharmBag"]
        return result

    def after_pass(self, game, result):
        if game.charm_bag_key == self.key:
            game.charm_bag = result.job_class()
            say("お守りぶくろを 新しいコードに 入れかえた！")

    def action_label(self, game, result):
        return "お守りを 進化" if game.charm_bag_key != self.key else None

    def act(self, game, scene, result):
        game.charm_bag = result.job_class()
        game.charm_bag_key = self.key
        say("お守りぶくろが 進化した！ 前より 強い お守りが 発動する。")

    def pass_note(self, game):
        return "お守りを 進化できます" if game.charm_bag_key != self.key else "進化した お守りです"


# ---------- 試練6：デコレーター（必殺技） ----------
class DecoratorLesson(Lesson):
    def __init__(self):
        Lesson.__init__(self, "ultimate", "必殺技 Ultimate", "class Ultimate", "skill_monk_burst.png",
                        "@property で ゲージを 守り、自分で作った デコレーターで 必殺技に 演出を つける。",
                        [])
        self.parent_tab = "Character"

    def info_lines(self):
        return ["親：なし", "関数 announce + Ultimate"]

    def template(self):
        return '''# ==========================================
#  必殺技の試練：デコレーター
# ==========================================
#  デコレーター … 関数や メソッドの 上に @名前 と 書いて、
#    中身を 書きかえずに 働きを つけ足す しくみ。
#  1. 自分の デコレーターを 作る（クラスの外に 書く）
#       def announce(func):
#         ・中で def wrapper(self, user, enemies): を 作る
#             say で 演出を 出す → func(self, user, enemies)
#             を 呼ぶ（あとにも 演出を 足してよい）
#         ・最後に return wrapper（かっこは つけない）
#  2. class Ultimate:
#       __init__(self) … self.name = "技の名前"
#                        self.__gauge = 0（非公開）
#       @property の gauge(self) … ゲージを返す
#       @gauge.setter の gauge(self, value)
#         … 0 から 100 の 間に おさめて 入れる
#       @property の ready(self) … 100 以上なら True
#       @announce を つけた strike(self, user, enemies)
#         … user.hit(敵, 倍率) で 敵 全体を こうげき
#           （倍率は 敵1体に あわせて 3.5 まで）
#  合格すると、行動するたびに ゲージが たまり、100 になると
#  戦闘に「必殺技」ボタンが 出ます。

def announce(func):
    pass


class Ultimate:
    pass
'''

    def hint_lines(self):
        return '''【デコレーターとは】
  @announce
  def strike(self, user, enemies): …
  は、strike = announce(strike) と 同じ意味。
  announce は「もとの関数 func」を もらって、
  「演出 ＋ もとの関数」の 新しい関数 wrapper を 返す。
  → strike の 中身を 書きかえずに、演出を つけ足せる！

【@property とは】 Python が 用意している デコレーター
  メソッドを、かっこ なしで 変数のように 読めるように する。
    技.gauge          ← 読むと @property の gauge が 動く
    技.gauge = 500    ← 入れると @gauge.setter の gauge が 動く（100 に おさまる）
    技.ready          ← setter が ないので 読むだけ
  試練3の ゲッター level() より すっきり 書けて、カプセル化も できる。

【かたち（＿＿＿をうめよう）】
def announce(func):
    def wrapper(self, user, enemies):
        say(f"{user.name}の 必殺技！ {self.name}！！")
        ＿＿＿
    return ＿＿＿


class Ultimate:
    def __init__(self):
        self.name = "スターバースト"
        self.__gauge = 0

    @property
    def gauge(self):
        return self.__gauge

    @gauge.setter
    def gauge(self, value):
        self.__gauge = max(0, min(100, ＿＿＿))

    @property
    def ready(self):
        return ＿＿＿

    @announce
    def strike(self, user, enemies):
        for enemy in enemies:
            user.hit(enemy, ＿＿＿)

【もっと くわしく】
  wrapper(*args) と 書くと、引数が いくつの 関数にも 使える デコレーターに なる。
  試練5の @abstractmethod も デコレーターの なかま。
'''.split("\n")

    def reference_tabs(self):
        return [
            ["ヒント", self.hint_lines(), None, "ヒント：必殺技（デコレーター）"],
            code_tab(Character, "user（使う仲間）と enemies（敵）の もと：hit は ここ"),
        ]

    def check(self, source):
        result = CheckResult()
        functions = {}
        classes = parse_classes(source, result, functions=functions)
        if classes is None:
            return result
        if "announce" not in functions:
            result.ng("クラスの外に def announce(func): を 書こう", None)
            return result
        if not check_decorator(result, functions["announce"]):
            return result
        result.ok("announce(func) … 演出を足した wrapper を 返す デコレーター")
        if "Ultimate" not in classes:
            result.ng("class Ultimate: を 作ろう", None)
            return result
        node = classes["Ultimate"]
        if len(node.bases) > 0:
            result.ng(f"{node.lineno}行目：Ultimate は 何も 継承しません → class Ultimate:", node.lineno)
            return result
        methods = methods_of(node)
        if not check_method(result, methods, "__init__", 1, "__init__(self)", node):
            return result
        init = methods["__init__"]
        if "__gauge" not in private_assigns(init):
            result.ng(f"{init.lineno}行目：ゲージは 非公開の変数 self.__gauge = 0 に しよう", init.lineno)
            return result
        for name in ["gauge", "ready"]:
            getter = decorated_method(node, name, "property")
            if getter is None:
                line = methods[name].lineno if name in methods else node.lineno
                result.ng(f"{line}行目：@property を つけた def {name}(self): を 書こう", line)
                return result
            if argument_count(getter) != 1:
                result.ng(f"{getter.lineno}行目：@property の メソッドの 引数は self だけです", getter.lineno)
                return result
        setter = decorated_method(node, "gauge", "gauge.setter")
        if setter is None or argument_count(setter) != 2:
            line = setter.lineno if setter is not None else node.lineno
            result.ng(f"{line}行目：@gauge.setter を つけた def gauge(self, value): を 書こう", line)
            return result
        if not check_method(result, methods, "strike", 3, "strike(self, user, enemies)", node):
            return result
        strike = methods["strike"]
        if decorators_of(strike) != ["announce"]:
            result.ng(f"{strike.lineno}行目：def strike の すぐ上に @announce を つけよう", strike.lineno)
            return result
        result.ok("@property の gauge・ready、@gauge.setter、@announce の strike が ある")
        log = QuietLog()
        try:
            space = run_code(source, {})
            cls = space["Ultimate"]
            ultimate = run_limited(cls)
            if type(getattr(ultimate, "name", None)) != str or ultimate.name == "":
                result.ng(f"{init.lineno}行目：self.name に 技の名前（文字列）を 入れよう", init.lineno)
                return result
            getter = decorated_method(node, "gauge", "property")
            ready = decorated_method(node, "ready", "property")
            if run_limited(getattr, ultimate, "gauge") != 0:
                result.ng(f"{getter.lineno}行目：gauge は self.__gauge を return しよう（最初は 0）", getter.lineno)
                return result
            for value, wanted in [(30, 30), (500, 100), (-5, 0)]:
                run_limited(setattr, ultimate, "gauge", value)
                got = run_limited(getattr, ultimate, "gauge")
                if got != wanted:
                    result.ng(f"{setter.lineno}行目：技.gauge = {value} の あと、gauge が {got} に なりました。{wanted} に なるように しよう", setter.lineno)
                    return result
            result.ok("技.gauge = 500 と 入れても 100 に おさまる（setter が 守っている）")
            for value, wanted in [(0, False), (99, False), (100, True)]:
                run_limited(setattr, ultimate, "gauge", value)
                got = run_limited(getattr, ultimate, "ready")
                if got is not wanted:
                    result.ng(f"{ready.lineno}行目：ゲージが {value} のとき、ready は {wanted} を return しよう（今 {got}）", ready.lineno)
                    return result
            result.ok("技.ready … かっこ なしで 読める（@property）")
            seen = set()
            before = len(messages.LOG)
            job = job_lab.JOBS[0]
            hero, allies, enemies = job_lab.make_test_world(Warrior, job)
            hp = [enemy.hp for enemy in enemies]
            run_limited(cls.strike, ultimate, hero, enemies, seen=seen)
            if real_code(cls.__dict__["strike"]) not in seen:
                line = functions["announce"].lineno
                result.ng(f"{line}行目：wrapper の中で もとの 関数 func(self, user, enemies) を 呼ぼう", line)
                return result
            if [enemy.hp for enemy in enemies] == hp:
                result.ng(f"{strike.lineno}行目：strike で 敵に ダメージを あたえよう（user.hit(敵, 倍率)）", strike.lineno)
                return result
            if len(messages.LOG) == before:
                result.ng("say で 演出を 出そう", functions["announce"].lineno)
                return result

            def action(hero, allies, enemies):
                run = cls()
                run.gauge = 100
                run.strike(hero, enemies)

            for level in [1, 10]:
                rate = job_lab.measure(Warrior, job, level, action)[0]
                if rate > 3.5 * job_lab.TOLERANCE:
                    result.ng(f"{strike.lineno}行目：必殺技が 強すぎます（こうげき力の 約{rate:.1f}倍）。敵1体に あわせて 3.5倍 までに しよう", strike.lineno)
                    return result
            result.ok("strike(...) → wrapper の 演出 → もとの strike の 順に 動いた（デコレーター）")
        except Exception as error:
            runtime_ng(result, error)
            return result
        finally:
            log.clear()
        result.passed = True
        result.job_class = cls
        return result

    def after_pass(self, game, result):
        if game.ultimate is not None:
            game.ultimate = result.job_class()
            say("必殺技を 新しいコードに 入れかえた！")

    def action_label(self, game, result):
        return "必殺技を おぼえる" if game.ultimate is None else None

    def act(self, game, scene, result):
        game.ultimate = result.job_class()
        say(f"必殺技「{game.ultimate.name}」を おぼえた！ 行動すると ゲージが たまる。")

    def pass_note(self, game):
        return "必殺技を おぼえられます" if game.ultimate is None else "必殺技を おぼえています"


# ---------- 試練7：チャレンジ（闘技場） ----------
MONSTER_IMAGES = [("slime.png", "スライム"), ("bat.png", "こうもり"), ("goblin.png", "ゴブリン"),
                  ("mushroom.png", "キノコ"), ("skeleton.png", "がいこつ"), ("golem.png", "ゴーレム"),
                  ("darkmage.png", "メイジ")]
LIMITS = {"hp": 400, "attack": 40, "defense": 25, "speed": 30}


class ArenaLesson(Lesson):
    def __init__(self):
        Lesson.__init__(self, "arena_final", "闘技場 Arena", "ArenaMonster(Monster, ABC)", "golem.png",
                        "まものの クラスを 設計して、自分だけの 闘技場を 作る。いままでの 試練 1〜6 で 習ったことを ぜんぶ 使う。",
                        MONSTER_IMAGES)
        self.parent_tab = "Monster"

    def info_lines(self):
        return ["親：Monster と ABC", "チャレンジ問題"]

    def template(self):
        return '''# ==========================================
#  チャレンジ：闘技場の まものを 設計しよう
#   いままでの 試練 1〜6 で 習ったことを ぜんぶ 使う
# ==========================================
#  0. def announce(func): … 自分の デコレーター
#       wrapper(self, members) で 演出 → func(self, members)
#  1. class ArenaMonster(Monster, ABC):  ← 抽象クラス
#       __init__(self, name, image, hp, attack, defense, speed, rank)
#         ・super().__init__(name, image, hp, 0, attack,
#                            defense, speed, けいけんち, お金)
#           けいけんち・お金は rank から 計算（例：rank * 10）
#         ・self.set_skill(名前, 倍率, 確率, 全体なら True)
#         ・いかり を 非公開の変数 self.__rage = 0 で 持つ
#       @property の rage(self) … いかりを返す
#       add_rage(self, amount) … いかりを ふやす
#                                （0 から 100 の 間）
#       take_damage(self, damage) を オーバーライド
#         ・dealt = super().take_damage(damage) の あとで
#           いかりを ふやして、dealt を return
#       @abstractmethod の special(self, members) … 必殺技
#       act(self, members) を オーバーライド
#         ・いかりが たまったら self.special(members)、
#           そうでなければ super().act(members)
#  2. ArenaMonster を継承した まものを 2種類 以上
#       special を 書く（どれか1つには @announce を つける）
#  3. class Arena:  （まものを「持つ」＝ コンポジション）
#       __init__(self) … ちがう種類の まものを 2〜4体 作り、
#                         非公開の リスト self.__monsters に 入れる
#       monsters(self) … まものの リストを返す
#       title(self)    … 闘技場の 名前を返す
#  強さの上限：HP 400・こうげき 40・ぼうぎょ 25・すばやさ 30
#  右の 画像を クリックすると、ファイル名を 入力できるよ。

from abc import ABC, abstractmethod


def announce(func):
    pass


class ArenaMonster(Monster, ABC):
    pass
'''

    def hint_lines(self):
        return '''【この チャレンジで 使うもの】
  継承・super   … ArenaMonster(Monster, ABC)、super().__init__(…) など
  カプセル化   … self.__rage、self.__monsters
  オーバーライド … take_damage・act を 書きなおす
  ポリモーフィズム … どの まものにも 同じ m.act(仲間) → ちがう special が 動く
  抽象クラス   … @abstractmethod の special を 子クラスに かならず 書かせる
  デコレーター … @property の rage、自分で作った @announce
  コンポジション … Arena が まものたちを「持つ」（継承ではない）

【(Monster, ABC) とは】
  親を 2つ 書いている。Monster の 力を 受けつぎながら、抽象クラスにも なる。

【かたち（＿＿＿をうめよう）】
def announce(func):
    def wrapper(self, members):
        say(f"――― {self.name}の いかりが ばくはつ！ ―――")
        func(self, members)
    return wrapper


class ArenaMonster(Monster, ABC):
    def __init__(self, name, image, hp, attack, defense, speed, rank):
        super().__init__(name, image, hp, 0, attack, defense, speed, rank * 10, rank * 15)
        self.set_skill("ひっかき", 1.3, 20, False)
        self.__rage = 0

    @property
    def rage(self):
        return ＿＿＿

    def add_rage(self, amount):
        self.__rage = max(0, min(100, ＿＿＿))

    def take_damage(self, damage):
        dealt = super().take_damage(damage)
        self.add_rage(＿＿＿)
        return dealt

    @abstractmethod
    def special(self, members):
        pass

    def act(self, members):
        if self.rage >= 50:
            self.special(members)
            self.add_rage(-50)
        else:
            ＿＿＿


class FireLizard(ArenaMonster):
    @announce
    def special(self, members):
        for member in members:
            self.hit(member, 0.8)


class Arena:
    def __init__(self):
        self.__monsters = [
            FireLizard("ほのおトカゲ", "golem.png", 120, 20, 10, 8, 3),
            ＿＿＿,
        ]

    def monsters(self):
        return self.__monsters

    def title(self):
        return ＿＿＿
'''.split("\n")

    def reference_tabs(self):
        return [
            ["ヒント", self.hint_lines(), None, "ヒント：闘技場（チャレンジ）"],
            ["受けつぐもの", chain_summary("ArenaMonster", [Character, Monster], [
                "【この試練の ポイント】",
                "  ・take_damage は Character に、act は Monster に ある（オーバーライドできる）",
                "  ・Arena は 何も継承しない。まものを リストで「持つ」",
            ]), None, "ArenaMonster が 受けつぐもの（自動で作った一覧）"],
            code_tab(Character, "親の親クラス：take_damage・hit は ここ"),
            code_tab(Monster, "親クラス：set_skill・act は ここ"),
            code_tab(Boss, "見本：Monster を継承した ボス"),
        ]

    def check(self, source):
        result = CheckResult()
        functions = {}
        classes = parse_classes(source, result, allow_abc=True, functions=functions)
        if classes is None:
            return result
        if not check_abc_import(source, result):
            return result
        if "announce" not in functions:
            result.ng("クラスの外に def announce(func): を 書こう（自分の デコレーター）", None)
            return result
        if not check_decorator(result, functions["announce"]):
            return result
        result.ok("announce(func) … 自分で作った デコレーター")
        if "ArenaMonster" not in classes:
            result.ng("class ArenaMonster(Monster, ABC): を 作ろう", None)
            return result
        base = classes["ArenaMonster"]
        if bases_of(base) != ["Monster", "ABC"]:
            result.ng(f"{base.lineno}行目：Monster と ABC を継承しよう → class ArenaMonster(Monster, ABC):", base.lineno)
            return result
        methods = methods_of(base)
        if "__init__" not in methods or argument_count(methods["__init__"]) != 8:
            result.ng(f"{base.lineno}行目：__init__(self, name, image, hp, attack, defense, speed, rank) を 書こう", base.lineno)
            return result
        init = methods["__init__"]
        if not calls_super(init, "__init__"):
            result.ng(f"{init.lineno}行目：super().__init__(...) で 親（Character）の __init__ を 呼ぼう", init.lineno)
            return result
        if len(private_assigns(init)) == 0:
            result.ng(f"{init.lineno}行目：いかりを 非公開の変数 self.__rage に しよう", init.lineno)
            return result
        for name, count, form in [("rage", 1, "rage(self)"), ("add_rage", 2, "add_rage(self, amount)"),
                                  ("take_damage", 2, "take_damage(self, damage)"),
                                  ("special", 2, "special(self, members)"), ("act", 2, "act(self, members)")]:
            if name not in methods:
                result.ng(f"ArenaMonster に {form} を 書こう", base.lineno)
                return result
            if argument_count(methods[name]) != count:
                result.ng(f"{methods[name].lineno}行目：引数は {form} に しよう", methods[name].lineno)
                return result
        if not calls_super(methods["take_damage"], "take_damage"):
            line = methods["take_damage"].lineno
            result.ng(f"{line}行目：take_damage の中で super().take_damage(damage) を 呼ぼう", line)
            return result
        for name, decorator in [("rage", "property"), ("special", "abstractmethod")]:
            if decorator not in decorators_of(methods[name]):
                line = methods[name].lineno
                result.ng(f"{line}行目：def {name} の すぐ上に @{decorator} を つけよう", line)
                return result
        if not has_call(methods["act"], "special") or not calls_super(methods["act"], "act"):
            line = methods["act"].lineno
            result.ng(f"{line}行目：act では、いかりが たまったら self.special(members)、そうでなければ super().act(members) を 呼ぼう", line)
            return result
        result.ok("ArenaMonster：super・非公開の変数・@property・@abstractmethod・オーバーライド")
        kinds = []
        announced = False
        for name in descendants(classes, ["ArenaMonster"]):
            sub_methods = methods_of(classes[name])
            if "special" in sub_methods:
                if argument_count(sub_methods["special"]) != 2:
                    line = sub_methods["special"].lineno
                    result.ng(f"{line}行目：special の引数は 親と同じ (self, members) に しよう", line)
                    return result
                kinds.append(name)
                if "announce" in decorators_of(sub_methods["special"]):
                    announced = True
        if len(kinds) < 2:
            result.ng(f"ArenaMonster を継承して special を 書いた まものを 2種類 作ろう（今 {len(kinds)}種類）", None)
            return result
        if not announced:
            line = methods_of(classes[kinds[0]])["special"].lineno
            result.ng(f"{line}行目：どれか1つの special の すぐ上に @announce を つけよう", line)
            return result
        result.ok(f"special を 書いた まもの {len(kinds)}種類（{'・'.join(kinds)}）と @announce")
        if "Arena" not in classes:
            result.ng("class Arena: を 作ろう（まものたちを 持つ クラス）", None)
            return result
        arena_node = classes["Arena"]
        arena_methods = methods_of(arena_node)
        for name, form in [("__init__", "__init__(self)"), ("monsters", "monsters(self)"), ("title", "title(self)")]:
            if name not in arena_methods or argument_count(arena_methods[name]) != 1:
                result.ng(f"Arena に {form} を 書こう", arena_node.lineno)
                return result
        if len(private_assigns(arena_methods["__init__"])) == 0:
            line = arena_methods["__init__"].lineno
            result.ng(f"{line}行目：まものの リストは 非公開の変数 self.__monsters に しよう", line)
            return result
        result.ok("Arena：まものの リストを 非公開で 持つ（コンポジション＋カプセル化）")
        log = QuietLog()
        try:
            space = run_code(source, {"Monster": Monster})
            arena_class = space["Arena"]
            arena = run_limited(arena_class)
            title = run_limited(arena.title)
            if type(title) != str or title == "":
                result.ng(f"{arena_methods['title'].lineno}行目：title は 闘技場の名前（文字列）を return しよう", arena_methods["title"].lineno)
                return result
            monsters = run_limited(arena.monsters)
            if type(monsters) != list or not (2 <= len(monsters) <= 4):
                result.ng(f"{arena_methods['monsters'].lineno}行目：monsters() は まもの 2〜4体の リストを return しよう", arena_methods["monsters"].lineno)
                return result
            types = []
            for monster in monsters:
                if not isinstance(monster, space["ArenaMonster"]):
                    result.ng("Arena の まものは ArenaMonster の 子クラスの オブジェクトに しよう", arena_methods["__init__"].lineno)
                    return result
                if not hasattr(monster, "name") or not hasattr(monster, "hp"):
                    result.ng(f"{init.lineno}行目：まものに name・hp が ありません。super().__init__ に 引数を 正しく わたそう", init.lineno)
                    return result
                if not image_exists(monster.image):
                    result.ng(f"{monster.name}の 画像「{monster.image}」が 見つかりません。右の 画像を クリックして 入力しよう", arena_methods["__init__"].lineno)
                    return result
                for stat in LIMITS:
                    value = getattr(monster, "max_hp" if stat == "hp" else stat)
                    if value < 1 or value > LIMITS[stat]:
                        result.ng(f"{monster.name}の {stat} が {value} です。1〜{LIMITS[stat]} に しよう", arena_methods["__init__"].lineno)
                        return result
                if len(private_keys(monster, "ArenaMonster")) == 0:
                    result.ng(f"{init.lineno}行目：非公開の変数（self.__rage）が 作られていません", init.lineno)
                    return result
                if type(monster).__name__ not in types:
                    types.append(type(monster).__name__)
            if len(types) < 2:
                result.ng(f"{arena_methods['__init__'].lineno}行目：ちがう種類の まものを 2種類 以上 入れよう", arena_methods["__init__"].lineno)
                return result
            if len(private_keys(arena, "Arena")) == 0:
                result.ng("Arena に 非公開の変数（self.__monsters）が ありません", arena_methods["__init__"].lineno)
                return result
            result.ok(f"Arena().monsters() → {'・'.join(m.name for m in monsters)}（{title}）")
            monster = monsters[0]
            if run_limited(getattr, monster, "rage") != 0:
                result.ng(f"{methods['rage'].lineno}行目：最初の いかり（rage）は 0 に しよう", methods["rage"].lineno)
                return result
            hp = monster.hp
            dealt = run_limited(monster.take_damage, 10)
            line = methods["take_damage"].lineno
            if type(dealt) != int or monster.hp != hp - dealt:
                result.ng(f"{line}行目：take_damage は super().take_damage(damage) の 結果を return しよう", line)
                return result
            if run_limited(getattr, monster, "rage") <= 0:
                result.ng(f"{line}行目：ダメージを 受けたら いかりを ふやそう（self.add_rage(…)）", line)
                return result
            run_limited(monster.add_rage, 1000)
            if run_limited(getattr, monster, "rage") > 100:
                result.ng(f"{methods['add_rage'].lineno}行目：いかりが 100 を こえました（{monster.rage}）。100 までに おさめよう", methods["add_rage"].lineno)
                return result
            result.ok("take_damage → 親の 処理（super）の あとで いかりが ふえる。いかりは 100 まで")
            arena = run_limited(arena_class)
            heroes = []
            for i in range(3):
                heroes.append(Warrior(f"テスト{i}", "allen.png", 999, 10, 14, 9, 8, 0, 0))
            seen = set()
            before = snapshot(heroes)
            for turn in range(10):
                for monster in run_limited(arena.monsters):
                    if monster.is_alive():
                        run_limited(monster.act, heroes, seen=seen)
                        run_limited(monster.take_damage, 4)
            if snapshot(heroes) == before:
                result.ng("10ターン 戦っても 仲間が ダメージを 受けませんでした。act や special で こうげきしよう", None)
                return result
            for monster in run_limited(run_limited(arena_class).monsters):
                for i in range(5):     # いかりを 100 に して 行動させると、special が 動くはず
                    run_limited(monster.add_rage, 100)
                    run_limited(monster.act, heroes, seen=seen)
            missing = []
            for name in kinds:
                if name in types and real_code(space[name].__dict__["special"]) not in seen:
                    missing.append(name)
            if len(missing) > 0:
                result.ng(f"いかりが 100 でも {'・'.join(missing)} の special が 動きませんでした。act の if を たしかめよう", methods["act"].lineno)
                return result
            result.ok(f"どの まものにも 同じ m.act(仲間) で、{'・'.join(t for t in types if t in kinds)} の ちがう special が 動いた（ポリモーフィズム）")
        except Exception as error:
            runtime_ng(result, error)
            return result
        finally:
            log.clear()
        result.passed = True
        result.job_class = arena_class
        return result

    def action_label(self, game, result):
        return "闘技場へ！"

    def act(self, game, scene, result):
        scene.leave(None)   # 下書きを 保存してから 戦闘へ
        game.start_arena(result.job_class)

    def pass_note(self, game):
        return "闘技場を 制覇した！" if is_passed("arena_final_win") else "闘技場で 戦えます"


# ----------------------------------------------
# 試練の段階
# ----------------------------------------------
class Stage:
    def __init__(self, number, title, theme, description, lessons, need_all):
        self.number = number
        self.title = title
        self.theme = theme
        self.description = description
        self.lessons = lessons
        self.need_all = need_all   # True なら全部、False なら どれか1つで クリア

    def passed_count(self):
        count = 0
        for lesson in self.lessons:
            if is_passed(lesson.key):
                count = count + 1
        return count

    def cleared(self):
        if self.need_all:
            return self.passed_count() == len(self.lessons)
        return self.passed_count() >= 1


def make_stages():
    jobs = []
    for job in job_lab.JOBS:
        jobs.append(JobLesson(job))
    promotions = [
        PromotionLesson("promote_warrior", Warrior, "Swordmaster", "剣聖", "allen.png", "アレン", (60, 10, 14, 9, 8),
                        "2回こうげき など。"),
        PromotionLesson("promote_mage", Mage, "Sage", "賢者", "mina.png", "ミナ", (38, 30, 7, 5, 11),
                        "こうげきで MPを 回復 など。"),
        PromotionLesson("promote_priest", Priest, "Bishop", "大司教", "sera.png", "セラ", (46, 24, 9, 7, 7),
                        "こうげきで 仲間を 回復 など。"),
    ]
    return [
        Stage(1, "仲間づくり", "継承", "Hero を継承して、5つの職業の 仲間を ぜんぶ つくる", jobs, True),
        Stage(2, "転職の試練", "オーバーライド", "職業クラスを 継承して、メソッドを 書きなおす（どれか1人）", promotions, False),
        Stage(3, "魔法剣の試練", "カプセル化＋継承", "super() と 非公開の変数で、守られた 魔法剣を 作る", [SwordLesson()], True),
        Stage(4, "お守りの試練", "ポリモーフィズム", "同じ effect() で ちがう効果の お守りを まとめて 発動する", [CharmLesson()], True),
        Stage(5, "進化した お守りの試練", "抽象クラス", "@abstractmethod で、書きわすれを ふせぐ お守りを 設計する", [AbstractLesson()], True),
        Stage(6, "必殺技の試練", "デコレーター", "@property と 自分で作った @デコレーターで 必殺技を 作る", [DecoratorLesson()], True),
        Stage(7, "闘技場チャレンジ", "オブジェクト指向 総まとめ", "まものを 設計して 自分の 闘技場を 作り、戦う", [ArenaLesson()], True),
    ]


STAGES = make_stages()


def unlocked(index):
    return index == 0 or STAGES[index - 1].cleared()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "unlock":
        keys = []
        for stage in STAGES:
            for lesson in stage.lessons:
                keys.append(lesson.key)
        save_progress({"passed": keys})
        print("すべての試練を 開放しました")
    elif len(sys.argv) > 1 and sys.argv[1] == "reset":
        if os.path.exists(PROGRESS_PATH):
            os.remove(PROGRESS_PATH)
        print("進み具合を 消しました")
    else:
        print("使い方：python lessons.py unlock / reset")
