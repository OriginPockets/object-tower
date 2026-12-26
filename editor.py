# ==============================================
# editor.py  ゲームの中で使うコードエディタ（先生用）
#   ・文字入力（日本語入力OK）・字下げの自動入力・色分け・行番号
#   ・Ctrl+V で貼りつけ、Ctrl+C で今の行をコピー
#   ・Ctrl+A で全部えらぶ（そのまま 貼りつけると 全部 入れ替わる。Ctrl+C なら 全部 コピー）
#   ・穴埋め：＿1＿ の上で 文字を打つと 穴と 入れ替わる。Tab で 次の穴へ
# ==============================================
import os
import re

import pygame

import blanks
import ui

CODE_FONTS = [os.path.join(ui.ASSET_DIR, "fonts", "code.ttf"), "C:/Windows/Fonts/msgothic.ttc", "C:/Windows/Fonts/BIZ-UDGothicR.ttc"]
KEYWORDS = ["class", "def", "return", "if", "elif", "else", "for", "in", "while", "and", "or",
            "not", "True", "False", "None", "pass", "self", "break", "continue", "from", "import"]
TOKEN = re.compile(r'(#.*$)|("[^"]*"?|\'[^\']*\'?)|([A-Za-z_][A-Za-z_0-9]*)|(\d+(?:\.\d+)?)|(@[A-Za-z_][A-Za-z_0-9.]*)|(.)')

_code_fonts = {}


def code_font(size):
    """等幅（文字の幅が同じ）フォント"""
    if size not in _code_fonts:
        path = None
        for candidate in CODE_FONTS:
            if os.path.exists(candidate):
                path = candidate
                break
        if path is None:
            _code_fonts[size] = pygame.font.SysFont("msgothic,consolas,monospace", size)
        else:
            _code_fonts[size] = pygame.font.Font(path, size)
    return _code_fonts[size]


def paste_text():
    """クリップボードの文字（取れなければ空）"""
    try:
        import tkinter
        root = tkinter.Tk()
        root.withdraw()
        text = root.clipboard_get()
        root.destroy()
        return text
    except Exception:
        return ""


def copy_text(text):
    """クリップボードに文字を入れる"""
    try:
        import tkinter
        root = tkinter.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()
    except Exception:
        pass


def draw_code_line(screen, line, x, y, size):
    """1行のコードを 色分けして描く"""
    font = code_font(size)
    for match in TOKEN.finditer(line):
        word = match.group(0)
        color = (220, 222, 230)
        if match.group(1):
            color = (110, 190, 120)   # コメント
        elif match.group(2):
            color = (235, 170, 110)   # 文字列
        elif match.group(3) and word in KEYWORDS:
            color = (120, 170, 255)   # キーワード
        elif match.group(3) and word[0].isupper():
            color = (110, 220, 210)   # クラス名
        elif match.group(4):
            color = (200, 160, 240)   # 数
        elif match.group(5):
            color = (240, 215, 110)   # デコレーター
        surface = font.render(word, True, color)
        screen.blit(surface, (x, y))
        x = x + surface.get_width()


# 押すと「全部えらぶ」が 終わる キー
MOVE_KEYS = [pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP,
             pygame.K_DOWN, pygame.K_HOME, pygame.K_END, pygame.K_PAGEUP, pygame.K_PAGEDOWN]


