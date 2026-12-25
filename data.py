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
BOSS_HP_LEVEL = 130    # レベルが 6 より 1 高いごとに ふえる HP
BOSS_ATTACK = 41       # こうげき力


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
        Floor("1階", 8, 40, 15, "水晶の広間。スライムが 階段を 守っている。", "bg_stairs_lower.jpg", "bg_hall_lower.jpg"),
        Floor("2階", 10, 45, 15, "鈴の回廊。封印は 4人で開く。スキルアップの 試練1で 仲間を作ろう。", "bg_stairs_lower.jpg", "bg_hall_lower.jpg"),
        Floor("3階", 8, 40, 15, "鍵の関所。ゴブリンが 上への道を 守っている。", "bg_stairs_middle.jpg", "bg_hall_middle.jpg"),
        Floor("4階", 8, 42, 15, "灯茸の庭。ふしぎなキノコが ほのかに 光る。", "bg_stairs_middle.jpg", "bg_hall_middle.jpg"),
        Floor("5階", 9, 44, 15, "月の回廊。がいこつけんしの 足音が ひびく。", "bg_stairs_middle.jpg", "bg_hall_middle.jpg"),
        Floor("6階", 9, 46, 15, "炉心の間。ゴーレムが 空への階段を 守る。", "bg_stairs_upper.jpg", "bg_hall_upper.jpg"),
        Floor("7階", 10, 48, 15, "星蝕の祭壇。魔導師の 魔力が うずまく。", "bg_stairs_upper.jpg", "bg_hall_upper.jpg"),
        Floor("8階・最上階", 1, 0, 0, "ついに最上階へ。闇の王ゾルガとの 決戦だ。", "bg_lair.jpg", "bg_hall_top.jpg"),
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
    # 名前、HP、攻撃、防御、速さ、経験値、所持金、特技、倍率、発動率、全体攻撃
    guardians = [
        ("水晶冠のスライム", 300, 20, 3, 5, 10, 12, "水晶たいあたり", 1.2, 20, False),
        ("鈴翼のコウモリ", 550, 28, 7, 14, 38, 40, "反響する超音波", 0.6, 30, True),
        ("鍵番ゴブリン", 580, 26, 10, 10, 45, 55, "大鍵おろし", 1.5, 35, False),
        ("灯火茸の長老", 700, 28, 9, 8, 55, 65, "灯胞子の雨", 0.75, 48, True),
        ("欠け月の骨騎士", 900, 33, 13, 15, 65, 80, "月牙斬り", 1.45, 35, False),
        ("炉心のゴーレム", 1080, 36, 21, 4, 80, 95, "炉割りの震動", 0.76, 38, True),
        ("蝕星の魔導師", 1500, 46, 14, 16, 100, 115, "星蝕の環", 0.82, 43, True),
    ]
    lines = [
        ("ぷるるっ！", "水晶が くだけた！", "ぽよ……。階段は ゆずるよ。"),
        ("四つの足音が そろったか！", "塔よ、鳴りひびけ！", "その連携、見事だ……。"),
        ("この大鍵が 欲しけりゃ 取ってみな！", "本気で 振りおろすぞ！", "ちぇっ。鍵は 開けといてやるよ。"),
        ("わしの灯りで 少し眠っていかんかね。", "もうひとつの灯が ともった！", "若い芽には 道をあけよう。"),
        ("この誓いは 折れぬ。", "見届けよ。これが 二の太刀だ。", "見事。上の階へ 進むがよい。"),
        ("炉心点火。検査開始。", "炉心、第二段階。衝撃に備えよ。", "通行ヲ許可スル。"),
        ("ここより先は 王の領域だ。", "ひとつの影に ふたつの星を！", "王座に 星明かりが 差している……。"),
    ]
    name, hp, attack, defense, speed, exp, gold, skill, rate, chance, hits_all = guardians[floor_index]
    boss = Boss(name, f"guardian_{floor_index + 1}.png", hp, 0, attack, defense, speed, exp, gold)
    boss.set_skill(skill, rate, chance, hits_all)
    boss.set_lines(*lines[floor_index])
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
    """階に合わせて、敵のグループ（リスト）を作る。
    その階の敵・1つ下の階の敵・つぎの階の敵の 3種類から えらぶので、上の階へ進むと 入れかわる。"""
    makers = [make_slime, make_bat, make_goblin, make_mushroom,
              make_skeleton, make_golem, make_dark_mage]
    count = random.randint(1, 3)
    marks = ["A", "B", "C"]
    enemies = []
    for i in range(count):
        mark = marks[i] if count > 1 else ""
        maker = random.choice(makers[max(0, floor_index - 1):floor_index + 2])
        enemies.append(maker(mark))
    return enemies


def make_treasure(floor_index):
    if floor_index == 0:
        return random.choice([YAKUSOU, YAKUSOU, MAHOU_NO_MIZU])
    if floor_index == 1:
        return random.choice([YAKUSOU, JOU_YAKUSOU, MAHOU_NO_MIZU])
    return random.choice([JOU_YAKUSOU, MAHOU_NO_MIZU, FUKKATSU_NO_HANE])
