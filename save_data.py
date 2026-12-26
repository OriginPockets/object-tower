# ==============================================
# save_data.py  冒険の セーブと ロード（先生用）
#
#   my_jobs/save.json に、仲間・お金・道具・塔の階・ご褒美を 保存する。
#   生徒が作ったクラスは「合格したときのコード」を 一緒に 保存して、
#   ロードのときに もう一度 チェックしてから 使う。
#
# ※ この中身は授業の範囲をこえています。読まなくてOKです。
# ==============================================
import json
import os
import shutil

import data
import job_lab
import lessons
import messages
from characters import Warrior, Mage, Priest
from items import Item
from messages import say

VERSION = 1
BASE_CLASSES = {"Warrior": Warrior, "Mage": Mage, "Priest": Priest}


def save_path():
    return os.path.join(job_lab.DRAFT_DIR, "save.json")


def exists():
    return os.path.exists(save_path())


def keep_copy(name):
    """今のセーブを 別の名前で 残しておく"""
    if exists():
        shutil.copyfile(save_path(), os.path.join(job_lab.DRAFT_DIR, name))


def has_progress():
    """前に 誰かが 合格した 試練が あれば True"""
    return len(lessons.load_progress()["passed"]) > 0


def start_as_new_person():
    """別の人が 始めるとき：合格の記録・コード・セーブを old_ という名前に かえて しまう
    （間違えても、名前から old_ を 取れば 元に 戻せる。残るのは 1つ前の 人だけ）"""
    names = ["save.json", "progress.json"]
    for stage in lessons.STAGES:
        for lesson in stage.lessons:
            names.append(lesson.key + ".py")
    for name in names:
        path = os.path.join(job_lab.DRAFT_DIR, name)
        old = os.path.join(job_lab.DRAFT_DIR, "old_" + name)
        if os.path.exists(path):
            os.replace(path, old)
        elif os.path.exists(old):
            os.remove(old)   # もっと前の 人の ものと まざらないように


def remember_source(job_class, key, source):
    """合格したクラスに、どの試練の どんなコードで できたかを 覚えさせる"""
    if job_class is not None:
        job_class.saved_key = key
        job_class.saved_source = source


# ---------------- 保存 ----------------
def plain_values(thing):
    """インスタンスの 変数のうち、JSON に できるもの"""
    values = {}
    for name, value in vars(thing).items():
        try:
            json.dumps(value)
        except (TypeError, ValueError):
            continue
        values[name] = value
    return values


def class_record(cls):
    return {"name": cls.__name__, "key": getattr(cls, "saved_key", None), "source": getattr(cls, "saved_source", None)}


def thing_record(thing):
    if thing is None:
        return None
    return {"class": class_record(type(thing)), "values": plain_values(thing)}


