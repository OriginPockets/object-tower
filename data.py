# ==============================================
# data.py  ゲームデータ（インスタンスを作る場所）
#
#   Character(name, image, max_hp, max_mp, attack, defense, speed, exp, gold)
#   Item(name, image, price, power, description)
# ==============================================
import random

import story
from characters import Warrior, Mage, Priest, Monster, Boss
from items import Potion, Ether, Phoenix, Weapon, Armor
from party import Party
from town import Npc, Shop, Inn, Town
from dungeon import Floor, Dungeon


# ---------------- アイテム ----------------
YAKUSOU = Potion("やくそう", "yakusou.png", 8, 30, "HPを30かいふく")
JOU_YAKUSOU = Potion("じょうやくそう", "jou_yakusou.png", 30, 80, "HPを80かいふく")
MAHOU_NO_MIZU = Ether("まほうのみず", "mahou_no_mizu.png", 25, 20, "MPを20かいふく")
FUKKATSU_NO_HANE = Phoenix("ふっかつのはね", "fukkatsu_no_hane.png", 80, 50, "たおれた仲間を生きかえらせる")

KONBOU = Weapon("こんぼう", "konbou.png", 30, 4, "こうげき+4")
DOU_NO_TSURUGI = Weapon("どうのつるぎ", "dou_no_tsurugi.png", 90, 9, "こうげき+9")
MAHOU_NO_TSUE = Weapon("まほうのつえ", "mahou_no_tsue.png", 120, 7, "こうげき+7")
HAGANE_NO_TSURUGI = Weapon("はがねのつるぎ", "hagane_no_tsurugi.png", 260, 16, "こうげき+16")

NUNO_NO_FUKU = Armor("ぬののふく", "nuno_no_fuku.png", 20, 3, "ぼうぎょ+3")
KAWA_NO_YOROI = Armor("かわのよろい", "kawa_no_yoroi.png", 80, 7, "ぼうぎょ+7")
SEIJA_NO_ROBE = Armor("せいじゃのローブ", "seija_no_robe.png", 150, 9, "ぼうぎょ+9")
KUSARI_KATABIRA = Armor("くさりかたびら", "kusari_katabira.png", 220, 13, "ぼうぎょ+13")


# ---------------- ボスの強さ（ここを かえると 難しさが かわる） ----------------
BOSS_HP = 600          # 3人で 戦うときの HP
BOSS_HP_MEMBER = 400   # 仲間が 1人 ふえるごとに ふえる HP
BOSS_HP_REWARD = 250   # 試練のごほうび 1つごとに ふえる HP
BOSS_HP_LEVEL = 80     # レベルが 6 より 1 高いごとに ふえる HP
BOSS_ATTACK = 32       # こうげき力


# ---------------- 味方 ----------------
def make_party():
    warrior = Warrior("アレン", "allen.png", 60, 10, 14, 9, 8, 0, 0)
    mage = Mage("ミナ", "mina.png", 38, 30, 7, 5, 11, 0, 0)
    priest = Priest("セラ", "sera.png", 46, 24, 9, 7, 7, 0, 0)
    party = Party([warrior, mage, priest], 120)
    party.add_item(YAKUSOU)
    party.add_item(YAKUSOU)
    return party


# ---------------- 町 ----------------
def make_town():
    weapon_shop = Shop("武器屋", "いらっしゃい！ いい武器が そろってるよ！",
                       [KONBOU, DOU_NO_TSURUGI, MAHOU_NO_TSUE, HAGANE_NO_TSURUGI])
    armor_shop = Shop("防具屋", "身をまもるのは 大事だぜ。",
                      [NUNO_NO_FUKU, KAWA_NO_YOROI, SEIJA_NO_ROBE, KUSARI_KATABIRA])
    item_shop = Shop("道具屋", "旅のおともに どうぞ。",
                     [YAKUSOU, JOU_YAKUSOU, MAHOU_NO_MIZU, FUKKATSU_NO_HANE])
    inn = Inn("宿屋 ほしあかり亭", 5)
    npcs = [
        Npc("長老", story.ELDER_LINES),
        Npc("村の女の子", story.GIRL_LINES),
        Npc("見張りの兵士", story.SOLDIER_LINES),
        Npc("ねこ", story.CAT_LINES),
    ]
    return Town("はじまりの村 ルミナ", [weapon_shop, armor_shop, item_shop], inn, npcs)


# ---------------- ダンジョン ----------------
def make_dungeon():
    floors = [
        Floor("1階", 8, 40, 15, "つたの からまる 石のかべ。スライムの ぷるぷるした音が きこえる。"),
        Floor("2階", 10, 45, 15, "階段の封印は 4人で開く。ギルドの試練1で 仲間を作ろう。"),
        Floor("3階", 12, 50, 15, "かべに 古い文字。まどの外は もう 雲の上。最上階まで あと少しだ。"),
    ]
    return Dungeon("オブジェクトの塔", floors)