class TextEditor:
    def __init__(self, rect, text):
        self.rect = pygame.Rect(rect)
        self.lines = text.replace("\r\n", "\n").replace("\t", "    ").split("\n")
        self.row = len(self.lines) - 1
        self.col = len(self.lines[self.row])
        self.top = 0               # 一番上に表示している行
        self.left = 0              # 横に スクロールしている 幅（ピクセル）
        self.size = 16
        self.line_height = 21
        self.composing = ""        # 日本語入力の変換中の文字
        self.error_line = None     # 赤くする行（1 から）
        self.frame = 0
        self.changed = False
        self.all_selected = False  # Ctrl+A で 全部 えらんでいるか
        self.goto_end()

    # ---------- 文字の出し入れ ----------
    def text(self):
        return "\n".join(self.lines)

    def set_text(self, text):
        self.lines = text.replace("\r\n", "\n").replace("\t", "    ").split("\n")
        self.all_selected = False
        self.row = 0
        self.col = 0
        self.top = 0
        self.error_line = None
        self.goto_end()

    def goto_end(self):
        """最初の穴か、最後の「pass」の行など、書き始める場所にカーソルを置く"""
        holes = self.holes()
        if len(holes) > 0:
            self.go_to_hole(holes[0])
            return
        self.row = len(self.lines) - 1
        while self.row > 0 and self.lines[self.row].strip() == "":
            self.row = self.row - 1
        self.col = len(self.lines[self.row])
        self.keep_visible()

    # ---------- 穴埋め ----------
    def holes(self):
        return blanks.find_holes(self.lines)

    def hole_here(self):
        """カーソルが のっている 穴（なければ None）"""
        for hole in self.holes():
            if hole[0] == self.row and hole[1] <= self.col <= hole[2]:
                return hole
        return None

    def go_to_hole(self, hole):
        self.row = hole[0]
        self.col = hole[1]
        self.keep_visible()
        # 穴の 前後の行も 見えるように する
        self.top = max(0, min(self.top, self.row - 4))
        if self.row + 4 >= self.top + self.visible_rows():
            self.top = min(max(0, len(self.lines) - self.visible_rows()), self.row + 5 - self.visible_rows())

    def next_hole(self):
        """次の 穴へ（最後まで行ったら 最初の穴へ）。穴が なければ False"""
        holes = self.holes()
        if len(holes) == 0:
            return False
        here = self.hole_here()
        for hole in holes:
            if hole != here and (hole[0], hole[1]) > (self.row, self.col):
                self.go_to_hole(hole)
                return True
        self.go_to_hole(holes[0])
        return True

    def clear_hole(self):
        """カーソルの のっている 穴を 消す。消したら True"""
        hole = self.hole_here()
        if hole is None:
            return False
        line = self.lines[self.row]
        self.lines[self.row] = line[:hole[1]] + line[hole[2]:]
        self.col = hole[1]
        self.changed = True
        self.error_line = None
        return True

    def clear_all(self):
        """全部 えらんでいたら 消す。消したら True"""
        if not self.all_selected:
            return False
        self.all_selected = False
        self.lines = [""]
        self.row = 0
        self.col = 0
        self.top = 0
        self.changed = True
        self.error_line = None
        return True

    def visible_rows(self):
        return (self.rect.height - 12) // self.line_height

    def keep_visible(self):
        if self.row < self.top:
            self.top = self.row
        if self.row >= self.top + self.visible_rows():
            self.top = self.row - self.visible_rows() + 1

    def insert(self, text):
        if text == "":
            return
        self.clear_all()
        self.clear_hole()
        text = text.replace("\r\n", "\n").replace("\t", "    ")
        line = self.lines[self.row]
        before = line[:self.col]
        after = line[self.col:]
        parts = text.split("\n")
        if len(parts) == 1:
            self.lines[self.row] = before + text + after
            self.col = self.col + len(text)
        else:
            self.lines[self.row] = before + parts[0]
            new_lines = parts[1:]
            self.col = len(new_lines[-1])
            new_lines[-1] = new_lines[-1] + after
            for i in range(len(new_lines)):
                self.lines.insert(self.row + 1 + i, new_lines[i])
            self.row = self.row + len(new_lines)
        self.changed = True
        self.error_line = None
        self.keep_visible()

    def newline(self):
        if self.hole_here() is not None:
            self.next_hole()   # 穴の上では 改行しない
            return
        line = self.lines[self.row]
        indent = len(line) - len(line.lstrip(" "))
        if line[:self.col].rstrip().endswith(":"):
            indent = indent + 4
        self.insert("\n" + " " * indent)

    def backspace(self):
        if self.clear_all() or self.clear_hole():
            return
        if self.col > 0:
            line = self.lines[self.row]
            head = line[:self.col]
            # 字下げのところでは スペース4つ ずつ消す
            if head.strip() == "" and self.col % 4 == 0:
                remove = 4
            else:
                remove = 1
            self.lines[self.row] = line[:self.col - remove] + line[self.col:]
            self.col = self.col - remove
        elif self.row > 0:
            self.col = len(self.lines[self.row - 1])
            self.lines[self.row - 1] = self.lines[self.row - 1] + self.lines[self.row]
            del self.lines[self.row]
            self.row = self.row - 1
        self.changed = True
        self.error_line = None
        self.keep_visible()

    def delete(self):
        if self.clear_all() or self.clear_hole():
            return
        line = self.lines[self.row]
        if self.col < len(line):
            self.lines[self.row] = line[:self.col] + line[self.col + 1:]
        elif self.row < len(self.lines) - 1:
            self.lines[self.row] = line + self.lines[self.row + 1]
            del self.lines[self.row + 1]
        self.changed = True
        self.error_line = None

    def move(self, d_row, d_col):
        if d_col != 0:
            self.col = self.col + d_col
            if self.col < 0 and self.row > 0:
                self.row = self.row - 1
                self.col = len(self.lines[self.row])
            elif self.col > len(self.lines[self.row]) and self.row < len(self.lines) - 1:
                self.row = self.row + 1
                self.col = 0
        self.row = max(0, min(len(self.lines) - 1, self.row + d_row))
        self.col = max(0, min(len(self.lines[self.row]), self.col))
        self.keep_visible()

    # ---------- 入力 ----------
    def handle_event(self, event):
        if event.type == pygame.TEXTINPUT:
            self.composing = ""
            self.insert(event.text)
        elif event.type == pygame.TEXTEDITING:
            self.composing = event.text
        elif event.type == pygame.MOUSEWHEEL:
            self.top = max(0, min(len(self.lines) - 1, self.top - event.y * 3))
        elif event.type == pygame.KEYDOWN:
            ctrl = event.mod & pygame.KMOD_CTRL
            if self.composing != "":
                return  # 日本語の変換中は、キーをエディタで使わない
            if ctrl and event.key == pygame.K_a:
                self.all_selected = True
                return
            if self.all_selected and ctrl and event.key == pygame.K_c:
                copy_text(self.text())
                return
            if event.key in MOVE_KEYS:
                self.all_selected = False
            if event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                self.newline()
            elif event.key == pygame.K_BACKSPACE:
                self.backspace()
            elif event.key == pygame.K_DELETE:
                self.delete()
            elif event.key == pygame.K_TAB:
                # 何も 書いていない行では 字下げ。それ以外は 次の 穴へ
                blank = self.lines[self.row].strip() == ""
                if blank or not self.next_hole():
                    self.insert(" " * (4 - self.col % 4))
            elif event.key == pygame.K_LEFT:
                self.move(0, -1)
            elif event.key == pygame.K_RIGHT:
                self.move(0, 1)
            elif event.key == pygame.K_UP:
                self.move(-1, 0)
            elif event.key == pygame.K_DOWN:
                self.move(1, 0)
            elif event.key == pygame.K_HOME:
                self.col = 0
            elif event.key == pygame.K_END:
                self.col = len(self.lines[self.row])
            elif event.key == pygame.K_PAGEUP:
                self.move(-self.visible_rows(), 0)
            elif event.key == pygame.K_PAGEDOWN:
                self.move(self.visible_rows(), 0)
            elif ctrl and event.key == pygame.K_v:
                self.insert(paste_text())
            elif ctrl and event.key == pygame.K_c:
                copy_text(self.lines[self.row])

    def click(self, pos):
        """クリックした場所にカーソルを置く"""
        if not self.rect.collidepoint(pos):
            return
        self.all_selected = False
        font = code_font(self.size)
        row = self.top + (pos[1] - self.rect.y - 6) // self.line_height
        self.row = max(0, min(len(self.lines) - 1, row))
        x = pos[0] - self.text_left()
        line = self.lines[self.row]
        col = 0
        while col < len(line) and font.size(line[:col + 1])[0] - font.size(line[col])[0] // 2 < x:
            col = col + 1
        self.col = col

    # ---------- 描画 ----------
    def text_left(self):
        return self.rect.x + 46 - self.left

    def keep_cursor_visible_x(self):
        """カーソルが 右はしから 出ないように 横に スクロールする"""
        font = code_font(self.size)
        cursor = font.size(self.lines[self.row][:self.col])[0]
        width = self.rect.width - 46 - 16
        if cursor - self.left > width:
            self.left = cursor - width + 80
        if cursor - self.left < 0:
            self.left = max(0, cursor - 80)

    def draw_line(self, screen, line, x, y):
        draw_code_line(screen, line, x, y, self.size)

    def draw(self, screen):
        self.frame = self.frame + 1
        self.keep_cursor_visible_x()
        font = code_font(self.size)
        pygame.draw.rect(screen, (16, 20, 32), self.rect, border_radius=6)
        pygame.draw.rect(screen, ui.GOLD, self.rect, 2, border_radius=6)
        clip = screen.get_clip()
        screen.set_clip(self.rect.inflate(-4, -4))
        for i in range(self.visible_rows()):
            row = self.top + i
            if row >= len(self.lines):
                break
            y = self.rect.y + 6 + i * self.line_height
            if self.all_selected:
                pygame.draw.rect(screen, (48, 78, 130), (self.rect.x + 44, y - 1, self.rect.width - 46, self.line_height))
            elif self.error_line == row + 1:
                pygame.draw.rect(screen, (110, 30, 40), (self.rect.x + 2, y - 1, self.rect.width - 4, self.line_height))
            elif row == self.row:
                pygame.draw.rect(screen, (30, 36, 56), (self.rect.x + 2, y - 1, self.rect.width - 4, self.line_height))
            number = font.render(str(row + 1).rjust(3), True, (100, 106, 130))
            screen.blit(number, (self.rect.x + 6, y + 1))
            # コードは 行番号より右だけに 描く（横スクロールしても 重ならないように）
            text_area = pygame.Rect(self.rect.x + 44, self.rect.y + 2, self.rect.width - 46, self.rect.height - 4)
            screen.set_clip(text_area)
            self.draw_line(screen, self.lines[row], self.text_left(), y + 1)
            here = self.hole_here()
            for hole in blanks.find_holes([self.lines[row]]):
                # 穴は 黄色い わくで 目立たせる（今の穴は ぬりつぶす）
                left = self.text_left() + font.size(self.lines[row][:hole[1]])[0]
                label = self.lines[row][hole[1]:hole[2]]
                box = pygame.Rect(left, y, font.size(label)[0], self.line_height - 2)
                active = here is not None and row == here[0] and hole[1] == here[1]
                pygame.draw.rect(screen, ui.YELLOW if active else (74, 66, 30), box, border_radius=4)
                pygame.draw.rect(screen, ui.YELLOW, box, 1, border_radius=4)
                number = "?" if hole[3] is None else str(hole[3])
                mark = font.render(number, True, ui.DARK if active else ui.YELLOW)
                screen.blit(mark, (box.centerx - mark.get_width() // 2, y + 1))
            if row == self.row:
                cursor_x = self.text_left() + font.size(self.lines[row][:self.col])[0]
                if self.composing != "":
                    surface = font.render(self.composing, True, ui.YELLOW)
                    pygame.draw.rect(screen, (40, 40, 70), (cursor_x, y, surface.get_width(), self.line_height - 2))
                    screen.blit(surface, (cursor_x, y + 1))
                    pygame.draw.line(screen, ui.YELLOW, (cursor_x, y + self.line_height - 3), (cursor_x + surface.get_width(), y + self.line_height - 3))
                    cursor_x = cursor_x + surface.get_width()
                if self.frame // 30 % 2 == 0:
                    pygame.draw.line(screen, ui.WHITE, (cursor_x, y), (cursor_x, y + self.line_height - 3), 2)
                # 日本語入力の候補ウィンドウを カーソルの近くに出す
                pygame.key.set_text_input_rect(pygame.Rect(cursor_x, y, 2, self.line_height))
            screen.set_clip(self.rect.inflate(-4, -4))
        screen.set_clip(clip)
        # スクロールバー
        if len(self.lines) > self.visible_rows():
            height = self.rect.height * self.visible_rows() // len(self.lines)
            y = self.rect.y + (self.rect.height - height) * self.top // max(1, len(self.lines) - self.visible_rows())
            pygame.draw.rect(screen, (90, 96, 120), (self.rect.right - 8, y, 5, height), border_radius=2)
