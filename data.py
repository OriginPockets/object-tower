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
YAKUSOU = Potion("やくそう", "yakusou.png", 8, 30, "HPを30回復")
JOU_YAKUSOU = Potion("じょうやくそう", "jou_yakusou.png", 30, 80, "HPを80回復")
MAHOU_NO_MIZU = Ether("まほうのみず", "mahou_no_mizu.png", 25, 20, "MPを20回復")
FUKKATSU_NO_HANE = Phoenix("ふっかつのはね", "fukkatsu_no_hane.png", 80, 50, "倒れた仲間を生きかえらせる")

KONBOU = Weapon("こんぼう", "konbou.png", 30, 4, "攻撃+4")
DOU_NO_TSURUGI = Weapon("どうのつるぎ", "dou_no_tsurugi.png", 90, 9, "攻撃+9")
MAHOU_NO_TSUE = Weapon("まほうのつえ", "mahou_no_tsue.png", 120, 7, "攻撃+7")
HAGANE_NO_TSURUGI = Weapon("はがねのつるぎ", "hagane_no_tsurugi.png", 260, 16, "攻撃+16")

NUNO_NO_FUKU = Armor("ぬののふく", "nuno_no_fuku.png", 20, 3, "防御+3")
KAWA_NO_YOROI = Armor("かわのよろい", "kawa_no_yoroi.png", 80, 7, "防御+7")
SEIJA_NO_ROBE = Armor("せいじゃのローブ", "seija_no_robe.png", 150, 9, "防御+9")
KUSARI_KATABIRA = Armor("くさりかたびら", "kusari_katabira.png", 220, 13, "防御+13")


# ---------------- ボスの強さ（ここを かえると 難しさが 変わる） ----------------
BOSS_HP = 1800         # 3人で 戦うときの HP
BOSS_HP_MEMBER = 400   # 仲間が 1人 増えるごとに 増える HP
BOSS_HP_REWARD = 250   # 試練のご褒美 1つごとに 増える HP
BOSS_HP_LEVEL = 130    # レベルが 6 より 1 高いごとに 増える HP
BOSS_ATTACK = 73       # 攻撃力

# ---------------- 階の 封印（ボスに 挑む 条件） ----------------
# その階の ボスと 戦うために、合格が いる 試練。（試練の番号, 合格の数）。0 は 条件なし
SEALS_ON = True        # False に すると、試練に 合格しなくても 上まで 行ける
SEALS = [(0, 0),       # 1階
         (1, 1),       # 2階 … 試練1で 仲間を 1人 作る（パーティーは 4人以上）
         (1, 3),       # 3階 … 試練1で 仲間を 3人 作る
         (2, 1),       # 4階 … 転職の試練
         (3, 1),       # 5階 … 魔法剣の試練
         (4, 1),       # 6階 … お守りの試練
         (5, 1),       # 7階 … 進化した お守りの試練
         (6, 1)]       # 8階 … 必殺技の試練
