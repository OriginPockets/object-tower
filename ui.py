# ==============================================
# ui.py  画面に描くための道具（色・文字・画像・ボタン・ウィンドウ）
# ==============================================
import os
import sys

import pygame

WIDTH = 960
HEIGHT = 640
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# 色
WHITE = (245, 245, 240)
GRAY = (150, 155, 170)
DARK = (14, 18, 30)
PANEL = (22, 30, 52)
GOLD = (214, 178, 96)
RED = (230, 80, 80)
GREEN = (90, 210, 120)
BLUE = (90, 150, 240)
YELLOW = (255, 225, 110)

WEB = sys.platform == "emscripten"   # ブラウザ版なら True

# 1つめは ブラウザ版だけに 入っている
FONT_FILES = [os.path.join(ASSET_DIR, "fonts", "ui.ttf"), "C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/msgothic.ttc"]

_fonts = {}
_images = {}


def font(size, bold=False):
    """日本語が出せるフォント"""
    key = (size, bold)
    if key not in _fonts:
        path = None
        for candidate in FONT_FILES:
            if os.path.exists(candidate):
                path = candidate
                break
        if path is None:
            _fonts[key] = pygame.font.SysFont("meiryo,yugothic,msgothic,notosanscjkjp", size, bold)
        else:
            _fonts[key] = pygame.font.Font(path, size)
            _fonts[key].set_bold(bold)
    return _fonts[key]