def write(game):
    """セーブする。できたら True"""
    holder = None
    if game.magic_sword_holder in game.roster:
        holder = game.roster.index(game.magic_sword_holder)
    record = {
        "version": VERSION,
        "gold": game.party.gold,
        "items": [item.name for item in game.party.items],
        "floor": game.dungeon.floor_index,
        "roster": [thing_record(member) for member in game.roster],
        "party": [game.roster.index(member) for member in game.party.members],
        "sword": thing_record(game.magic_sword),
        "sword_holder": holder,
        "charm_bag": thing_record(game.charm_bag),
        "charm_bag_key": game.charm_bag_key,
        "ultimate": thing_record(game.ultimate),
    }
    try:
        os.makedirs(job_lab.DRAFT_DIR, exist_ok=True)
        # 途中で 電源が切れても 前のセーブが 壊れないように、別の名前で 書いてから 入れ替える
        with open(save_path() + ".tmp", "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=1)
        os.replace(save_path() + ".tmp", save_path())
    except OSError as error:
        say(f"セーブ できませんでした（{error}）")
        return False
    return True


# ---------------- 読みこみ ----------------
def find_lesson(key):
    for stage in lessons.STAGES:
        for lesson in stage.lessons:
            if lesson.key == key:
                return lesson
    return None


def load_class(record):
    """保存した クラスを 戻す。生徒のコードが 今のチェックに 合格しなければ None"""
    if record["key"] is None:
        return BASE_CLASSES.get(record["name"])
    lesson = find_lesson(record["key"])
    if lesson is None:
        return None
    for i in range(3):   # ランダムを使う技が たまたま 失敗しても もう一度 ためす
        job_lab.reading_save = True
        try:
            result = lesson.check(record["source"])
        finally:
            job_lab.reading_save = False
        if result.passed:
            remember_source(result.job_class, record["key"], record["source"])
            return result.job_class
    return None


def load_member(record, notes):
    v = record["values"]
    cls = load_class(record["class"])
    if cls is None:
        lesson = find_lesson(record["class"]["key"])
        cls = getattr(lesson, "parent", None)   # 転職なら 元の職業に 戻す
        if cls is None:
            notes.append(f"{v['name']}の コードが 今のチェックに 合格しないため、仲間から 外れました。試練1で 作り直せます。")
            return None
        notes.append(f"{v['name']}の 転職のコードが 今のチェックに 合格しないため、元の職業に 戻りました。")
    member = cls(v["name"], v["image"], v["max_hp"], v["max_mp"], v["attack"], v["defense"], v["speed"], v["exp"], v["gold"])
    vars(member).update(v)
    member.guarding = False
    return member


def load_reward(record, label, notes):
    """お守りぶくろ・必殺技を 作り直す"""
    if record is None:
        return None
    cls = load_class(record["class"])
    if cls is None:
        notes.append(f"{label}の コードが 今のチェックに 合格しないため、使えません。試練で 受けとり直せます。")
        return None
    return cls()


def read(game):
    """セーブから 続きを 始める。読めなければ False（ゲームは 変えない）"""
    notes = []   # つづきから 始めたあとに 出す お知らせ
    try:
        with open(save_path(), encoding="utf-8") as f:
            record = json.load(f)
        if record["version"] != VERSION:
            return False
        members = [load_member(r, notes) for r in record["roster"]]
        party = data.make_party()
        party.gold = int(record["gold"])
        party.members = [members[i] for i in record["party"] if members[i] is not None]
        roster = [m for m in members if m is not None]
        if len(party.members) == 0:
            party.members = [roster[0]]
        catalog = {v.name: v for v in vars(data).values() if isinstance(v, Item)}
        party.items = [catalog[name] for name in record["items"] if name in catalog]
        dungeon = data.make_dungeon()
        dungeon.floor_index = max(0, min(len(dungeon.floors) - 1, int(record["floor"])))
        sword = None
        holder = None
        if record["sword"] is not None:
            if record["sword_holder"] is not None:
                holder = members[record["sword_holder"]]
            sword_class = load_class(record["sword"]["class"])
            if sword_class is None:
                notes.append("魔法剣の コードが 今のチェックに 合格しないため、鍛えられません。試練3で 受けとり直せます。")
            else:
                sword = sword_class.__new__(sword_class)
                vars(sword).update(record["sword"]["values"])
        charm_bag = load_reward(record["charm_bag"], "お守り", notes)
        ultimate = load_reward(record["ultimate"], "必殺技", notes)
        if ultimate is not None:
            vars(ultimate).update(record["ultimate"]["values"])
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return False
    game.party = party
    game.roster = roster
    game.town = data.make_town()
    game.dungeon = dungeon
    game.magic_sword = sword
    game.magic_sword_holder = holder
    game.charm_bag = charm_bag
    game.charm_bag_key = record["charm_bag_key"] if charm_bag is not None else ""
    game.ultimate = ultimate
    messages.clear()   # コードを チェックしたときに 出た メッセージを 消す
    say("つづきから 始めた。")
    if len(notes) > 0:
        keep_copy("save_old.json")   # 外れた仲間などが 入っている 元のセーブを 残す
        for note in notes:
            say(note)
    return True