SEAL_MEMBERS = 4       # 2階の 封印に いる 人数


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
    armor_shop = Shop("防具屋", "身を守るのは 大事だぜ。",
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
    return Town("始まりの村 ルミナ", [weapon_shop, armor_shop, item_shop], inn, npcs)


# ---------------- ダンジョン ----------------
def make_dungeon():
    floors = [
        Floor("1階", 8, 40, 15, "水晶の広間。スライムが 階段を 守っている。", "bg_stairs_lower.jpg", "bg_hall_lower.jpg"),
        Floor("2階", 10, 45, 15, "鈴の回廊。封印は 4人で開く。試練1で 仲間を作ろう。", "bg_stairs_lower.jpg", "bg_hall_lower.jpg"),
        Floor("3階", 8, 40, 15, "鍵の関所。ゴブリンが 上への道を 守っている。", "bg_stairs_middle.jpg", "bg_hall_middle.jpg"),
        Floor("4階", 8, 42, 15, "灯茸の庭。不思議なキノコが ほのかに 光る。", "bg_stairs_middle.jpg", "bg_hall_middle.jpg"),
        Floor("5階", 9, 44, 15, "月の回廊。がいこつけんしの 足音が 響く。", "bg_stairs_middle.jpg", "bg_hall_middle.jpg"),
        Floor("6階", 9, 46, 15, "炉心の間。ゴーレムが 空への階段を 守る。", "bg_stairs_upper.jpg", "bg_hall_upper.jpg"),
        Floor("7階", 10, 48, 15, "星蝕の祭壇。魔導師の 魔力が うずまく。", "bg_stairs_upper.jpg", "bg_hall_upper.jpg"),
        Floor("8階・最上階", 1, 0, 0, "ついに最上階へ。闇の王ゾルガとの 決戦だ。", "bg_lair.jpg", "bg_hall_top.jpg"),
    ]
    return Dungeon("オブジェクトの塔", floors)


# ---------------- モンスター ----------------
# 普通の敵の 強さ（階ごと）。上の階ほど 強くなる。HP、攻撃、防御、経験値、所持金
ENEMY_POWER = [
    (32, 12, 3, 4, 5),        # 1階
    (60, 18, 5, 7, 8),        # 2階
    (100, 25, 7, 11, 12),     # 3階
    (140, 29, 8, 11, 12),     # 4階
    (185, 37, 10, 16, 17),    # 5階
    (300, 55, 12, 20, 21),    # 6階
    (410, 69, 13, 21, 24),    # 7階
]
HEAL_FLOOR = 1                # この階から 敵が 回復の技を 使う（0 が 1階、1 が 2階）


def make_enemy(name, image, floor_index, hp_rate, attack_rate, defense_rate, speed):
    """階に 合わせた 強さの 敵を 作る。〇〇_rate は 種類ごとの 個性（1.0 が ふつう）"""
    hp, attack, defense, exp, gold = ENEMY_POWER[floor_index]
    return Monster(name, image, int(hp * hp_rate), 0, int(attack * attack_rate), int(defense * defense_rate),
                   speed, exp, gold)


def add_heal(monster, heal_name, heal_count, floor_index):
    """回復の技を 覚えさせる。1回で 最大HPの 3割ほど"""
    if floor_index >= HEAL_FLOOR:
        monster.set_heal(heal_name, monster.max_hp * 3 // 10, heal_count)


def make_slime(mark, floor_index):
    monster = make_enemy("スライム" + mark, "slime.png", floor_index, 1.0, 0.95, 1.0, 5)
    monster.set_skill("たいあたり", 1.4, 20, False)
    add_heal(monster, "ぷるぷる再生", 1, floor_index)
    return monster


def make_bat(mark, floor_index):
    monster = make_enemy("おおこうもり" + mark, "bat.png", floor_index, 0.8, 1.0, 0.7, 14)
    monster.set_skill("ちょうおんぱ", 0.6, 30, True)
    return monster


def make_goblin(mark, floor_index):
    monster = make_enemy("ゴブリン" + mark, "goblin.png", floor_index, 1.0, 1.1, 1.0, 9)
    monster.set_skill("こんぼうなぐり", 1.5, 30, False)
    return monster


def make_mushroom(mark, floor_index):
    monster = make_enemy("おばけキノコ" + mark, "mushroom.png", floor_index, 1.0, 0.95, 1.0, 6)
    monster.set_skill("どくのこな", 0.7, 30, True)
    add_heal(monster, "ひかりごけの めぐみ", 2, floor_index)
    return monster


def make_skeleton(mark, floor_index):
    monster = make_enemy("がいこつけんし" + mark, "skeleton.png", floor_index, 0.95, 1.1, 1.1, 10)
    monster.set_skill("なぎはらい", 0.75, 35, True)
    return monster


def make_golem(mark, floor_index):
    monster = make_enemy("ストーンゴーレム" + mark, "golem.png", floor_index, 1.15, 1.0, 1.6, 3)
    monster.set_skill("いわおとし", 0.75, 30, True)
    add_heal(monster, "岩の修復", 1, floor_index)
    return monster


def make_dark_mage(mark, floor_index):
    monster = make_enemy("ダークメイジ" + mark, "darkmage.png", floor_index, 0.85, 1.0, 0.8, 12)
    monster.set_skill("ほのおのたま", 0.85, 40, True)
    add_heal(monster, "やみの いやし", 2, floor_index)
    return monster


def make_floor_guardian(floor_index):
    # 名前、HP、攻撃、防御、速さ、経験値、所持金、特技、倍率、発動率、全体攻撃
    guardians = [
        ("水晶冠のスライム", 300, 19, 3, 5, 10, 12, "水晶たいあたり", 1.2, 20, False),
        ("鈴翼のコウモリ", 550, 26, 7, 14, 38, 40, "反響する超音波", 0.6, 30, True),
        ("鍵番ゴブリン", 800, 31, 10, 10, 45, 55, "大鍵おろし", 1.5, 35, False),
        ("灯火茸の長老", 1250, 37, 9, 8, 55, 65, "灯胞子の雨", 0.75, 48, True),
        ("欠け月の骨騎士", 1650, 49, 13, 15, 65, 80, "月牙斬り", 1.45, 35, False),
        ("炉心のゴーレム", 2300, 61, 21, 4, 80, 95, "炉割りの震動", 0.76, 38, True),
        ("蝕星の魔導師", 3000, 72, 14, 16, 100, 115, "星蝕の環", 0.82, 43, True),
    ]
    lines = [
        ("ぷるるっ！", "水晶が 砕けた！", "ぽよ……。階段は ゆずるよ。"),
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
    """party_size … 戦う仲間の人数 / reward_count … 試練のご褒美を いくつ 使っているか
    level … 仲間の 一番高いレベル。どれも 大きいほど、ボスのHPも 増える"""
    hp = BOSS_HP + (party_size - 3) * BOSS_HP_MEMBER + reward_count * BOSS_HP_REWARD
    if level > 6:
        hp = hp + (level - 6) * BOSS_HP_LEVEL
    if hp < 300:
        hp = 300
    boss = Boss("闇の王ゾルガ", "boss.png", hp, 0, BOSS_ATTACK, 16, 12, 300, 500)
    boss.set_skill("やみのほのお", 0.9, 35, True)
    boss.set_lines("ククク……星の欠片を 取り戻しに きたか。おろかな人間どもよ！",
                   "おのれ……！ ここからは 本気で ゆくぞ！",
                   "バカな……この わしが……人間ごときに……！")
    return boss


def make_enemies(floor_index):
    """階に合わせて、敵のグループ（リスト）を作る。
    その階の敵・1つ下の階の敵・次の階の敵の 3種類から 選ぶので、上の階へ進むと 入れ替わる。"""
    makers = [make_slime, make_bat, make_goblin, make_mushroom,
              make_skeleton, make_golem, make_dark_mage]
    count = random.randint(1, 3)
    if floor_index >= 3 and count == 1:
        count = 2                 # 4階からは 2体以上で 出る
    marks = ["A", "B", "C"]
    enemies = []
    for i in range(count):
        mark = marks[i] if count > 1 else ""
        maker = random.choice(makers[max(0, floor_index - 1):floor_index + 2])
        enemies.append(maker(mark, floor_index))
    return enemies


def make_treasure(floor_index):
    if floor_index == 0:
        return random.choice([YAKUSOU, YAKUSOU, MAHOU_NO_MIZU])
    if floor_index == 1:
        return random.choice([YAKUSOU, JOU_YAKUSOU, MAHOU_NO_MIZU])
    return random.choice([JOU_YAKUSOU, MAHOU_NO_MIZU, FUKKATSU_NO_HANE])