def image(name, height=None, width=None):
    """assets の画像を読む。height か width を指定すると、たて横の比率を保って拡大縮小"""
    key = (name, height, width)
    if key not in _images:
        original = pygame.image.load(os.path.join(ASSET_DIR, name)).convert_alpha()
        w, h = original.get_size()
        if height is not None:
            size = (max(1, w * height // h), height)
        elif width is not None:
            size = (width, max(1, h * width // w))
        else:
            size = (w, h)
        _images[key] = pygame.transform.smoothscale(original, size)
    return _images[key]


def has_image(name):
    """assets にその画像があれば True"""
    return os.path.exists(os.path.join(ASSET_DIR, name))


def image_scaled(name, factor):
    """assets の画像を factor 倍にする"""
    key = (name, "x", factor)
    if key not in _images:
        original = pygame.image.load(os.path.join(ASSET_DIR, name)).convert_alpha()
        w, h = original.get_size()
        _images[key] = pygame.transform.smoothscale(original, (int(w * factor), int(h * factor)))
    return _images[key]


def background(name):
    """背景画像を画面いっぱいに（はみ出たぶんは切る）"""
    key = ("bg", name)
    if key not in _images:
        original = pygame.image.load(os.path.join(ASSET_DIR, name)).convert()
        w, h = original.get_size()
        scale = max(WIDTH / w, HEIGHT / h)
        big = pygame.transform.smoothscale(original, (int(w * scale) + 1, int(h * scale) + 1))
        x = (big.get_width() - WIDTH) // 2
        y = (big.get_height() - HEIGHT) // 2
        _images[key] = big.subsurface((x, y, WIDTH, HEIGHT)).copy()
    return _images[key]


# 一度作った 文字・折り返し・ウィンドウの絵は とっておいて 使いまわす（毎フレーム 作ると 重いため）
_made = {}


def remember(key, make):
    if key not in _made:
        if len(_made) > 800:
            _made.clear()
        _made[key] = make()
    return _made[key]


def letters(s, size, color):
    """文字の絵"""
    return remember(("text", s, size, tuple(color)), lambda: font(size).render(s, True, color))


def text(screen, s, x, y, size=20, color=WHITE, center=False, right=False):
    """影つきの文字"""
    shadow = letters(s, size, (0, 0, 0))
    surface = letters(s, size, color)
    rect = surface.get_rect()
    if center:
        rect.center = (x, y)
    elif right:
        rect.topright = (x, y)
    else:
        rect.topleft = (x, y)
    screen.blit(shadow, (rect.x + 2, rect.y + 2))
    screen.blit(surface, rect)
    return rect


def wrap(s, size, max_width):
    """長い文章を max_width に収まるよう 折り返す（行のリスト）"""
    return list(remember(("wrap", s, size, max_width), lambda: wrap_lines(s, size, max_width)))


def wrap_lines(s, size, max_width):
    """1文字ずつ見て 折り返す"""
    f = font(size)
    lines = []
    current = ""
    for ch in s:
        if f.size(current + ch)[0] > max_width:
            lines.append(current)
            current = ch
        else:
            current = current + ch
    if current != "":
        lines.append(current)
    return lines


def panel_box(size, alpha):
    box = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(box, PANEL + (alpha,), box.get_rect(), border_radius=10)
    return box


def panel(screen, rect, alpha=225, border=GOLD):
    """半とうめいのウィンドウ"""
    rect = pygame.Rect(rect)
    screen.blit(remember(("panel", rect.size, alpha), lambda: panel_box(rect.size, alpha)), rect.topleft)
    pygame.draw.rect(screen, border, rect, 2, border_radius=10)


def bar(screen, x, y, w, h, value, max_value, color):
    """HPバー・MPバー"""
    pygame.draw.rect(screen, (40, 40, 50), (x, y, w, h), border_radius=3)
    if max_value > 0 and value > 0:
        pygame.draw.rect(screen, color, (x, y, max(2, w * value // max_value), h), border_radius=3)
    pygame.draw.rect(screen, (0, 0, 0), (x, y, w, h), 1, border_radius=3)


def dim_cover(alpha):
    cover = pygame.Surface((WIDTH, HEIGHT))
    cover.set_alpha(alpha)
    return cover


def dim(screen, alpha=140):
    """画面全体を暗くする（ポップアップの後ろなど）"""
    screen.blit(remember(("dim", alpha), lambda: dim_cover(alpha)), (0, 0))


class Button:
    """クリックできるボタン"""

    def __init__(self, label, rect, action, enabled, icon):
        self.label = label        # 表示する文字
        self.rect = pygame.Rect(rect)
        self.action = action      # クリックされたときの合図（文字列や番号）
        self.enabled = enabled    # 押せるなら True
        self.icon = icon          # 左に出す画像ファイル名（なければ None）

    def draw(self, screen, mouse):
        hover = self.enabled and self.rect.collidepoint(mouse)
        color = (60, 72, 110) if hover else (32, 40, 68)
        if not self.enabled:
            color = (30, 32, 40)
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        pygame.draw.rect(screen, YELLOW if hover else GOLD, self.rect, 2, border_radius=8)
        x = self.rect.x + 14
        if self.icon is not None:
            icon = image(self.icon, height=self.rect.height - 8)
            screen.blit(icon, (x - 6, self.rect.centery - icon.get_height() // 2))
            x = x + icon.get_width()
        label_color = WHITE if self.enabled else GRAY
        surface = letters(self.label, 19, label_color)
        room = self.rect.right - 8 - x
        size = 19
        # 長い 名前や 説明は、枠に 入るまで 小さくする。それでも 長ければ 途中で 切る
        while surface.get_width() > room and size > 13:
            size = size - 1
            surface = letters(self.label, size, label_color)
        label = self.label
        while surface.get_width() > room and len(label) > 1:
            label = label[:-1]
            surface = letters(label + "…", size, label_color)
        screen.blit(surface, (x, self.rect.centery - surface.get_height() // 2))

    def hit(self, pos):
        return self.enabled and self.rect.collidepoint(pos)


def make_button(label, rect, action):
    """一番よく使う形のボタン（押せる・アイコンなし）"""
    return Button(label, rect, action, True, None)


class Chooser:
    """リストから1つ選ぶポップアップ（道具・特技・誰に使うか など）"""

    def __init__(self, title, labels, icons, enabled):
        self.title = title
        self.buttons = []
        row = 52
        height = 70 + row * len(labels) + 60
        top = max(20, (HEIGHT - height) // 2)
        self.rect = pygame.Rect(WIDTH // 2 - 260, top, 520, height)
        for i in range(len(labels)):
            icon = None
            if icons is not None:
                icon = icons[i]
            ok = True
            if enabled is not None:
                ok = enabled[i]
            self.buttons.append(Button(labels[i], (self.rect.x + 20, top + 60 + i * row, 480, 44), i, ok, icon))
        self.buttons.append(make_button("戻る", (self.rect.centerx - 80, self.rect.bottom - 56, 160, 42), -1))

    def draw(self, screen, mouse):
        dim(screen, 120)
        panel(screen, self.rect, 240)
        text(screen, self.title, self.rect.centerx, self.rect.y + 30, 22, YELLOW, center=True)
        for button in self.buttons:
            button.draw(screen, mouse)

    def click(self, pos):
        """選んだ番号 / 戻る=-1 / どこも押していない=None"""
        for button in self.buttons:
            if button.hit(pos):
                return button.action
        return None


def draw_messages(screen, lines, rect, size=18):
    """メッセージ欄（新しい行ほど下）"""
    panel(screen, rect, 215)
    rect = pygame.Rect(rect)
    max_lines = (rect.height - 20) // (size + 8)
    wrapped = []
    for s in lines:
        for part in wrap(s, size, rect.width - 30):
            wrapped.append(part)
    wrapped = wrapped[-max_lines:]
    y = rect.y + 12
    for i in range(len(wrapped)):
        color = WHITE if i == len(wrapped) - 1 else (205, 208, 220)
        text(screen, wrapped[i], rect.x + 16, y, size, color)
        y = y + size + 8
