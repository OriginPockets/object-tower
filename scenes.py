# ==============================================
# scenes.py  画面（シーン）のクラス
#
#   TitleScene  … タイトル
#   StoryScene  … 物語の文章（オープニング・ボス前・エンディング・全滅）
#   TownScene   … 村
#   ShopScene   … お店
#   DungeonScene… 塔
#   BattleScene … 戦闘
#
# どのシーンも click(pos) / update() / draw(screen) の3つのメソッドを持ちます。
# （親クラスはありません。同じ名前のメソッドをそれぞれが持っているだけです）
# ==============================================
import math

import pygame

import data
import messages
import save_data
import story
import ui
from characters import Mage, Priest
from effects import FAR, HP_LIGHT, MP_LIGHT, STAGE, Burst, Heal, Move, Shot, Slash, Wave, draw_glow
from items import Weapon
from job_lab import run_in_game, trouble
from messages import say
from ui import Button, Chooser, make_button


# ----------------------------------------------
# いろいろな画面で使う部品
# ----------------------------------------------
def face_image(member, height, max_width):
    """顔の画像（高さ height、幅 max_width におさまる大きさ）"""
    face = ui.image(member.image, height=height)
    if face.get_width() > max_width:
        face = ui.image(member.image, width=max_width)
    if not member.is_alive():
        face = face.copy()
        face.fill((90, 90, 90, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return face


def draw_member_card(screen, member, rect, active):
    """仲間1人ぶんのカード（顔・HP・MP）。狭いカードは小さめのならべ方にする"""
    rect = pygame.Rect(rect)
    ui.panel(screen, rect, 225, ui.YELLOW if active else ui.GOLD)
    name_color = ui.YELLOW if active else ui.WHITE
    hp_color = ui.GREEN if member.hp * 4 > member.max_hp else ui.RED
    if rect.width >= 260:
        face = face_image(member, rect.height - 12, 110)
        screen.blit(face, (rect.x + 6, rect.bottom - 6 - face.get_height()))
        x = rect.x + 16 + face.get_width()
        w = rect.right - x - 12
        ui.text(screen, f"{member.name}  Lv{member.level}", x, rect.y + 8, 19, name_color)
        ui.text(screen, member.job_name(), rect.right - 12, rect.y + 11, 15, ui.GRAY, right=True)
        if member.is_alive():
            ui.text(screen, f"HP {member.hp}/{member.max_hp}", x, rect.y + 40, 16)
            ui.bar(screen, x, rect.y + 64, w, 9, member.hp, member.max_hp, hp_color)
            ui.text(screen, f"MP {member.mp}/{member.max_mp}", x, rect.y + 78, 16)
            ui.bar(screen, x, rect.y + 102, w, 9, member.mp, member.max_mp, ui.BLUE)
        else:
            ui.text(screen, "倒れている", x, rect.y + 56, 18, ui.RED)
    else:
        # 左に 絵を 大きく、右に 文字
        face = face_image(member, rect.height - 6, 76)
        screen.blit(face, (rect.x + 42 - face.get_width() // 2, rect.bottom - 4 - face.get_height()))
        x = rect.x + 82
        w = rect.right - x - 9
        # 長い 名前は 文字を 小さくして 枠に おさめる
        size = 16
        while size > 10 and ui.font(size).size(member.name)[0] > w:
            size = size - 1
        ui.text(screen, member.name, x, rect.y + 7 + (16 - size) // 2, size, name_color)
        job = f"Lv{member.level} {member.job_name()}"
        size = 13
        while size > 10 and ui.font(size).size(job)[0] > w:
            size = size - 1
        ui.text(screen, job, x, rect.y + 31, size, ui.GRAY)
        if member.is_alive():
            ui.text(screen, f"HP {member.hp}/{member.max_hp}", x, rect.y + 53, 14)
            ui.bar(screen, x, rect.y + 74, w, 7, member.hp, member.max_hp, hp_color)
            ui.text(screen, f"MP {member.mp}/{member.max_mp}", x, rect.y + 87, 14)
            ui.bar(screen, x, rect.y + 108, w, 7, member.mp, member.max_mp, ui.BLUE)
        else:
            ui.text(screen, "倒れている", x, rect.y + 72, 15, ui.RED)
    if member.guarding and rect.width >= 260:
        ui.text(screen, "防御中", rect.right - 12, rect.bottom - 26, 14, ui.BLUE, right=True)


def card_rects(count):
    """画面下にならぶ count 人ぶんのカードの位置（人数に合わせて 幅を変える）"""
    gap = 12
    width = (940 - gap * (count - 1)) // count
    rects = []
    for i in range(count):
        rects.append(pygame.Rect(10 + i * (width + gap), 500, width, 130))
    return rects


def draw_party_cards(screen, party, active_member):
    rects = card_rects(len(party.members))
    for i in range(len(party.members)):
        draw_member_card(screen, party.members[i], rects[i], party.members[i] == active_member)


def draw_status(screen, party):
    """「強さ」画面（人数に合わせて列の幅を変える）"""
    ui.dim(screen, 170)
    ui.panel(screen, (40, 30, 880, 580), 245)
    ui.text(screen, "強さ", 480, 58, 26, ui.YELLOW, center=True)
    count = len(party.members)
    column = 840 // count
    size = 17
    face_height = 172
    if count >= 4:
        size = 14
    for i in range(count):
        member = party.members[i]
        x = 60 + i * column
        face = face_image(member, face_height, column - 10)
        screen.blit(face, (x + (column - 10) // 2 - face.get_width() // 2, 246 - face.get_height()))
        y = 250
        rows = [
            f"{member.name}（{member.job_name()}）",
            f"Lv{member.level}  HP {member.hp}/{member.max_hp}",
            f"MP {member.mp}/{member.max_mp}",
            f"攻撃 {member.attack}  防御 {member.defense}",
            f"素早さ {member.speed}",
            f"ぶき：{member.weapon_name}",
            f"防具：{member.armor_name}",
            f"次のLvまで {member.next_level_exp() - member.exp}",
        ]
        for row in rows:
            ui.text(screen, row, x, y, size)
            y = y + size + 9
    ui.text(screen, f"所持金 {party.gold}G", 70, 480, 20, ui.YELLOW)
    x = 70
    for item in party.item_kinds():
        icon = ui.image(item.image, height=40)
        screen.blit(icon, (x, 510))
        ui.text(screen, f"×{party.count_item(item.name)}", x + 42, 520, 17)
        x = x + 100
    if len(party.items) == 0:
        ui.text(screen, "道具：なし", 70, 520, 17, ui.GRAY)
    ui.text(screen, "クリックで 閉じる", 480, 584, 16, ui.GRAY, center=True)


def member_chooser(title, members):
    """仲間を選ぶポップアップ"""
    labels = []
    icons = []
    for member in members:
        if member.is_alive():
            labels.append(f"{member.name}   HP {member.hp}/{member.max_hp}   MP {member.mp}/{member.max_mp}")
        else:
            labels.append(f"{member.name}   （倒れている）")
        icons.append(member.image)
    return Chooser(title, labels, icons, None)


class ItemUse:
    """「道具」→「誰に」の2段階でアイテムを使うポップアップ"""

    def __init__(self, party):
        self.party = party
        self.kinds = party.item_kinds()
        self.item = None
        labels = []
        icons = []
        for item in self.kinds:
            labels.append(f"{item.name} ×{party.count_item(item.name)}　{item.description}")
            icons.append(item.image)
        self.chooser = Chooser("どの 道具を 使う？", labels, icons, None)

    def draw(self, screen, mouse):
        self.chooser.draw(screen, mouse)

    def click(self, pos):
        """"used"（使った）/ "failed"（使えなかった）/ "cancel" / None"""
        number = self.chooser.click(pos)
        if number is None:
            return None
        if number == -1:
            return "cancel"
        if self.item is None:
            self.item = self.kinds[number]
            self.chooser = member_chooser(f"{self.item.name}を 誰に 使う？", self.party.members)
            return None
        if self.party.use_item(self.item, self.party.members[number]):
            return "used"
        return "failed"


def hero_sprite(member, pose, size):
    """戦闘ステージに立つミニキャラの画像
    顔の画像が "allen.png" なら、ふだんは "allen_idle.png"、行動するとき（pose が "act"）は "allen_act.png"。
    act の 絵が ない 仲間は、構えの 絵を 前に 傾けて 使う。
    ミニキャラが ひとつも ないときは、顔の 画像を 小さくして 使う。
    size … 大きさ（1.0 で 画像の そのまま）
    """
    key = member.image[:-4]
    if pose == "act" and ui.has_image(key + "_act.png"):
        return ui.image_scaled(key + "_act.png", size)
    if ui.has_image(key + "_idle.png"):
        picture = ui.image_scaled(key + "_idle.png", size)
    else:
        picture = ui.image(member.image, height=int(180 * size))
    if pose == "act":
        return ui.remember(("lean", member.image, size), lambda: pygame.transform.rotozoom(picture, -12, 1.0))
    return picture


def foot_gap(picture):
    """絵の 下の はしから 足までの すきま。この分 下げて おくと、足が 床に つく"""
    return ui.remember(("feet", id(picture), picture.get_size()),
                       lambda: picture.get_height() - picture.get_bounding_rect(128).bottom)


def dark_sprite(member, picture, size):
    """順番を 待っている 仲間の 絵（少し 暗く）"""
    def make():
        dark = picture.copy()
        dark.fill((150, 150, 172, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return dark
    return ui.remember(("waiting", member.image, size), make)


class Popup:
    """ダメージや回復の数字（ふわっと上に消える）"""

    def __init__(self, label, x, y, color):
        self.label = label
        self.x = x
        self.y = y
        self.color = color
        self.timer = 55

    def update(self):
        self.timer = self.timer - 1
        self.y = self.y - 0.9

    def draw(self, screen):
        ui.text(screen, self.label, self.x, int(self.y), 30, self.color, center=True)


# ----------------------------------------------
# タイトル
# ----------------------------------------------
class PaintedButton(Button):
    """title_screen.jpg に かいてある ボタン。絵の 上を 明るく・暗く するだけ"""

    def draw(self, screen, mouse):
        shade = pygame.Surface(self.rect.size)
        if not self.enabled:
            shade.fill((0, 0, 0))
            shade.set_alpha(130)
            screen.blit(shade, self.rect)
        elif self.rect.collidepoint(mouse):
            shade.fill((46, 42, 26))
            screen.blit(shade, self.rect, special_flags=pygame.BLEND_RGB_ADD)


class TitleScene:
    def __init__(self, game):
        self.game = game
        self.frame = 0
        self.popup = None
        self.erasing = False   # 合格と コードも 消すか 確かめている ところ
        self.note = ""
        saved = save_data.exists()
        self.buttons = [   # 場所は 絵の ボタンに 合わせてある
            PaintedButton("はじめから", (377, 431, 206, 44), "new" if saved else "start", True, None),
            PaintedButton("つづきから", (377, 490, 206, 44), "continue", saved, None),
            make_button("終わる", (846, 592, 96, 36), "quit"),
        ]
        if ui.WEB:
            self.buttons.pop()   # ブラウザ版は タブを 閉じれば よいので「終わる」は 出さない

    def click(self, pos):
        if self.popup is not None:
            number = self.popup.click(pos)
            if number is None:
                return
            erasing = self.erasing
            self.popup = None
            self.erasing = False
            if number == 0:
                save_data.keep_copy("save_old.json")   # 間違えて 選んでも 戻せるように
                if erasing:
                    save_data.start_as_new_person()
                self.game.new_game()
            elif number == 1:
                self.erasing = True
                self.popup = Chooser("試練の 合格と コードも 消えます", ["全部 消して 始める"], None, None)
            return
        for button in self.buttons:
            if button.hit(pos):
                if button.action == "new" or (button.action == "start" and save_data.has_progress()):
                    self.popup = Chooser("前の冒険の セーブは 消えます", ["はじめから（試練の 合格は 残す）", "別の人が 始める（全部 消す）"], None, None)
                elif button.action == "start":
                    self.game.new_game()
                elif button.action == "continue":
                    if not self.game.continue_game():
                        save_data.keep_copy("save_broken.json")
                        self.note = "セーブを 読めませんでした。「はじめから」で 遊べます。"
                else:
                    self.game.running = False

    def update(self):
        self.frame = self.frame + 1

    def draw(self, screen):
        screen.blit(ui.image("title_screen.jpg"), (0, 0))
        for button in self.buttons:
            button.draw(screen, pygame.mouse.get_pos())
        if self.note != "":
            ui.panel(screen, (190, 384, 580, 36), 235)
            ui.text(screen, self.note, 480, 402, 17, ui.YELLOW, center=True)
        if self.popup is not None:
            self.popup.draw(screen, pygame.mouse.get_pos())


# ----------------------------------------------
# 物語の文章
# ----------------------------------------------
class StoryScene:
    def __init__(self, game, lines, background, next_scene, picture):
        self.game = game
        self.lines = lines
        self.background = background
        self.next_scene = next_scene   # 読み終わったら行く画面の名前
        self.picture = picture         # まん中に出す画像（なければ None）
        self.shown = 1
        self.frame = 0
        self.skip = make_button("スキップ", (830, 20, 110, 40), "skip")

    def click(self, pos):
        if self.skip.hit(pos) or self.shown >= len(self.lines):
            self.game.go(self.next_scene)
            return
        self.shown = self.shown + 1
        # 空行はとばす
        while self.shown < len(self.lines) and self.lines[self.shown - 1] == "":
            self.shown = self.shown + 1

    def update(self):
        self.frame = self.frame + 1

    def draw(self, screen):
        screen.blit(ui.background(self.background), (0, 0))
        ui.dim(screen, 110)
        if self.picture is not None:
            pic = ui.image(self.picture, height=150)
            y = 150 - min(self.frame, 120) // 2 + int(math.sin(self.frame / 20) * 6)
            screen.blit(pic, (480 - pic.get_width() // 2, y))
        ui.panel(screen, (60, 270, 840, 340), 225)
        y = 290
        for s in self.lines[:self.shown][-10:]:
            ui.text(screen, s, 90, y, 20)
            y = y + 31
        if self.frame // 30 % 2 == 0:
            ui.text(screen, "▼ クリック", 880, 575, 16, ui.YELLOW, right=True)
        self.skip.draw(screen, pygame.mouse.get_pos())


# ----------------------------------------------
# 村
# ----------------------------------------------
class TownScene:
    def __init__(self, game):
        self.game = game
        self.town = game.town
        self.party = game.party
        self.popup = None          # Chooser か ItemUse
        self.popup_kind = ""
        self.show_status = False
        self.night = 0             # 宿屋に泊まったときの暗転
        self.buttons = []

    def make_buttons(self):
        inn_price = self.town.inn.total_price(self.party)
        labels = ["武器屋", "防具屋", "道具屋", f"宿屋に 泊まる（{inn_price}G）", "冒険者ギルド",
                  "町の人と 話す", "道具を 使う", "強さを 見る"]
        actions = ["shop0", "shop1", "shop2", "inn", "guild", "talk", "item", "status"]
        self.buttons = [
            make_button("クエストへ行く", (710, 74, 240, 46), "dungeon"),
            make_button("スキルアップ", (710, 126, 240, 46), "trials"),
            make_button("セーブ", (640, 18, 100, 38), "save"),
        ]
        for i in range(len(labels)):
            self.buttons.append(make_button(labels[i], (710, 182 + i * 39, 240, 36), actions[i]))

    def click(self, pos):
        if self.night > 0:
            return
        if self.show_status:
            self.show_status = False
            return
        if self.popup is not None:
            result = self.popup.click(pos)
            if self.popup_kind == "talk":
                if result is not None and result != -1:
                    self.town.npcs[result].talk()
                if result is not None:
                    self.popup = None
            elif result is not None:
                self.popup = None
                if self.popup_kind == "saved" and result == 0:
                    self.game.go("title")
            return
        for button in self.buttons:
            if button.hit(pos):
                self.press(button.action)

    def press(self, action):
        if action.startswith("shop"):
            shop = self.town.shops[int(action[4])]
            self.game.scene = ShopScene(self.game, shop)
        elif action == "inn":
            if self.town.inn.stay(self.party):
                self.night = 90
        elif action == "talk":
            names = []
            for npc in self.town.npcs:
                names.append(npc.name)
            self.popup = Chooser("誰と 話す？", names, None, None)
            self.popup_kind = "talk"
        elif action == "item":
            if len(self.party.items) == 0:
                say("道具を 持っていない。")
            else:
                self.popup = ItemUse(self.party)
                self.popup_kind = "item"
        elif action == "status":
            self.show_status = True
        elif action == "dungeon":
            self.game.go("dungeon_enter")
        elif action == "guild":
            self.game.go("guild")
        elif action == "trials":
            self.game.go("trials")
        elif action == "save":
            if save_data.write(self.game):
                say("セーブした！ 次は タイトルの「つづきから」で 始められる。")
                self.popup = Chooser("セーブしました！", ["タイトルへ 戻る"], None, None)
                self.popup.buttons[-1].label = "続けて 遊ぶ"
                self.popup.buttons[-1].rect.inflate_ip(40, 0)
                self.popup_kind = "saved"

    def update(self):
        if self.night > 0:
            self.night = self.night - 1
        self.make_buttons()

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.panel(screen, (10, 10, 940, 54), 215)
        ui.text(screen, self.town.name, 30, 22, 24, ui.YELLOW)
        ui.text(screen, f"所持金 {self.party.gold}G", 930, 24, 20, right=True)
        for button in self.buttons:
            button.draw(screen, mouse)
        ui.draw_messages(screen, messages.recent(6), (10, 378, 690, 114))
        draw_party_cards(screen, self.party, None)
        if self.popup is not None:
            self.popup.draw(screen, mouse)
        if self.show_status:
            draw_status(screen, self.party)
        if self.night > 0:
            # 暗くなって、また明るくなる
            ui.dim(screen, int(255 * math.sin(math.pi * self.night / 90)))


# ----------------------------------------------
# お店
# ----------------------------------------------
class ShopScene:
    def __init__(self, game, shop):
        self.game = game
        self.shop = shop
        self.party = game.party
        self.chooser = None
        self.buying = None
        self.confirm = None    # 今の 装備が なくなる ときの「いいですか？」
        self.buyer = None
        self.buttons = []
        say(f"{self.shop.name}「{self.shop.keeper_line}」")

    def make_buttons(self):
        self.buttons = []
        for i in range(len(self.shop.goods)):
            item = self.shop.goods[i]
            ok = self.party.gold >= item.price
            self.buttons.append(Button("買う", (770, 140 + i * 82, 120, 48), i, ok, None))
        self.buttons.append(make_button("店を 出る", (770, 470, 150, 46), "exit"))

    def wearing(self, item, member):
        """その人が 今 つけている（名前, 強さ）"""
        if type(item) == Weapon:
            return member.weapon_name, member.weapon_power
        return member.armor_name, member.armor_power

    def buy(self, item, member):
        """武器・防具を 買う。今より 弱くなる ときは 先に 確かめる"""
        name, power = self.wearing(item, member)
        sword = self.game.magic_sword
        if name == item.name:
            say(f"{member.name}は もう {item.name}を 装備している。")
        elif type(item) == Weapon and sword is not None and name == sword.name:
            self.buyer = member
            self.confirm = Chooser("魔法剣を 外して 買いますか？", ["買う（魔法剣は ギルドで つけ直せる）"], None, None)
        elif power >= item.power:
            self.buyer = member
            self.confirm = Chooser(f"今の {name}（+{power}）は なくなります", [f"それでも 買う（+{item.power} に なる）"], None, None)
        else:
            self.shop.sell(self.party, item, member)

    def click(self, pos):
        if self.confirm is not None:
            number = self.confirm.click(pos)
            if number is None:
                return
            if number == 0:
                self.shop.sell(self.party, self.buying, self.buyer)
            self.confirm = None
            return
        if self.chooser is not None:
            number = self.chooser.click(pos)
            if number is None:
                return
            self.chooser = None
            if number != -1:
                self.buy(self.buying, self.party.members[number])
            return
        for button in self.buttons:
            if button.hit(pos):
                if button.action == "exit":
                    say("店主「また きてくれよな！」")
                    self.game.go("town")
                    return
                item = self.shop.goods[button.action]
                if self.shop.is_equipment(item):
                    self.buying = item
                    labels = []
                    icons = []
                    for member in self.party.members:
                        name, power = self.wearing(item, member)
                        labels.append(f"{member.name}  いま:{name}（+{power}）→ +{item.power}")
                        icons.append(member.image)
                    self.chooser = Chooser(f"{item.name}を 誰が 装備する？", labels, icons, None)
                else:
                    self.shop.sell(self.party, item, None)

    def update(self):
        self.make_buttons()

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 100)
        ui.panel(screen, (40, 20, 880, 520), 235)
        ui.text(screen, f"【{self.shop.name}】", 70, 40, 26, ui.YELLOW)
        ui.text(screen, f"所持金 {self.party.gold}G", 890, 46, 21, right=True)
        for i in range(len(self.shop.goods)):
            item = self.shop.goods[i]
            y = 130 + i * 82
            pygame.draw.line(screen, (60, 66, 90), (70, y + 72), (890, y + 72))
            icon = ui.image(item.image, height=64)
            screen.blit(icon, (80, y))
            ui.text(screen, item.name, 170, y + 4, 22)
            ui.text(screen, item.description, 170, y + 38, 17, ui.GRAY)
            ui.text(screen, f"{item.price}G", 740, y + 14, 22, ui.YELLOW, right=True)
        for button in self.buttons:
            button.draw(screen, mouse)
        ui.draw_messages(screen, messages.recent(3), (40, 548, 880, 84), 17)
        if self.chooser is not None:
            self.chooser.draw(screen, mouse)
        if self.confirm is not None:
            self.confirm.draw(screen, mouse)


# ----------------------------------------------
# 塔
# ----------------------------------------------
# 階段の絵の どこへ 向かって のぼるか（x, y）
STAIRS_GOAL = {"bg_stairs_lower.jpg": (560, 190), "bg_stairs_middle.jpg": (260, 300), "bg_stairs_upper.jpg": (200, 200)}


def seal_text(game):
    """今いる階の ボスに 挑むために まだ 足りない こと。足りていれば 空の 文字"""
    import lessons
    if not data.SEALS_ON:
        return ""
    index = game.dungeon.floor_index
    number, need = data.SEALS[index]
    if number > 0:
        stage = lessons.STAGES[number - 1]
        passed = stage.passed_count()
        if passed < need:
            if number == 1:
                return f"試練1で 仲間を {need}人 作る（今 {passed}人）"
            return f"試練{number}「{stage.title}」に 合格する"
    if index == 1 and len(game.party.members) < data.SEAL_MEMBERS:
        return f"ギルドで 仲間を {data.SEAL_MEMBERS}人以上 選ぶ"
    return ""


class DungeonScene:
    def __init__(self, game, entering):
        self.game = game
        self.party = game.party
        self.dungeon = game.dungeon
        self.popup = None
        self.show_status = False
        self.walk_timer = 0
        self.treasure = None
        self.treasure_timer = 0
        self.flash = 0
        self.stairs_key = None        # いま 作ってある 階段の絵の しるし
        self.stairs_picture = None
        if entering:
            self.dungeon.enter()
        self.seal = seal_text(game)   # 封印を 解くのに 足りない こと
        self.popup_kind = ""
        self.buttons = [
            make_button("階段を のぼる", (710, 90, 240, 60), "walk"),
            make_button("道具を 使う", (710, 162, 240, 46), "item"),
            make_button("強さを 見る", (710, 218, 240, 46), "status"),
            make_button("村へ 戻る", (710, 274, 240, 46), "town"),
        ]

    def draw_stairs(self, screen):
        """階段の背景。のぼるほど 階段の 上のほうへ 近づいていく"""
        floor = self.dungeon.current_floor()
        bg = ui.background(floor.background)
        goal = STAIRS_GOAL.get(floor.background, (480, 250))
        walked = self.dungeon.position
        bounce = 0
        if self.walk_timer > 0:
            walked = walked + (14 - self.walk_timer) / 14
            bounce = int(math.sin((14 - self.walk_timer) / 14 * math.pi * 2) * 5)   # 足音に合わせて ゆれる
        zoom = 1 + 0.32 * min(1, walked / floor.steps)
        key = (floor.background, zoom)
        if self.stairs_key == key:   # 止まっているあいだは 前の絵を 使いまわす
            screen.blit(self.stairs_picture, (0, 0))
            return
        w = int(ui.WIDTH / zoom)
        h = int(ui.HEIGHT / zoom)
        x = int(goal[0] * (1 - 1 / zoom))
        y = max(0, min(ui.HEIGHT - h, int(goal[1] * (1 - 1 / zoom)) + bounce))
        self.stairs_key = key
        self.stairs_picture = bg
        if zoom != 1:
            self.stairs_picture = pygame.transform.smoothscale(bg.subsurface((x, y, w, h)), (ui.WIDTH, ui.HEIGHT))
        screen.blit(self.stairs_picture, (0, 0))

    def click(self, pos):
        if self.walk_timer > 0:
            return
        if self.show_status:
            self.show_status = False
            return
        if self.popup is not None:
            result = self.popup.click(pos)
            if result is not None:
                self.popup = None
                if self.popup_kind == "seal" and result == 0:
                    self.game.go("trials")
                elif self.popup_kind == "seal" and result == 1:
                    self.game.go("guild")
                self.popup_kind = ""
            return
        for button in self.buttons:
            if button.hit(pos):
                if button.action == "walk":
                    self.walk_timer = 14
                elif button.action == "item":
                    if len(self.party.items) == 0:
                        say("道具を 持っていない。")
                    else:
                        self.popup = ItemUse(self.party)
                elif button.action == "status":
                    self.show_status = True
                else:
                    say("みんなは 村へ 戻った。")
                    self.game.go("town")

    def sealed(self):
        """封印が 残っていたら 知らせて True を 返す"""
        self.seal = seal_text(self.game)
        if self.seal == "":
            return False
        say(f"階段は 封印されている。封印を 解くには…… {self.seal}")
        self.popup = Chooser("階段は 封印されている", ["スキルアップへ 行く", "ギルドへ 行く"], None, None)
        self.popup_kind = "seal"
        return True

    def step(self):
        """1歩進んだ結果"""
        event = self.dungeon.walk()
        index = self.dungeon.floor_index
        if event == "battle":
            self.game.start_battle(data.make_enemies(index), None)
        elif event == "treasure":
            item = data.make_treasure(index)
            say(f"{story.TREASURE} {item.name}を てにいれた！")
            self.party.add_item(item)
            self.treasure = item
            self.treasure_timer = 80
        elif event == "stairs":
            if self.sealed():
                return
            guardian = data.make_floor_guardian(index)
            self.game.start_battle([guardian], guardian)
        elif event == "boss":
            if not self.sealed():
                self.game.go("boss_story")
        else:
            say("階段を のぼった……。なにも いない。")

    def update(self):
        if self.walk_timer > 0:
            self.walk_timer = self.walk_timer - 1
            if self.walk_timer == 0:
                self.step()
        if self.dungeon.is_last_floor():
            self.buttons[0].label = "闇の王に 挑む"
        elif self.dungeon.position + 1 >= self.dungeon.current_floor().steps:
            self.buttons[0].label = "中ボスに 挑む"
        if self.treasure_timer > 0:
            self.treasure_timer = self.treasure_timer - 1
        if self.flash > 0:
            self.flash = self.flash - 1

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        self.draw_stairs(screen)
        ui.dim(screen, 20)
        floor = self.dungeon.current_floor()
        ui.panel(screen, (10, 10, 940, 54), 215)
        ui.text(screen, f"{self.dungeon.name}  {floor.name}", 30, 22, 24, ui.YELLOW)
        ui.text(screen, f"{self.dungeon.position} / {floor.steps} 歩", 690, 26, 18, right=True)
        ui.bar(screen, 710, 30, 220, 14, self.dungeon.position, floor.steps, ui.GOLD)
        # 1階には 封印が ないので、何も 出さない
        if data.SEALS_ON and self.dungeon.floor_index > 0:
            ui.panel(screen, (10, 72, 560, 36), 215)
            if self.seal == "":
                ui.text(screen, "封印は 解けている。ボスに 挑める！", 28, 80, 17, ui.GREEN)
            else:
                ui.text(screen, f"封印を 解くには：{self.seal}", 28, 80, 17, ui.YELLOW)
        for button in self.buttons:
            button.draw(screen, mouse)
        ui.draw_messages(screen, messages.recent(6), (10, 378, 690, 114))
        draw_party_cards(screen, self.party, None)
        if self.treasure_timer > 0:
            icon = ui.image(self.treasure.image, height=110)
            ui.panel(screen, (300, 130, 360, 210), 235)
            ui.text(screen, "宝箱を 見つけた！", 480, 160, 22, ui.YELLOW, center=True)
            screen.blit(icon, (480 - icon.get_width() // 2, 185))
            ui.text(screen, self.treasure.name, 480, 312, 20, center=True)
        if self.flash > 0:
            cover = pygame.Surface((ui.WIDTH, ui.HEIGHT), pygame.SRCALPHA)
            cover.fill((0, 0, 0, self.flash * 6))
            screen.blit(cover, (0, 0))
        if self.popup is not None:
            self.popup.draw(screen, mouse)
        if self.show_status:
            draw_status(screen, self.party)


# ----------------------------------------------
# 戦闘
# ----------------------------------------------
GAUGE_PER_ACTION = 10   # 仲間が 1回 行動するごとに たまる 必殺技の ゲージ


# 仲間の 立つ場所（足の まん中）。人数ごとに、奥の列と 手前の列に 分けて 重ならないように する
PLACES = {
    1: [(170, 322)],
    2: [(230, 324), (100, 250)],
    3: [(236, 326), (170, 245), (78, 326)],
    4: [(236, 326), (186, 245), (62, 245), (100, 326)],
    5: [(236, 326), (180, 245), (62, 245), (118, 326), (298, 245)],
}
LEAD_PLACE = (394, 330)   # 行動する 仲間が 立つ、一番 手前の 場所
SMALL = 0.72              # 待っている 仲間の 大きさ
STEPS = 8                 # 何フレームで 手前に 出てくるか


class BattleScene:
    def __init__(self, game, battle, boss):
        self.game = game
        self.ultimate_broken = False   # 必殺技の ゲージを 読めなかった
        self.battle = battle
        self.party = battle.party
        self.boss = boss                 # ボス戦なら Boss のインスタンス、普通は None
        self.state = "intro"             # intro / command / target / move / wait / enemy / win / lose / escaped
        self.timer = 45
        self.hero_index = -1
        self.member = None               # 今コマンドを選んでいる仲間
        self.popup = None                # Chooser か ItemUse
        self.popup_kind = ""
        self.skill_number = -1
        self.target_list = []
        self.enemy_queue = []
        self.effects = []                # Popup のリスト
        self.shake = {}                  # キャラ → ゆれる残りフレーム
        self.lunge = {}                  # 敵 → 前に出る残りフレーム
        self.acting = {}                 # 仲間 → 前に踏み出している残りフレーム
        self.front = {}                  # 仲間 → 手前に どれだけ 出ているか（0 〜 STEPS）
        self.move = None                 # いま 動いている 仲間の 行動（effects.py の Move）
        self.lights = []                 # 光の 演出（Slash・Shot・Burst・Wave）
        self.quake = 0                   # 画面が ゆれる 残りフレーム
        self.skill_icon = None           # 頭の上に出す 特技のアイコン
        self.skill_icon_member = None
        self.skill_icon_timer = 0
        self.enemy_rects = []
        self.hero_rects = []
        self.before = []
        self.floor_shade = self.make_floor_shade()
        self.frame = 0
        self.buttons = []
        self.cancel_button = make_button("戻る", (20, 440, 140, 42), "cancel")
        self.boss_angry = False          # ボスが 怒りのせりふを 言ったら True
        self.arena = False               # 試練7の 闘技場なら True（main.py の start_arena が 設定）
        self.charm_flash = 0             # お守りが 光っている 残りフレーム
        for enemy in battle.enemies:
            say(f"{enemy.name}が 現れた！")
        if boss is not None:
            boss.speak_intro()

    def make_floor_shade(self):
        """手前ほど 暗くなる 床の かげ（1回だけ 作って 使いまわす）"""
        floor = pygame.Surface((ui.WIDTH, 150), pygame.SRCALPHA)
        for i in range(150):
            pygame.draw.line(floor, (0, 0, 0, i * 110 // 150), (0, i), (ui.WIDTH, i))
        return floor

    # ---------- 順番の管理 ----------
    def next_hero(self):
        """次に行動する仲間へ。もういなければ敵の番"""
        self.hero_index = self.hero_index + 1
        while self.hero_index < len(self.party.members):
            member = self.party.members[self.hero_index]
            if member.is_alive():
                self.member = member
                member.guarding = False
                self.state = "command"
                self.make_command_buttons()
                return
            self.hero_index = self.hero_index + 1
        self.member = None
        self.enemy_queue = self.battle.alive_enemies()
        if self.boss is not None and self.boss.is_angry():
            # ボスは HPが 半分より 減ると、1ターンに 2回 行動する
            if not self.boss_angry:
                self.boss_angry = True
                self.boss.speak_angry()
            self.enemy_queue.append(self.boss)
        self.state = "enemy"
        self.timer = 30

    def make_command_buttons(self):
        skill_label = "特技"
        if isinstance(self.member, (Mage, Priest)):
            skill_label = "魔法"
        labels = ["攻撃", skill_label, "道具", "防御", "逃げる"]
        actions = ["attack", "skill", "item", "guard", "run"]
        self.buttons = []
        for i in range(5):
            x = 22 + (i % 2) * 146
            y = 374 + (i // 2) * 39
            self.buttons.append(Button(labels[i], (x, y, 138, 34), actions[i], True, None))
        self.buttons[4].enabled = self.battle.can_escape
        if self.game.ultimate is not None:
            # 試練6の 必殺技。ゲージが 100 に なると 押せる
            label = "必殺技"
            ready = False
            if not self.ultimate_broken:
                try:
                    ready = run_in_game(lambda: self.game.ultimate.ready)
                    label = "必殺技！" if ready else f"必殺 {run_in_game(lambda: self.game.ultimate.gauge)}%"
                except Exception:
                    self.ultimate_broken = True   # 毎フレーム 失敗して 重くならないように、この戦闘では もう 呼ばない
                    ready = False
            self.buttons.append(Button(label, (168, 452, 138, 34), "ultimate", True, None))
            self.buttons[5].enabled = ready

    def add_gauge(self):
        """仲間が 行動するたびに 必殺技の ゲージを ためる（試練6：@property の setter が 動く）"""
        ultimate = self.game.ultimate
        if ultimate is None or self.ultimate_broken:
            return

        def add():
            ultimate.gauge = ultimate.gauge + GAUGE_PER_ACTION

        try:
            run_in_game(add)
        except Exception as error:
            say(f"必殺技の ゲージで エラーが起きた！（{trouble(error)}）")

    def strike(self):
        """必殺技を 使う"""
        try:
            label = str(self.game.ultimate.name)
        except Exception:
            label = "必殺技！"
        self.start_move("ultimate", None, label, self.do_strike)

    def do_strike(self):
        self.remember_hp()

        def empty():
            self.game.ultimate.gauge = -GAUGE_PER_ACTION   # setter が 0 に おさめる

        try:
            run_in_game(self.game.ultimate.strike, self.member, self.battle.alive_enemies())
            run_in_game(empty)
        except Exception as error:
            say(f"必殺技で エラーが起きた！（{trouble(error)}）")
        self.after_action()

    # ---------- ダメージ表示のための記録 ----------
    def remember_hp(self):
        self.before = []
        for character in self.party.members + self.battle.enemies:
            self.before.append([character, character.hp, character.mp])

    def show_changes(self):
        """HPと MPの 変化を、数字と 光で 見せる"""
        for character, hp, mp in self.before:
            diff = character.hp - hp
            if diff < 0:
                self.add_number(character, str(-diff), ui.WHITE)
                self.shake[character] = 18
            elif diff > 0:
                self.add_number(character, f"+{diff}", ui.GREEN)
                self.add_heal(character, HP_LIGHT, 0)
            gain = character.mp - mp
            if gain > 0 and character in self.party.members:
                self.add_number(character, f"MP+{gain}", MP_LIGHT)
                self.add_heal(character, MP_LIGHT, 8 if diff > 0 else 0)   # 両方なら 青は 少し おくれて

    def add_number(self, character, label, color):
        x, y = self.position_of(character)
        # 同じ場所に数字が重ならないよう、少しずらす
        for effect in self.effects:
            if abs(effect.x - x) < 20 and effect.timer > 30:
                y = y - 34
        self.effects.append(Popup(label, x, y, color))

    def add_heal(self, character, color, delay):
        for pair in self.enemy_rects + self.hero_rects:
            if pair[0] == character:
                self.lights.append(Heal(character, pair[1].centerx, pair[1].bottom - 6, color, delay))

    def position_of(self, character):
        for pair in self.enemy_rects + self.hero_rects:
            if pair[0] == character:
                return pair[1].centerx, pair[1].y + pair[1].height // 3
        return 480, 300

    def after_action(self):
        """仲間が行動したあと：少し待ってから次へ"""
        self.add_gauge()
        if not self.arena:
            self.battle.limit_stats()
        self.show_changes()
        self.state = "wait"
        self.timer = 32

    def win(self):
        self.battle.give_reward()
        if self.arena:
            import lessons
            lessons.mark_passed("arena_final_win")
            say("闘技場を 制覇した！ オブジェクト指向マスターの 称号を 手に入れた！")
        if self.boss is not None:
            self.boss.speak_last_words()
        self.state = "win"
        self.timer = 30

    # ---------- 行動 ----------
    def start_move(self, kind, target, label, action):
        """仲間が 動きだす。敵に 届いた ときに action（ダメージの計算）が 呼ばれる（effects.py の Move）"""
        self.move = Move(self.member, kind, target, label, action)
        self.state = "move"

    def update_move(self):
        move = self.move
        move.frame = move.frame + 1
        if move.kind == "shot" and move.frame == move.hit - 10:
            x, y = self.position_of(move.member)
            self.lights.append(Shot((x + 34, y), self.position_of(move.target), move.color))
        if move.frame == move.hit:
            self.show_hit(move)
            move.action()
            if self.state == "wait":
                self.timer = move.rest
        if move.finished():
            self.move = None

    def show_hit(self, move):
        """当たった しゅんかんの 光"""
        if not move.is_big():
            x, y = self.position_of(move.target)
            if move.kind == "run":
                self.lights.append(Slash(x, y, move.color))
            else:
                self.lights.append(Burst(x, y, move.color, 0, 60))
            return
        strong = move.kind == "ultimate"
        x, y = self.position_of(move.member)
        self.lights.append(Wave(x, 220, move.color, 3 if strong else 2))
        self.quake = 30 if strong else 18
        for enemy in self.battle.alive_enemies():
            x, y = self.position_of(enemy)
            self.lights.append(Burst(x, y, move.color, 6 + (x - 480) // 50, 120 if strong else 90))
            if strong:
                self.lights.append(Burst(x + 40, y + 50, (255, 255, 255), 18, 70))

    def attack(self, target):
        self.start_move("run", target, "", lambda: self.do_attack(target))

    def do_attack(self, target):
        self.remember_hp()
        try:
            run_in_game(self.member.normal_attack, target)
        except Exception as error:
            # 転職の試練で 書いた normal_attack に 間違いがあっても 止まらないように
            say(f"攻撃で エラーが起きた！（{trouble(error)}）")
        self.after_action()

    def cast(self, target):
        skill = self.member.skills()[self.skill_number]
        if skill.target == "enemies":
            self.start_move("all", None, skill.name, lambda: self.do_cast(target))
        elif skill.target == "enemy":
            kind = "shot" if self.member.image in FAR else "run"
            self.start_move(kind, target, skill.name, lambda: self.do_cast(target))
        else:
            self.do_cast(target)
            if self.state == "wait":
                self.acting[self.member] = 30

    def do_cast(self, target):
        self.remember_hp()
        skill = self.member.skills()[self.skill_number]
        try:
            ok = run_in_game(self.member.use_skill, self.skill_number, target, self.battle.alive_enemies(), self.party.members)
        except Exception as error:
            # ギルドで作ったクラスに 間違いがあっても、ゲームが止まらないようにする
            say(f"{skill.name}で エラーが起きた！（{trouble(error)}）")
            say("ギルドで コードを 直してみよう。")
            ok = False
        if ok:
            if skill.icon is not None:
                self.skill_icon = skill.icon
                self.skill_icon_member = self.member
                self.skill_icon_timer = 40
            self.after_action()
        else:
            self.state = "command"   # 使えなかったら 選び直す
            self.move = None

    def choose_skill(self, number):
        self.skill_number = number
        skill = self.member.skills()[number]
        if skill.target == "enemy":
            if len(self.battle.alive_enemies()) == 1:
                self.cast(self.battle.alive_enemies()[0])
            else:
                self.state = "target"
                self.popup_kind = "skill"
        elif skill.target == "ally" or skill.target == "fallen":
            self.target_list = []
            for member in self.party.members:
                if member.is_alive() == (skill.target == "ally"):
                    self.target_list.append(member)
            self.popup = member_chooser(f"{skill.name}を 誰に？", self.target_list)
            self.popup_kind = "ally"
        else:
            self.cast(None)

    def open_skills(self):
        skills = self.member.skills()
        labels = []
        enabled = []
        for skill in skills:
            labels.append(f"{skill.name}（MP{skill.mp}）　{skill.description}")
            ok = self.member.mp >= skill.mp
            if skill.target == "fallen":
                ok = ok and len(self.party.alive_members()) < len(self.party.members)
            enabled.append(ok)
        icons = []
        for skill in skills:
            icons.append(skill.icon)
        self.popup = Chooser(f"{self.member.name}の 特技・魔法", labels, icons, enabled)
        self.popup_kind = "skills"

    # ---------- クリック ----------
    def click(self, pos):
        if self.state in ["win", "lose", "escaped"]:
            if self.timer > 0:
                return
            if self.arena:
                # 闘技場は 負けても お金は へらない。全回復して ギルドへ
                self.party.full_recover()
                self.game.go("guild")
            elif self.state == "win" and self.boss is not None:
                if self.game.dungeon.is_last_floor():
                    self.game.go("ending")
                else:
                    say("上の階へ続く 階段が 開いた！")
                    self.game.dungeon.go_up()
                    self.game.go("dungeon")
            elif self.state == "lose":
                self.game.go("game_over")
            else:
                self.game.go("dungeon")
            return
        if self.popup is not None:
            self.click_popup(pos)
            return
        if self.state == "target":
            if self.cancel_button.hit(pos):
                self.state = "command"
                return
            for pair in self.enemy_rects:
                if pair[0].is_alive() and pair[1].collidepoint(pos):
                    self.state = "command"
                    if self.popup_kind == "attack":
                        self.attack(pair[0])
                    else:
                        self.cast(pair[0])
                    return
            return
        if self.state != "command":
            return
        for button in self.buttons:
            if button.hit(pos):
                self.press(button.action)
                return

    def click_popup(self, pos):
        result = self.popup.click(pos)
        if result is None:
            return
        kind = self.popup_kind
        self.popup = None
        if kind == "item":
            if result == "used":
                self.acting[self.member] = 30
                self.after_action()
        elif kind == "skills":
            if result != -1:
                self.choose_skill(result)
        elif kind == "ally":
            if result != -1:
                self.cast(self.target_list[result])

    def press(self, action):
        if action == "attack":
            if len(self.battle.alive_enemies()) == 1:
                self.attack(self.battle.alive_enemies()[0])
            else:
                self.state = "target"
                self.popup_kind = "attack"
        elif action == "ultimate":
            self.strike()
        elif action == "skill":
            self.open_skills()
        elif action == "item":
            if len(self.party.items) == 0:
                say("道具を 持っていない。")
            else:
                self.remember_hp()
                self.popup = ItemUse(self.party)
                self.popup_kind = "item"
        elif action == "guard":
            self.remember_hp()
            self.member.guard()
            self.after_action()
        elif action == "run":
            self.remember_hp()
            if self.battle.try_escape():
                self.battle.restore_stats()
                self.state = "escaped"
                self.timer = 20
            else:
                self.after_action()

    # ---------- 毎フレームの動き ----------
    def update(self):
        self.frame = self.frame + 1
        for effect in self.effects:
            effect.update()
        alive_effects = []
        for effect in self.effects:
            if effect.timer > 0:
                alive_effects.append(effect)
        self.effects = alive_effects
        for character in list(self.shake.keys()):
            self.shake[character] = self.shake[character] - 1
            if self.shake[character] <= 0:
                del self.shake[character]
        for character in list(self.lunge.keys()):
            self.lunge[character] = self.lunge[character] - 1
            if self.lunge[character] <= 0:
                del self.lunge[character]
        for character in list(self.acting.keys()):
            self.acting[character] = self.acting[character] - 1
            if self.acting[character] <= 0:
                del self.acting[character]
        self.update_front()
        if self.skill_icon_timer > 0:
            self.skill_icon_timer = self.skill_icon_timer - 1
        if self.charm_flash > 0:
            self.charm_flash = self.charm_flash - 1
        if self.quake > 0:
            self.quake = self.quake - 1
        for light in self.lights:
            light.timer = light.timer - 1
        self.lights = [light for light in self.lights if light.timer > 0]
        if self.move is not None:
            self.update_move()
            if self.state == "move":
                return

        if self.timer > 0:
            self.timer = self.timer - 1
            return
        if self.state == "intro":
            self.begin_turn()
        elif self.state == "charm":
            if self.battle.is_won():
                self.win()
            elif self.battle.is_lost():
                self.battle.restore_stats()
                say("パーティーは 全滅した……")
                self.state = "lose"
                self.timer = 40
            else:
                self.next_hero()
        elif self.state == "wait":
            if self.battle.is_won():
                self.win()
            else:
                self.next_hero()
        elif self.state == "enemy":
            self.enemy_step()

    def leader(self):
        """いま 行動している 仲間（いなければ None）"""
        if self.state in ["command", "target", "move", "wait"] and self.member is not None and self.member.is_alive():
            return self.member
        return None

    def update_front(self):
        """行動する 仲間は 手前へ、終わった 仲間は 元の 場所へ、少しずつ 動かす"""
        for member in self.party.members:
            now = self.front.get(member, 0)
            if member == self.leader():
                self.front[member] = min(STEPS, now + 1)
            else:
                self.front[member] = max(0, now - 1)

    def enemy_step(self):
        """敵を1体ずつ、少し間をあけて行動させる"""
        if len(self.enemy_queue) > 0 and not self.battle.is_lost():
            enemy = self.enemy_queue.pop(0)
            if enemy.is_alive():
                self.remember_hp()
                try:
                    run_in_game(enemy.act, self.party.alive_members())
                except Exception as error:
                    # 闘技場の 魔物（生徒の コード）に 間違いがあっても 止まらないように
                    say(f"{enemy.name}の 行動で エラーが起きた！（{trouble(error)}）")
                self.lunge[enemy] = 20
                self.show_changes()
                self.timer = 50
            return
        if self.battle.is_lost():
            self.battle.restore_stats()
            say("パーティーは 全滅した……")
            self.state = "lose"
            self.timer = 40
            return
        self.battle.turn = self.battle.turn + 1
        self.hero_index = -1
        self.begin_turn()

    def begin_turn(self):
        """ターンの始め。お守りぶくろが あれば 発動する（試練4：ポリモーフィズム）"""
        bag = self.game.charm_bag
        if bag is None:
            self.next_hero()
            return
        self.remember_hp()
        try:
            run_in_game(bag.activate_all, self.party.alive_members(), self.battle.alive_enemies())
        except Exception as error:
            say(f"お守りで エラーが起きた！（{trouble(error)}）")
        self.show_changes()
        self.charm_flash = 40
        self.state = "charm"
        self.timer = 40

    # ---------- 描画 ----------
    def layout_enemies(self):
        """敵をステージの右がわに並べる"""
        if self.boss is not None:
            picture = ui.image(self.boss.image, height=265 if not self.game.dungeon.is_last_floor() else 290)
            if picture.get_width() > 435:
                picture = ui.image(self.boss.image, width=435)
            rect = picture.get_rect()
            rect.midbottom = (700, 318 + foot_gap(picture))
            self.enemy_rects = [[self.boss, rect, picture]]
            return
        pictures = []
        total = 0
        for enemy in self.battle.enemies:
            picture = ui.image(enemy.image, height=150)
            pictures.append(picture)
            total = total + picture.get_width() + 16
        # 右がわ（x 470〜930）に入りきらなければ小さくする
        scale = min(1.0, 460 / total)
        x = 700 - int(total * scale) // 2
        self.enemy_rects = []
        for i in range(len(self.battle.enemies)):
            picture = pictures[i]
            if scale < 1.0:
                picture = ui.image(self.battle.enemies[i].image, height=int(150 * scale))
            rect = picture.get_rect()
            feet = 318
            if i % 2 == 1:
                feet = 290   # ひとつおきに少し奥に立たせる
            rect.bottomleft = (x, feet + foot_gap(picture))
            self.enemy_rects.append([self.battle.enemies[i], rect, picture])
            x = x + picture.get_width() + int(16 * scale)

    def layout_heroes(self):
        """仲間を 2列に 並べる。行動する 仲間は 大きくなって 一番 手前に 出てくる"""
        members = self.party.members
        places = PLACES[max(1, min(5, len(members)))]
        self.hero_rects = []
        for i in range(len(members)):
            member = members[i]
            home_x, home_feet = places[i % len(places)]
            near = self.front.get(member, 0) / STEPS
            x = int(home_x + (LEAD_PLACE[0] - home_x) * near)
            feet = int(home_feet + (LEAD_PLACE[1] - home_feet) * near)
            size = SMALL + (1.0 - SMALL) * near
            pose = "stand"
            if member in self.acting:
                pose = "act"
                x = x + int(math.sin(self.acting[member] / 30 * math.pi) * 24)
            if self.move is not None and self.move.member == member:
                pose = self.move.pose()
                x, feet = self.move_place(x, feet)
            picture = hero_sprite(member, pose, size)
            rect = picture.get_rect()
            rect.midbottom = (x, feet + foot_gap(picture))
            self.hero_rects.append([member, rect, picture])

    def move_place(self, x, feet):
        """動いている 仲間の 足の 場所"""
        goal_x = 410 if self.move.is_big() else x + 20
        goal_feet = 316 if self.move.is_big() else feet
        if self.move.kind == "run":
            for triple in self.enemy_rects:
                if triple[0] == self.move.target:
                    # 敵の すぐ 左。大きな ボスは 絵の はしに すきまが あるので 少し 中へ
                    goal_x = triple[1].left - 40 + max(0, triple[1].width - 160) // 3
                    goal_feet = triple[1].bottom + 4
        near = self.move.nearness()
        return int(x + (goal_x - x) * near), int(feet + (goal_feet - feet) * near)

    def draw_mover(self, screen, rect, picture):
        """走っている 仲間。後ろに 薄い 残像が つく"""
        move = self.move
        lift = move.lift()
        self.draw_shadow(screen, rect, foot_gap(picture))
        if move.kind == "run" and 3 < move.frame < move.hit:
            for i in (2, 1):
                ghost = ui.remember(("ghost", id(picture), i), lambda: self.make_ghost(picture, 130 // i))
                screen.blit(ghost, (rect.x - i * 26, rect.y - lift + i * 5))
        move.draw_charge(screen, rect.centerx, rect.y + rect.height // 2)
        screen.blit(picture, (rect.x, rect.y - lift))
        if move.member == self.skill_icon_member and self.skill_icon_timer > 0 and not move.is_big():
            icon = ui.image(self.skill_icon, height=46)
            screen.blit(icon, (rect.centerx - icon.get_width() // 2, rect.y - 54))

    def make_ghost(self, picture, alpha):
        ghost = picture.copy()
        ghost.set_alpha(alpha)
        return ghost

    def draw_lights(self, screen):
        """光は ステージの 中だけに かく"""
        clip = screen.get_clip()
        screen.set_clip(STAGE)
        for light in self.lights:
            if isinstance(light, Heal):
                # 仲間が 動いても 光が ついていく
                for pair in self.enemy_rects + self.hero_rects:
                    if pair[0] == light.character:
                        light.x = pair[1].centerx
                        light.y = pair[1].bottom - 6
            light.draw(screen)
        if self.move is not None:
            self.move.draw_label(screen)
        screen.set_clip(clip)

    def draw_shadow(self, screen, rect, gap):
        """足元の影。gap … 絵の下の すきま（foot_gap）"""
        width = min(rect.width, 260) * 4 // 5
        height = max(16, width // 7)
        shadow = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 125), shadow.get_rect())
        screen.blit(shadow, (rect.centerx - width // 2, rect.bottom - gap - height * 2 // 3))

    def draw_spotlight(self, screen, rect, gap):
        """行動する 仲間の 足元の 光の 輪"""
        wide = 128 + int(math.sin(self.frame / 10) * 6)
        ring = pygame.Rect(0, 0, wide, 26)
        ring.center = (rect.centerx, rect.bottom - gap - 3)
        draw_glow(screen, rect.centerx, rect.centery + 10, 116, (120, 100, 40))
        pygame.draw.ellipse(screen, (110, 88, 30), ring)
        pygame.draw.ellipse(screen, ui.YELLOW, ring, 3)

    def draw_heroes(self, screen):
        # 奥の 仲間から 順に かく。手前に 出ている 仲間は 最後
        order = sorted(self.hero_rects, key=lambda triple: (triple[0] == self.leader(), self.front.get(triple[0], 0), triple[1].bottom))
        choosing = self.state in ["command", "target"]
        for triple in order:
            member = triple[0]
            rect = triple[1]
            picture = triple[2]
            if self.move is not None and self.move.member == member:
                continue   # 動いている 仲間は 最後に 一番 手前へ
            if not member.is_alive():
                # 倒れた仲間は横になって灰色
                lying = pygame.transform.rotate(picture, 90).copy()
                lying.fill((110, 110, 120, 255), special_flags=pygame.BLEND_RGBA_MULT)
                screen.blit(lying, (rect.centerx - lying.get_width() // 2, rect.bottom - foot_gap(picture) - lying.get_bounding_rect(128).bottom))
                continue
            if choosing and member == self.member:
                self.draw_spotlight(screen, rect, foot_gap(picture))
            else:
                self.draw_shadow(screen, rect, foot_gap(picture))
                if choosing and self.front.get(member, 0) == 0:
                    picture = dark_sprite(member, picture, SMALL)
            x = rect.x
            if member in self.shake:
                x = x + int(math.sin(self.shake[member] * 1.8) * 6)
                picture = picture.copy()
                picture.fill((255, 130, 130, 255), special_flags=pygame.BLEND_RGBA_MULT)
            screen.blit(picture, (x, rect.y))
            if member.guarding:
                ui.text(screen, "防御", rect.centerx, rect.y - 6, 14, ui.BLUE, center=True)
            if member == self.member and self.state in ["command", "target"]:
                y = rect.y - 22 + int(math.sin(self.frame / 8) * 4)
                ui.text(screen, "▼", rect.centerx, y, 26, ui.YELLOW, center=True)
            if member == self.skill_icon_member and self.skill_icon_timer > 0:
                icon = ui.image(self.skill_icon, height=46)
                screen.blit(icon, (rect.centerx - icon.get_width() // 2, rect.y - 54))

        for triple in self.hero_rects:
            if self.move is not None and self.move.member == triple[0]:
                self.draw_mover(screen, triple[1], triple[2])

    def draw_charms(self, screen):
        """持っている お守りの アイコン（発動したときは 光る）"""
        bag = self.game.charm_bag
        if bag is None:
            return
        import lessons
        x = 140
        for charm in lessons.charms_in(bag):
            if charm.icon is not None and ui.has_image(charm.icon):
                if self.charm_flash > 0:
                    pygame.draw.circle(screen, ui.YELLOW, (x + 17, 26), 22 + self.charm_flash // 8)
                icon = ui.image(charm.icon, height=34)
                screen.blit(icon, (x, 9))
                x = x + 42

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        shift = (0, 0)
        if self.quake > 0:
            shift = (int(math.sin(self.quake * 2.1) * self.quake / 3), int(math.cos(self.quake * 1.7) * self.quake / 4))
        if self.arena:
            screen.blit(ui.background("bg_hall_top.jpg"), shift)
        else:
            screen.blit(ui.background(self.game.dungeon.current_floor().hall), shift)
        # ステージの床（下のほうを少し暗く）
        screen.blit(self.floor_shade, (0, 190))

        self.layout_enemies()
        self.layout_heroes()
        if self.move is not None and self.move.darkness() > 0:
            dark = self.move.darkness()
            screen.blit(ui.remember(("stage dark", dark), lambda: ui.dim_cover(dark)), (0, 0), STAGE)
        for triple in self.enemy_rects:
            enemy = triple[0]
            rect = triple[1]
            picture = triple[2]
            if not enemy.is_alive() and enemy not in self.shake:
                continue
            self.draw_shadow(screen, rect, foot_gap(picture))
            x = rect.x
            y = rect.y
            if enemy in self.shake:
                x = x + int(math.sin(self.shake[enemy] * 1.8) * 8)
                picture = picture.copy()
                picture.fill((255, 120, 120, 255), special_flags=pygame.BLEND_RGBA_MULT)
            if enemy in self.lunge:
                # 左にいる仲間のほうへ突進する
                x = x - int(math.sin(self.lunge[enemy] / 20 * math.pi) * 60)
            if enemy.image == "bat.png":
                y = y - 16 + int(math.sin((self.frame + rect.x) / 20) * 5)   # コウモリだけ 飛んでいる
            screen.blit(picture, (x, y))
            if enemy.is_alive():
                ui.bar(screen, rect.centerx - 45, min(rect.bottom + 4, 328), 90, 7, enemy.hp, enemy.max_hp, ui.RED)
                ui.text(screen, enemy.name, rect.centerx, rect.y - 4, 15, center=True)
            if self.state == "target" and enemy.is_alive() and rect.collidepoint(mouse):
                pygame.draw.rect(screen, ui.YELLOW, rect.inflate(10, 10), 3, border_radius=8)
        self.draw_heroes(screen)
        self.draw_lights(screen)
        self.draw_charms(screen)

        # 左下：コマンド
        ui.panel(screen, (10, 340, 310, 154), 225)
        if self.state == "command":
            ui.text(screen, f"▼ {self.member.name}は どうする？", 22, 346, 17, ui.YELLOW)
            for button in self.buttons:
                button.draw(screen, mouse)
        elif self.state == "target":
            ui.text(screen, "敵を クリックして 選ぶ", 22, 380, 18, ui.YELLOW)
            self.cancel_button.draw(screen, mouse)
        elif self.state == "enemy":
            ui.text(screen, "敵の 攻撃！", 22, 400, 20, ui.RED)
        elif self.state == "intro":
            ui.text(screen, f"ターン {self.battle.turn}", 22, 400, 20)
        elif self.state in ["move", "wait", "charm"]:
            ui.text(screen, "……", 22, 400, 20)
        else:
            ui.text(screen, "クリックで 続ける", 22, 420, 18, ui.YELLOW)
        ui.panel(screen, (10, 8, 120, 34), 200)
        ui.text(screen, f"ターン {self.battle.turn}", 70, 25, 17, center=True)

        ui.draw_messages(screen, messages.recent(6), (330, 340, 620, 154), 17)
        draw_party_cards(screen, self.party, self.member)
        for i in range(len(self.party.members)):
            member = self.party.members[i]
            if member in self.shake:
                rect = card_rects(len(self.party.members))[i]
                pygame.draw.rect(screen, ui.RED, rect, 4, border_radius=10)
        for effect in self.effects:
            effect.draw(screen)

        if self.state in ["win", "lose", "escaped"]:
            label = {"win": "勝利！", "lose": "全滅……", "escaped": "逃げきった"}[self.state]
            color = {"win": ui.YELLOW, "lose": ui.RED, "escaped": ui.WHITE}[self.state]
            ui.panel(screen, (330, 150, 300, 90), 235)
            ui.text(screen, label, 480, 195, 40, color, center=True)
        if self.popup is not None:
            self.popup.draw(screen, mouse)
