# ==============================================
# guild_scenes.py  冒険者ギルドの画面
#
#   GuildScene     … ギルドの入口
#   PartyScene     … 仲間を 選ぶ（パーティー編成）
#   TrialMapScene  … コーディングの試練（7段階）の 一覧
#   LessonSelectScene … 試練の中から 1つ 選ぶ（職業・転職）
#   CodingScene    … クラスを書いて チェックする
#   NameScene      … 合格したら 名前を決めて 仲間にする
#   FarewellScene  … ギルドで作った仲間と 別れる
# ==============================================
import os

import pygame

import blanks
import job_lab
import lessons
import messages
import save_data
import slides
import ui
from characters import Character, Hero, Skill, Warrior, Mage, Priest
from editor import TextEditor, code_font, draw_code_line
from messages import say
from scenes import face_image
from ui import Button, Chooser, make_button

MAX_PARTY = 5


def fit_size(text, size, width):
    """text が width に おさまる 文字の大きさ"""
    while size > 11 and ui.font(size).size(text)[0] > width:
        size = size - 1
    return size
FORGE_PRICE = 50


def job_of(game, job):
    """その職業の仲間が もういれば、そのキャラを返す"""
    for member in game.roster:
        if member.image == job.image:
            return member
    return None


# ----------------------------------------------
# ギルドの入口
# ----------------------------------------------
class GuildScene:
    def __init__(self, game):
        self.game = game
        self.note = ""
        self.make_buttons()

    def sword_is_off(self):
        """魔法剣を 誰も 装備していなければ True"""
        sword = self.game.magic_sword
        holder = self.game.magic_sword_holder
        return holder not in self.game.roster or holder.weapon_name != sword.name

    def make_buttons(self):
        pairs = [
            ("仲間を 選ぶ（パーティー編成）", "party"),
            ("コーディングの試練（新しい仲間 など）", "make"),
            ("仲間と 別れる", "farewell"),
        ]
        if self.game.magic_sword is not None:
            if self.sword_is_off():
                pairs.append(("魔法剣を 装備し直す", "wear"))
            else:
                pairs.append((f"魔法剣を 鍛える（{FORGE_PRICE}G）", "forge"))
        pairs.append(("村へ 戻る", "town"))
        step = 200 // len(pairs)
        self.buttons = []
        for i in range(len(pairs)):
            self.buttons.append(make_button(pairs[i][0], (300, 300 + i * step + (i * 2), 360, step - 6), pairs[i][1]))

    def click(self, pos):
        for button in self.buttons:
            if button.hit(pos):
                if button.action == "party":
                    self.game.scene = PartyScene(self.game)
                elif button.action == "make":
                    self.game.scene = TrialMapScene(self.game)
                elif button.action == "farewell":
                    self.game.scene = FarewellScene(self.game)
                elif button.action == "forge":
                    self.forge()
                elif button.action == "wear":
                    self.wear_sword()
                    self.make_buttons()
                else:
                    self.game.go("town")

    def wear_sword(self):
        """店で 買った 武器と 入れ替えた 魔法剣を、元の 持ち主（いなければ 先頭の 仲間）が つけ直す"""
        holder = self.game.magic_sword_holder
        if holder not in self.game.roster:
            holder = self.game.party.members[0]
        try:
            job_lab.run_in_game(self.game.magic_sword.equip, holder)
            self.game.magic_sword_holder = holder
        except Exception as error:
            say(f"魔法剣で エラーが起きた！（{job_lab.trouble(error)}）")

    def forge(self):
        """魔法剣を 鍛える（ゲームは forge・level・equip しか 使わない ＝ カプセル化）"""
        sword = self.game.magic_sword
        if self.game.party.gold < FORGE_PRICE:
            say("お金が 足りない！")
            return
        try:
            if job_lab.run_in_game(sword.forge):
                self.game.party.gold = self.game.party.gold - FORGE_PRICE
                say(f"{sword.name}を 鍛えた！ レベル{sword.level()}になった。")
                holder = self.game.magic_sword_holder
                if holder in self.game.roster:
                    job_lab.run_in_game(sword.equip, holder)
            else:
                say(f"{sword.name}は もう これ以上 鍛えられない。")
        except Exception as error:
            say(f"魔法剣で エラーが起きた！（{job_lab.trouble(error)}）")

    def update(self):
        pass

    def draw(self, screen):
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 120)
        ui.panel(screen, (180, 40, 600, 470), 235)
        ui.text(screen, "冒険者ギルド", 480, 80, 30, ui.YELLOW, center=True)
        ui.text(screen, "受付「ようこそ！ 仲間を 選んだり、新しい仲間を 探したり できますよ。」", 480, 130, 15, center=True)
        step = min(92, 580 // len(self.game.roster))
        x = 480 - len(self.game.roster) * step // 2
        for member in self.game.roster:
            face = face_image(member, 110, step - 4)
            screen.blit(face, (x + step // 2 - face.get_width() // 2, 160))
            mark = "★" if member in self.game.party.members else ""
            ui.text(screen, mark + member.name, x + step // 2, 280, 13 if step < 92 else 14, center=True)
            x = x + step
        for button in self.buttons:
            button.draw(screen, pygame.mouse.get_pos())
        sword = self.game.magic_sword
        if sword is not None:
            try:
                ui.text(screen, f"{sword.name}  Lv{sword.level()}・{sword.element()}・攻撃+{sword.power}", 480, 512, 13, ui.GRAY, center=True)
            except Exception:
                pass
        ui.draw_messages(screen, messages.recent(3), (180, 530, 600, 96), 16)


# ----------------------------------------------
# パーティー編成
# ----------------------------------------------
def roster_rect(i, count):
    """仲間の カードの 場所。4人までなら 1段で 大きく、5人からは 2段"""
    if count <= 4:
        left = 480 - (count * 222 - 12) // 2
        return pygame.Rect(left + i * 222, 110, 210, 400)
    return pygame.Rect(40 + (i % 4) * 222, 90 + (i // 4) * 232, 210, 222)


def draw_roster_face(screen, member, rect, alpha=255):
    """カードいっぱいに 仲間の 絵を かく。下の 44 は 名前と 職業"""
    face = face_image(member, rect.height - 46, rect.width - 8)
    if alpha < 255:
        face = face.copy()
        face.set_alpha(alpha)
    screen.blit(face, (rect.centerx - face.get_width() // 2, rect.bottom - 44 - face.get_height()))


class PartyScene:
    def __init__(self, game):
        self.game = game
        self.chosen = list(game.party.members)
        self.note = f"クリックで 入れる・外す（1〜{MAX_PARTY}人）"
        self.buttons = [
            make_button("決定", (560, 570, 170, 48), "ok"),
            make_button("戻る", (750, 570, 170, 48), "back"),
        ]

    def card_rect(self, i):
        return roster_rect(i, len(self.game.roster))

    def click(self, pos):
        for button in self.buttons:
            if button.hit(pos):
                if button.action == "ok":
                    self.game.party.members = self.chosen
                    names = []
                    for member in self.chosen:
                        names.append(member.name)
                    say("パーティー：" + "・".join(names))
                self.game.scene = GuildScene(self.game)
                return
        for i in range(len(self.game.roster)):
            if self.card_rect(i).collidepoint(pos):
                member = self.game.roster[i]
                if member in self.chosen:
                    if len(self.chosen) == 1:
                        self.note = "誰か1人は パーティーに いないとね！"
                    else:
                        self.chosen.remove(member)
                elif len(self.chosen) >= MAX_PARTY:
                    self.note = f"パーティーは {MAX_PARTY}人までです"
                else:
                    self.chosen.append(member)

    def update(self):
        pass

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 150)
        ui.text(screen, "仲間を 選ぶ", 40, 30, 26, ui.YELLOW)
        ui.text(screen, self.note, 920, 40, 16, right=True)
        for i in range(len(self.game.roster)):
            member = self.game.roster[i]
            rect = self.card_rect(i)
            chosen = member in self.chosen
            ui.panel(screen, rect, 235, ui.YELLOW if chosen else (90, 90, 110))
            draw_roster_face(screen, member, rect)
            ui.text(screen, member.name, rect.centerx, rect.bottom - 34, 18, center=True)
            ui.text(screen, f"{member.job_name()}  Lv{member.level}", rect.centerx, rect.bottom - 13, 14, ui.GRAY, center=True)
            if chosen:
                number = self.chosen.index(member) + 1
                pygame.draw.circle(screen, ui.YELLOW, (rect.x + 22, rect.y + 22), 16)
                ui.text(screen, str(number), rect.x + 22, rect.y + 22, 18, ui.DARK, center=True)
            if rect.collidepoint(mouse):
                pygame.draw.rect(screen, ui.WHITE, rect, 2, border_radius=10)
        for button in self.buttons:
            button.draw(screen, mouse)


# ----------------------------------------------
# 試練マップ
# ----------------------------------------------
class TrialMapScene:
    def __init__(self, game, return_to="guild"):
        self.return_to = return_to
        self.game = game
        self.back = make_button("戻る", (790, 580, 150, 44), "back")
        self.note = ""

    def row_rect(self, i):
        return pygame.Rect(30, 68 + i * 72, 900, 66)

    def click(self, pos):
        if self.back.hit(pos):
            self.game.go(self.return_to)
            return
        for i in range(len(lessons.STAGES)):
            if self.row_rect(i).collidepoint(pos):
                if not lessons.unlocked(i):
                    self.note = "前の試練に 合格すると 開放されます"
                    return
                stage = lessons.STAGES[i]
                if slides.was_seen(stage.number):
                    self.open_stage(stage)
                else:   # はじめての 試練は、先に 説明スライドを 見せる
                    self.game.scene = slides.SlideScene(self.game, stage, lambda: self.open_stage(stage))
                return

    def open_stage(self, stage):
        if len(stage.lessons) == 1:
            self.game.scene = CodingScene(self.game, stage.lessons[0], self)
        else:
            self.game.scene = LessonSelectScene(self.game, stage, self)

    def update(self):
        pass

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 160)
        ui.text(screen, "コーディングの試練", 30, 24, 28, ui.YELLOW)
        ui.text(screen, "合格すると 次の試練が 開放されます", 300, 34, 15)
        ui.text(screen, self.note, 930, 34, 15, ui.RED, right=True)
        for i in range(len(lessons.STAGES)):
            stage = lessons.STAGES[i]
            rect = self.row_rect(i)
            open_ = lessons.unlocked(i)
            cleared = stage.cleared()
            border = ui.YELLOW if cleared else (ui.GOLD if open_ else (70, 70, 85))
            ui.panel(screen, rect, 235, border)
            if open_ and rect.collidepoint(mouse):
                pygame.draw.rect(screen, ui.WHITE, rect, 2, border_radius=10)
            color = ui.YELLOW if open_ else ui.GRAY
            pygame.draw.circle(screen, color, (rect.x + 40, rect.centery), 23)
            ui.text(screen, str(stage.number), rect.x + 40, rect.centery, 22, ui.DARK, center=True)
            picture = ui.image(stage.lessons[0].image, height=62)
            if not open_:
                picture = picture.copy()
                picture.set_alpha(60)
            screen.blit(picture, (rect.x + 118 - picture.get_width() // 2, rect.bottom - 3 - picture.get_height()))
            ui.text(screen, stage.title, rect.x + 170, rect.y + 7, 20, color)
            ui.text(screen, f"【{stage.theme}】", rect.x + 170 + ui.font(20).size(stage.title)[0] + 14, rect.y + 9, 16,
                    (110, 220, 210) if open_ else ui.GRAY)
            ui.text(screen, stage.description, rect.x + 170, rect.y + 38, 15, ui.WHITE if open_ else ui.GRAY)
            if not open_:
                status = "まだ 開いていない"
                status_color = ui.GRAY
            elif cleared:
                status = "合格！"
                status_color = ui.YELLOW
                if stage.number == 7 and lessons.is_passed("arena_final_win"):
                    status = "制覇！"
            else:
                status = "挑戦できる"
                status_color = ui.GREEN
            if open_ and len(stage.lessons) > 1:
                status = status + f"  {stage.passed_count()}/{len(stage.lessons)}"
            ui.text(screen, status, rect.right - 20, rect.y + 21, 18, status_color if open_ else ui.GRAY, right=True)
        self.back.draw(screen, mouse)


def show_slides(game, stage):
    """説明スライドを もう一度 見て、今の 画面へ 戻る"""
    here = game.scene

    def back():
        game.scene = here

    game.scene = slides.SlideScene(game, stage, back, "戻る")


class LessonSelectScene:
    """試練の中から 1つ 選ぶ（職業・転職）"""

    def __init__(self, game, stage, trial_map):
        self.trial_map = trial_map
        self.game = game
        self.stage = stage
        self.back = make_button("戻る", (770, 575, 160, 46), "back")
        self.slide_button = make_button("説明スライド", (590, 575, 165, 46), "slides")

    def card_rect(self, i):
        count = len(self.stage.lessons)
        width = min(290, (916 - (count - 1) * 10) // count)
        left = 480 - (count * width + (count - 1) * 10) // 2
        return pygame.Rect(left + i * (width + 10), 90, width, 460)

    def click(self, pos):
        if self.back.hit(pos):
            self.game.scene = self.trial_map
            return
        if self.slide_button.hit(pos):
            show_slides(self.game, self.stage)
            return
        for i in range(len(self.stage.lessons)):
            if self.card_rect(i).collidepoint(pos):
                self.game.scene = CodingScene(self.game, self.stage.lessons[i], self)

    def update(self):
        pass

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 150)
        ui.text(screen, f"試練{self.stage.number}：{self.stage.title}【{self.stage.theme}】", 30, 24, 26, ui.YELLOW)
        ui.text(screen, self.stage.description, 30, 62, 15)
        for i in range(len(self.stage.lessons)):
            lesson = self.stage.lessons[i]
            rect = self.card_rect(i)
            hover = rect.collidepoint(mouse)
            ui.panel(screen, rect, 235, ui.YELLOW if hover else ui.GOLD)
            picture = ui.image(lesson.image, height=196)
            if picture.get_width() > rect.width - 16:
                picture = ui.image(lesson.image, width=rect.width - 16)
            screen.blit(picture, (rect.centerx - picture.get_width() // 2, rect.y + 200 - picture.get_height()))
            title = lesson.title if len(self.stage.lessons) > 3 else lesson.title
            ui.text(screen, title, rect.centerx, rect.y + 214, 20 if rect.width > 200 else 19, ui.YELLOW, center=True)
            ui.text(screen, lesson.class_line, rect.centerx, rect.y + 242, 15, (110, 220, 210), center=True)
            y = rect.y + 266
            for part in ui.wrap(lesson.description, 14, rect.width - 24):
                ui.text(screen, part, rect.x + 12, y, 14)
                y = y + 22
            x = rect.x + 12
            for icon_pair in lesson.icons[:3]:
                icon = ui.image(icon_pair[0], height=36)
                screen.blit(icon, (x, rect.bottom - 90))
                x = x + 44
            if lessons.is_passed(lesson.key):
                ui.text(screen, "合格ずみ", rect.centerx, rect.bottom - 34, 16, ui.GREEN, center=True)
            else:
                ui.text(screen, blanks.amount(lesson, lessons.draft_level(lesson)), rect.centerx, rect.bottom - 34, 15,
                        (150, 200, 255), center=True)
        self.slide_button.draw(screen, mouse)
        self.back.draw(screen, mouse)


# ----------------------------------------------
# コーディング
# ----------------------------------------------
class ClassViewer:
    """ヒントと、親クラス・見本クラスのコードを タブで切り替えて見る画面"""

    def __init__(self, tabs):
        self.tabs = tabs
        self.tab = 0
        self.tops = [0] * len(self.tabs)
        self.content = pygame.Rect(36, 96, 888, 470)
        self.line_height = 20
        self.buttons = [
            make_button("▲", (36, 578, 60, 40), "up"),
            make_button("▼", (102, 578, 60, 40), "down"),
            make_button("閉じる（Esc）", (744, 578, 180, 40), "close"),
        ]

    def open(self, name):
        for i in range(len(self.tabs)):
            if self.tabs[i][0] == name:
                self.tab = i

    def tab_rect(self, i):
        return pygame.Rect(30 + i * 111, 18, 106, 34)

    def rows(self):
        return self.content.height // self.line_height

    def scroll(self, amount):
        lines = self.tabs[self.tab][1]
        most = max(0, len(lines) - self.rows())
        self.tops[self.tab] = max(0, min(most, self.tops[self.tab] + amount))

    def handle_event(self, event):
        """閉じるときは True を返す"""
        if event.type == pygame.MOUSEWHEEL:
            self.scroll(-event.y * 3)
        elif event.type == pygame.KEYDOWN:
            if event.key in [pygame.K_ESCAPE, pygame.K_F1]:
                return True
            if event.key == pygame.K_UP:
                self.scroll(-1)
            elif event.key == pygame.K_DOWN:
                self.scroll(1)
            elif event.key == pygame.K_PAGEUP:
                self.scroll(-self.rows())
            elif event.key == pygame.K_PAGEDOWN:
                self.scroll(self.rows())
            elif event.key == pygame.K_LEFT:
                self.tab = (self.tab - 1) % len(self.tabs)
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_TAB:
                self.tab = (self.tab + 1) % len(self.tabs)
        return False

    def click(self, pos):
        """閉じるときは True を返す"""
        for i in range(len(self.tabs)):
            if self.tab_rect(i).collidepoint(pos):
                self.tab = i
        for button in self.buttons:
            if button.hit(pos):
                if button.action == "close":
                    return True
                if button.action == "up":
                    self.scroll(-self.rows() // 2)
                if button.action == "down":
                    self.scroll(self.rows() // 2)
        return False

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        ui.dim(screen, 180)
        ui.panel(screen, (20, 8, 920, 624), 250)
        for i in range(len(self.tabs)):
            rect = self.tab_rect(i)
            chosen = i == self.tab
            color = (60, 70, 110) if chosen else (28, 32, 50)
            if rect.collidepoint(mouse) and not chosen:
                color = (42, 48, 76)
            pygame.draw.rect(screen, color, rect, border_radius=6)
            pygame.draw.rect(screen, ui.YELLOW if chosen else (90, 90, 110), rect, 2, border_radius=6)
            ui.text(screen, self.tabs[i][0], rect.centerx, rect.centery, 14,
                    ui.YELLOW if chosen else ui.WHITE, center=True)
        name, lines, start, note = self.tabs[self.tab]
        ui.text(screen, note, 36, 64, 15, (110, 220, 210))
        pygame.draw.rect(screen, (16, 20, 32), self.content.inflate(8, 8), border_radius=6)
        clip = screen.get_clip()
        screen.set_clip(self.content)
        font = code_font(15)
        top = self.tops[self.tab]
        for i in range(self.rows()):
            row = top + i
            if row >= len(lines):
                break
            y = self.content.y + i * self.line_height
            line = lines[row]
            if start is not None:
                number = font.render(str(start + row).rjust(3), True, (100, 106, 130))
                screen.blit(number, (self.content.x, y + 1))
                draw_code_line(screen, line, self.content.x + 40, y + 1, 15)
            elif line.startswith("【"):
                screen.blit(font.render(line, True, ui.YELLOW), (self.content.x + 4, y + 1))
            else:
                screen.blit(font.render(line, True, ui.WHITE), (self.content.x + 4, y + 1))
        screen.set_clip(clip)
        # スクロールバー
        if len(lines) > self.rows():
            height = self.content.height * self.rows() // len(lines)
            y = self.content.y + (self.content.height - height) * top // (len(lines) - self.rows())
            pygame.draw.rect(screen, (110, 116, 150), (self.content.right - 6, y, 5, height), border_radius=2)
            ui.text(screen, f"{top + 1}〜{min(len(lines), top + self.rows())} / {len(lines)}行", 176, 580, 13, ui.GRAY)
        ui.text(screen, "ホイール・↑↓で スクロール　←→で タブ切り替え", 176, 600, 13, ui.GRAY)
        for button in self.buttons:
            button.draw(screen, mouse)


class CodingScene:
    def __init__(self, game, lesson, back_scene):
        self.game = game
        self.lesson = lesson
        self.back_scene = back_scene
        self.level = lessons.draft_level(lesson)   # 自分で 書く量（blanks.py）
        self.writing = None                        # 最後に 書きはじめた 穴の 番号
        self.editor = TextEditor((10, 58, 610, 410), lessons.load_draft(lesson))
        self.result = None
        self.viewer = None
        self.reference = self.make_reference()   # 開くたびに 前に見ていたタブ・場所から
        self.parent_link = pygame.Rect(0, 0, 0, 0)
        self.popup = None
        self.buttons = [
            make_button("▶ チェック（F5）", (10, 8, 190, 42), "check"),
            make_button("ヒント", (208, 8, 90, 42), "hint"),
            make_button("クラスを見る（F1）", (306, 8, 180, 42), "classes"),
            make_button("リセット", (494, 8, 100, 42), "reset"),
            make_button("説明スライド", (602, 8, 150, 42), "slides"),
            make_button("戻る", (830, 8, 120, 42), "back"),
        ]
        self.action_button = None
        self.icon_rects = []
        pygame.key.start_text_input()

    def make_reference(self):
        tabs = self.lesson.reference_tabs()
        tabs[0][1] = blanks.hint_lines(self.lesson, self.level, tabs[0][1])
        return ClassViewer(tabs)

    def save_editor(self):
        lessons.save_draft(self.lesson, self.level, self.editor.text())

    def leave(self, scene):
        self.save_editor()
        self.game.scene = scene

    def run_check(self):
        source = self.editor.text()
        lessons.save_draft(self.lesson, self.level, source)
        holes = self.editor.holes()
        if len(holes) > 0:
            # 穴が 残っているうちは、中身の チェックを しない
            self.result = job_lab.CheckResult()
            row, left, right, number = holes[0]
            name = "＿＿＿" if number is None else f"穴 {number}"
            self.result.ng(f"{row + 1}行目：{name} が まだ 埋まっていません（残り {len(holes)}つ）", row + 1)
            self.result.ng(blanks.hint(self.lesson, self.level, number), row + 1)
            self.editor.go_to_hole(holes[0])
            self.editor.error_line = None
            self.make_action_button()
            return
        self.result = self.lesson.check(source)
        self.editor.error_line = self.result.line
        if self.result.passed:
            lessons.mark_passed(self.lesson.key)
            save_data.remember_source(self.result.job_class, self.lesson.key, source)
            self.lesson.after_pass(self.game, self.result)
        if self.result.line is not None and self.result.line <= len(self.editor.lines):
            # 間違っている行へ カーソルを動かして 見えるようにする
            self.editor.row = self.result.line - 1
            self.editor.col = len(self.editor.lines[self.editor.row])
            self.editor.keep_visible()
        self.make_action_button()

    def make_action_button(self):
        self.action_button = None
        if self.result is not None and self.result.passed:
            label = self.lesson.action_label(self.game, self.result)
            if label is not None:
                self.action_button = make_button(label, (730, 568, 200, 50), "act")

    def handle_event(self, event):
        if self.viewer is not None:
            if self.viewer.handle_event(event):
                self.viewer = None
            return
        if self.popup is not None:
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F5:
            self.run_check()
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F1:
            self.viewer = self.reference
            return
        self.remember_hole()
        self.editor.handle_event(event)
        self.show_hole_hint()

    def remember_hole(self):
        """いま のっている 穴を 覚える（書きはじめて 穴が 消えても 説明を 出すため）"""
        here = self.editor.hole_here()
        if here is not None:
            self.writing = here[3]

    def show_hole_hint(self):
        """穴が 残っているあいだは、前の チェックの結果を 消して 穴の説明を 出す"""
        if len(self.editor.holes()) > 0:
            self.result = None
            self.make_action_button()

    def click(self, pos):
        if self.viewer is not None:
            if self.viewer.click(pos):
                self.viewer = None
            return
        if self.popup is not None:
            number = self.popup.click(pos)
            if number == 0:
                self.level = lessons.start_level(self.lesson)
                self.reference = self.make_reference()
                self.restart(blanks.guided(self.lesson, self.level))
            elif number == 1:
                self.restart(self.lesson.template())
            if number is not None:
                self.popup = None
            return
        for button in self.buttons:
            if button.hit(pos):
                self.press(button.action)
                return
        if self.parent_link.collidepoint(pos):
            self.reference.open(self.lesson.parent_tab)
            self.viewer = self.reference
            return
        if self.action_button is not None and self.action_button.hit(pos):
            self.lesson.act(self.game, self, self.result)
            self.make_action_button()
            return
        for pair in self.icon_rects:
            if pair[1].collidepoint(pos):
                self.remember_hole()
                self.editor.insert('"' + pair[0] + '"')
                self.show_hole_hint()
                return
        self.editor.click(pos)
        if self.editor.hole_here() is not None:
            self.show_hole_hint()

    def press(self, action):
        if action == "check":
            self.run_check()
        elif action == "hint":
            self.reference.open("ヒント")
            self.viewer = self.reference
        elif action == "classes":
            if self.reference.tab == 0:
                self.reference.open("受け継ぐもの")
            self.viewer = self.reference
        elif action == "reset":
            choices = ["穴うめから 始める", "全部 自分で 書く"]
            if blanks.written_alone(self.lesson, lessons.start_level(self.lesson)):
                choices = ["最初から 書き直す"]
            self.popup = Chooser("今のコードを 消して 書き直す？", choices, None, None)
        elif action == "slides":
            self.save_editor()
            for stage in lessons.STAGES:
                if self.lesson in stage.lessons:
                    show_slides(self.game, stage)
        elif action == "back":
            self.leave(self.back_scene)

    def restart(self, text):
        self.editor.set_text(text)
        self.writing = None
        self.result = None
        self.action_button = None

    def draw_hole_hint(self, screen):
        """いま カーソルが ある 穴の 説明"""
        holes = self.editor.holes()
        here = self.editor.hole_here()
        numbers = [hole[3] for hole in holes]
        if here is None and self.writing is not None and self.writing not in numbers:
            # 何行も 書く 穴は、書いている 途中も 説明を 出しておく
            self.draw_hole_text(screen, f"穴 {self.writing} を 書いているところ（残り {len(holes)}つ）", self.writing,
                                "Enter … 次の行　書けたら、次の穴を クリック")
            return
        if here is None:
            ui.text(screen, f"残りの穴は {len(holes)}つ。Tab キーか クリックで 穴へ 行こう。", 26, 490, 17, ui.YELLOW)
            return
        title = "ここを 埋めよう" if here[3] is None else f"穴 {here[3]}"
        self.draw_hole_text(screen, f"{title}（残り {len(holes)}つ）", here[3],
                            "そのまま 文字を 打つと 入ります。Tab … 次の穴　F5 … チェック")

    def draw_hole_text(self, screen, title, number, guide):
        ui.text(screen, title, 26, 488, 20, ui.YELLOW)
        y = 520
        for part in ui.wrap(blanks.hint(self.lesson, self.level, number), 18, 900):
            ui.text(screen, part, 26, y, 18)
            y = y + 26
        ui.text(screen, guide, 26, 602, 14, ui.GRAY)

    def update(self):
        pass

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        lesson = self.lesson
        screen.fill(ui.DARK)
        for button in self.buttons:
            button.draw(screen, mouse)
        self.editor.draw(screen)

        # 右：説明とアイコン
        ui.panel(screen, (630, 58, 320, 410), 235)
        picture = ui.image(lesson.image, height=150)
        if picture.get_width() > 134:
            picture = ui.image(lesson.image, width=134)
        screen.blit(picture, (710 - picture.get_width() // 2, 200 - picture.get_height()))
        ui.text(screen, lesson.title, 790, 74, fit_size(lesson.title, 22, 150), ui.YELLOW)
        ui.text(screen, lesson.class_line, 790, 104, fit_size(lesson.class_line, 14, 150), (110, 220, 210))
        y = 128
        for line in lesson.info_lines():
            ui.text(screen, line, 790, y, fit_size(line, 14, 150))
            y = y + 20
        # 親クラスへのリンク
        link = ui.text(screen, "▶ 親クラスを見る" if lesson.key != "ultimate" else "▶ 使うクラスを見る", 790, 172, 14, ui.YELLOW)
        self.parent_link = link.inflate(8, 8)
        if self.parent_link.collidepoint(mouse):
            pygame.draw.line(screen, ui.YELLOW, link.bottomleft, link.bottomright)
        y = 204
        for part in ui.wrap(lesson.description, 14, 290):
            ui.text(screen, part, 645, y, 14)
            y = y + 20
        self.icon_rects = []
        if len(lesson.icons) > 0:
            ui.text(screen, "画像（クリックで入力）", 645, y + 4, 14, ui.GRAY)
            y = y + 26
            row_height = 42 if len(lesson.icons) <= 6 else 38
            for i in range(len(lesson.icons)):
                name = lesson.icons[i][0]
                label = lesson.icons[i][1]
                rect = pygame.Rect(645 + (i % 2) * 150, y + (i // 2) * row_height, 145, row_height - 4)
                if rect.bottom > 466:
                    break
                if rect.collidepoint(mouse):
                    pygame.draw.rect(screen, (50, 60, 95), rect, border_radius=6)
                icon = ui.image(name, height=row_height - 8)
                if icon.get_width() > 44:
                    icon = ui.image(name, width=44)
                screen.blit(icon, (rect.x + 2, rect.y + 2))
                ui.text(screen, label, rect.x + 50, rect.y + 8, 14)
                self.icon_rects.append([name, rect])

        # 下：チェックの結果
        ui.panel(screen, (10, 476, 940, 156), 235)
        if self.result is None and len(self.editor.holes()) > 0:
            self.draw_hole_hint(screen)
        elif self.result is None and self.writing is not None:
            self.draw_hole_text(screen, f"穴 {self.writing} を 書いているところ（最後の穴）", self.writing,
                                "書けたら「▶ チェック」（F5）を 押そう")
        elif self.result is None:
            ui.text(screen, "書けたら「▶ チェック」を押そう。正しく書けていれば 合格です！", 26, 490, 16)
            ui.text(screen, "（書いたコードは my_jobs フォルダに 自動で保存されます）", 26, 516, 14, ui.GRAY)
        else:
            width = 680 if self.result.passed else 900
            rows = []
            for item in self.result.items:
                color = ui.GREEN if item[0] == "ok" else ui.RED
                mark = "✔ " if item[0] == "ok" else "✖ "
                for part in ui.wrap(mark + item[1], 15, width):
                    rows.append([part, color])
            y = 486
            for row in rows[-6:]:
                ui.text(screen, row[0], 26, y, 15, row[1])
                y = y + 22
            if self.result.passed:
                ui.text(screen, "合格！", 830, 508, 32, ui.YELLOW, center=True)
                ui.text(screen, lesson.pass_note(self.game), 830, 544, 14, center=True)
        if self.action_button is not None:
            self.action_button.draw(screen, mouse)
        if self.popup is not None:
            self.popup.draw(screen, mouse)
        if self.viewer is not None:
            self.viewer.draw(screen)


# ----------------------------------------------
# 名前を決めて 仲間にする
# ----------------------------------------------
class NameScene:
    def __init__(self, game, job, job_class):
        self.game = game
        self.job = job
        self.job_class = job_class
        self.name = job.default_name
        self.composing = ""
        self.note = ""
        self.frame = 0
        self.buttons = [
            make_button("決定", (380, 470, 200, 50), "ok"),
        ]
        pygame.key.start_text_input()

    def handle_event(self, event):
        if event.type == pygame.TEXTINPUT:
            self.composing = ""
            if len(self.name) + len(event.text) <= 8:
                self.name = self.name + event.text
        elif event.type == pygame.TEXTEDITING:
            self.composing = event.text
        elif event.type == pygame.KEYDOWN and self.composing == "":
            if event.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif event.key == pygame.K_RETURN:
                self.decide()

    def decide(self):
        name = self.name.strip()
        if name == "":
            self.note = "名前を 入れてね"
            return
        leader = self.game.party.members[0]
        member = job_lab.create_member(self.job, self.job_class, name, leader)
        self.game.roster.append(member)
        say(f"{member.name}（{member.job_name()}）が 仲間に くわわった！")
        if len(self.game.party.members) < MAX_PARTY:
            self.game.party.members.append(member)
            say(f"{member.name}は パーティーに 入った。")
        else:
            say("パーティーが いっぱいなので、ギルドで まっています。")
        self.game.scene = GuildScene(self.game)

    def click(self, pos):
        for button in self.buttons:
            if button.hit(pos):
                self.decide()

    def update(self):
        self.frame = self.frame + 1

    def draw(self, screen):
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 140)
        ui.panel(screen, (230, 40, 500, 500), 240, ui.YELLOW)
        ui.text(screen, "合格！ 新しい仲間が くわわります", 480, 76, 22, ui.YELLOW, center=True)
        picture = ui.image(self.job.image, height=230)
        screen.blit(picture, (480 - picture.get_width() // 2, 100))
        mini = self.job.image[:-4] + "_idle.png"
        if ui.has_image(mini):
            sprite = ui.image_scaled(mini, 0.8)
            screen.blit(sprite, (650 - sprite.get_width() // 2, 330 - sprite.get_height()))
        ui.text(screen, f"{self.job.job_name}の 名前は？（8文字まで）", 480, 354, 17, center=True)
        box = pygame.Rect(330, 384, 300, 50)
        pygame.draw.rect(screen, (16, 20, 32), box, border_radius=6)
        pygame.draw.rect(screen, ui.GOLD, box, 2, border_radius=6)
        shown = ui.text(screen, self.name, box.x + 14, box.y + 10, 24)
        x = shown.right
        if self.composing != "":
            part = ui.text(screen, self.composing, x, box.y + 10, 24, ui.YELLOW)
            pygame.draw.line(screen, ui.YELLOW, (x, part.bottom), (part.right, part.bottom))
            x = part.right
        if self.frame // 30 % 2 == 0:
            pygame.draw.line(screen, ui.WHITE, (x + 2, box.y + 10), (x + 2, box.bottom - 10), 2)
        pygame.key.set_text_input_rect(pygame.Rect(x, box.y, 2, box.height))
        ui.text(screen, self.note, 480, 446, 15, ui.RED, center=True)
        for button in self.buttons:
            button.draw(screen, pygame.mouse.get_pos())


# ----------------------------------------------
# 仲間と 別れる
# ----------------------------------------------
def job_for_member(member):
    """ギルドで作った仲間なら その職業、はじめからの仲間なら None"""
    for job in job_lab.JOBS:
        if job.image == member.image:
            return job
    return None


class FarewellScene:
    def __init__(self, game):
        self.game = game
        self.chosen = None   # 別れるか 確認中の仲間
        self.note = "ギルドで作った仲間を クリック"
        self.back = make_button("戻る", (750, 570, 170, 48), "back")
        self.confirm_buttons = [
            make_button("別れる", (250, 400, 140, 46), "leave"),
            make_button("別れて コードも消す", (400, 400, 220, 46), "leave_code"),
            make_button("やめる", (630, 400, 100, 46), "cancel"),
        ]

    def card_rect(self, i):
        return roster_rect(i, len(self.game.roster))

    def click(self, pos):
        if self.chosen is not None:
            for button in self.confirm_buttons:
                if button.hit(pos):
                    if button.action != "cancel":
                        self.farewell(self.chosen, button.action == "leave_code")
                    self.chosen = None
            return
        if self.back.hit(pos):
            self.game.scene = GuildScene(self.game)
            return
        for i in range(len(self.game.roster)):
            if self.card_rect(i).collidepoint(pos):
                member = self.game.roster[i]
                if job_for_member(member) is None:
                    self.note = f"{member.name}は はじめからの仲間なので、別れられません"
                else:
                    self.chosen = member

    def farewell(self, member, delete_code):
        job = job_for_member(member)
        self.game.roster.remove(member)
        if member in self.game.party.members:
            self.game.party.members.remove(member)
        if len(self.game.party.members) == 0:
            self.game.party.members.append(self.game.roster[0])
        say(f"{member.name}（{job.job_name}）は 仲間から 離れた。")
        if delete_code and os.path.exists(job_lab.draft_path(job)):
            os.remove(job_lab.draft_path(job))
            say(f"{job.job_name}のコード（my_jobs/{job.key}.py）も 消した。")
        self.note = f"{member.name}と 別れました"

    def update(self):
        pass

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        screen.blit(ui.background("bg_village.jpg"), (0, 0))
        ui.dim(screen, 150)
        ui.text(screen, "仲間と 別れる", 40, 30, 26, ui.YELLOW)
        ui.text(screen, self.note, 920, 40, 16, right=True)
        for i in range(len(self.game.roster)):
            member = self.game.roster[i]
            rect = self.card_rect(i)
            made = job_for_member(member) is not None
            ui.panel(screen, rect, 235, ui.GOLD if made else (70, 70, 85))
            draw_roster_face(screen, member, rect, 255 if made else 110)
            ui.text(screen, member.name, rect.centerx, rect.bottom - 34, 18, center=True)
            if made:
                ui.text(screen, f"{member.job_name()}  Lv{member.level}", rect.centerx, rect.bottom - 13, 14, ui.GRAY, center=True)
                if rect.collidepoint(mouse) and self.chosen is None:
                    pygame.draw.rect(screen, ui.RED, rect, 3, border_radius=10)
            else:
                ui.text(screen, "はじめからの仲間", rect.centerx, rect.bottom - 13, 14, ui.GRAY, center=True)
        self.back.draw(screen, mouse)
        if self.chosen is not None:
            ui.dim(screen, 140)
            ui.panel(screen, (230, 180, 520, 290), 248, ui.YELLOW)
            face = face_image(self.chosen, 110, 100)
            screen.blit(face, (480 - face.get_width() // 2, 196))
            ui.text(screen, f"{self.chosen.name}と 別れますか？", 480, 330, 20, ui.YELLOW, center=True)
            job = job_for_member(self.chosen)
            ui.text(screen, f"コード（my_jobs/{job.key}.py）を残せば、また チェックするだけで 作れます", 480, 364, 13, ui.GRAY, center=True)
            for button in self.confirm_buttons:
                button.draw(screen, mouse)
        ui.draw_messages(screen, messages.recent(2), (40, 554, 690, 70), 15)