# ---------------- モンスター ----------------
def make_slime(mark):
    monster = Monster("スライム" + mark, "slime.png", 18, 0, 9, 3, 5, 4, 5)
    monster.set_skill("たいあたり", 1.4, 20, False)
    return monster


def make_bat(mark):
    monster = Monster("おおこうもり" + mark, "bat.png", 15, 0, 11, 2, 14, 5, 4)
    monster.set_skill("ちょうおんぱ", 0.6, 25, True)
    return monster


def make_goblin(mark):
    monster = Monster("ゴブリン" + mark, "goblin.png", 38, 0, 17, 7, 9, 11, 12)
    monster.set_skill("こんぼうなぐり", 1.5, 25, False)
    return monster


def make_mushroom(mark):
    monster = Monster("おばけキノコ" + mark, "mushroom.png", 32, 0, 14, 6, 6, 10, 10)
    monster.set_skill("どくのこな", 0.7, 30, True)
    return monster


def make_skeleton(mark):
    monster = Monster("がいこつけんし" + mark, "skeleton.png", 55, 0, 23, 11, 10, 20, 20)
    monster.set_skill("れんぞくぎり", 1.6, 25, False)
    return monster


def make_golem(mark):
    monster = Monster("ストーンゴーレム" + mark, "golem.png", 85, 0, 25, 22, 3, 28, 30)
    monster.set_skill("いわおとし", 0.8, 30, True)
    return monster


def make_dark_mage(mark):
    monster = Monster("ダークメイジ" + mark, "darkmage.png", 42, 0, 20, 8, 12, 22, 26)
    monster.set_skill("ほのおのたま", 0.9, 35, True)
    return monster


def make_floor_guardian(floor_index):
    if floor_index == 0:
        boss = Boss("水晶冠のスライム", "slime.png", 300, 0, 20, 3, 5, 10, 12)
        boss.set_skill("水晶たいあたり", 1.2, 20, False)
        boss.set_lines("ぷるるっ！", "ぷるぷるっ！", "ぷしゅう……")
    elif floor_index == 1:
        boss = Boss("塔守のオオコウモリ", "bat.png", 550, 0, 28, 7, 14, 38, 40)
        boss.set_skill("反響する超音波", 0.6, 30, True)
        boss.set_lines("四つの足音が そろったか！", "塔よ、鳴りひびけ！", "その連携、見事だ……。")
    else:
        raise ValueError("この階には階段を守る中ボスがいません")
    return boss


def make_boss(party_size, reward_count, level):
    """party_size … 戦う仲間の人数 / reward_count … 試練のごほうびを いくつ 使っているか
    level … 仲間の いちばん高いレベル。どれも 大きいほど、ボスのHPも ふえる"""
    hp = BOSS_HP + (party_size - 3) * BOSS_HP_MEMBER + reward_count * BOSS_HP_REWARD
    if level > 6:
        hp = hp + (level - 6) * BOSS_HP_LEVEL
    if hp < 300:
        hp = 300
    boss = Boss("闇の王ゾルガ", "boss.png", hp, 0, BOSS_ATTACK, 16, 12, 300, 500)
    boss.set_skill("やみのほのお", 0.9, 35, True)
    boss.set_lines("ククク……星の欠片を とりもどしに きたか。おろかな人間どもよ！",
                   "おのれ……！ ここからは 本気で ゆくぞ！",
                   "バカな……この わしが……人間ごときに……！")
    return boss


def make_enemies(floor_index):
    """階に合わせて、敵のグループ（リスト）を作る"""
    count = random.randint(1, 3)
    marks = ["A", "B", "C"]
    enemies = []
    kind = random.randint(1, 2)
    for i in range(count):
        mark = marks[i]
        if count == 1:
            mark = ""
        if floor_index == 0:
            enemies.append(make_slime(mark))
        elif floor_index == 1:
            if kind == 1:
                enemies.append(make_slime(mark))
            else:
                enemies.append(make_bat(mark))
        else:
            if kind == 1:
                enemies.append(make_skeleton(mark))
            elif i == 0:
                enemies.append(make_golem(mark))
            else:
                enemies.append(make_dark_mage(mark))
    return enemies


def make_treasure(floor_index):
    if floor_index == 0:
        return random.choice([YAKUSOU, YAKUSOU, MAHOU_NO_MIZU])
    if floor_index == 1:
        return random.choice([YAKUSOU, JOU_YAKUSOU, MAHOU_NO_MIZU])
    return random.choice([JOU_YAKUSOU, MAHOU_NO_MIZU, FUKKATSU_NO_HANE])
