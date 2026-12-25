# ==============================================
# effects.py  戦闘の 動きと 光の 演出
#   Move   … 仲間1人ぶんの 行動の 動き（走っていく・とばす・全体攻撃）
#   Slash / Shot / Burst / Wave / Heal … 光の 絵。1フレームごとに timer が 減って、0 で 消える
#   計算（ダメージなど）は しない。scenes.py の BattleScene が 使う。
# ==============================================
import math
import random

import pygame

import ui

STAGE = pygame.Rect(0, 0, 960, 338)      # 戦闘の ステージ（この下は コマンドの 画面）

# 顔の画像 → 光の色（ここに ない 仲間は 金色）
COLORS = {
    "allen.png": (255, 214, 110),
    "mina.png": (255, 140, 70),
    "sera.png": (190, 235, 255),
    "thief.png": (150, 240, 150),
    "monk.png": (255, 160, 80),
    "archer.png": (170, 240, 130),
    "knight.png": (255, 240, 170),
    "bard.png": (220, 160, 255),
}
HP_LIGHT = (90, 235, 130)     # HPが 回復したときの 光
MP_LIGHT = (100, 165, 255)    # MPが 回復したときの 光
# 特技を 遠くから とばす 仲間（そのほかは 走っていく）
FAR = ["mina.png", "sera.png", "archer.png", "bard.png"]


def color_of(member):
    return COLORS.get(member.image, (255, 214, 110))


def glow(radius, color):
    """丸い 光の 絵（まん中ほど 明るい）。足し算で かさねて 使う"""
    radius = max(4, radius // 4 * 4)

    def make():
        picture = pygame.Surface((radius * 2, radius * 2))
        for r in range(radius, 0, -2):
            power = (1 - r / radius) ** 2
            shade = (int(color[0] * power), int(color[1] * power), int(color[2] * power))
            pygame.draw.circle(picture, shade, (radius, radius), r)
        return picture
    return ui.remember(("glow", radius, tuple(color)), make)


def draw_glow(screen, x, y, radius, color):
    picture = glow(radius, color)
    screen.blit(picture, (x - picture.get_width() // 2, y - picture.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)


def crescent(screen, x, y, size, width, color):
    """右むきの 三日月"""
    outside = []
    inside = []
    for i in range(13):
        angle = math.radians(-80 + i * 160 / 12)
        thick = math.cos(math.radians(-90 + i * 180 / 12)) * width
        outside.append((x + math.cos(angle) * size * 0.5, y + math.sin(angle) * size))
        inside.append((x + math.cos(angle) * size * 0.5 - thick, y + math.sin(angle) * size))
    pygame.draw.polygon(screen, color, outside + inside[::-1])


class Move:
    """仲間1人ぶんの 行動。ちょうど hit フレーム目に action（ダメージの計算）を 1回だけ 呼ぶ"""

    def __init__(self, member, kind, target, label, action):
        self.member = member
        self.kind = kind          # "run" 走っていく / "shot" とばす / "all" 全体 / "ultimate" 必殺技
        self.target = target      # ねらう敵（全体なら None）
        self.label = label        # 画面に 大きく 出す 技の名前
        self.action = action
        self.color = color_of(member)
        self.frame = 0
        self.hit = {"run": 18, "shot": 24, "all": 38, "ultimate": 54}[kind]
        self.rest = {"run": 32, "shot": 32, "all": 42, "ultimate": 54}[kind]   # 当たってから 次の人まで

    def is_big(self):
        return self.kind in ["all", "ultimate"]

    def finished(self):
        return self.frame >= self.hit + self.rest

    def pose(self):
        if self.kind == "run":
            return "act" if self.hit - 4 <= self.frame < self.hit + 14 else "stand"
        return "act" if self.frame < self.hit + 20 else "stand"

    def nearness(self):
        """0 … 元の場所、1 … 敵の 目の前"""
        if self.kind == "run":
            if self.frame <= self.hit:
                return (self.frame / self.hit) ** 1.6      # だんだん 速く
            back = (self.frame - self.hit - 14) / 14
            return 1 - max(0.0, min(1.0, back))
        go = min(1.0, self.frame / 12)
        back = max(0.0, min(1.0, (self.frame - self.hit - self.rest + 14) / 12))
        return go - back

    def lift(self):
        """ジャンプの 高さ"""
        if self.kind != "run":
            return 0
        near = self.nearness()
        return int(math.sin(near * math.pi) * (34 if self.frame <= self.hit else 22))

    def darkness(self):
        """全体攻撃の ときの 暗さ（0 から 160）"""
        if not self.is_big():
            return 0
        up = min(1.0, self.frame / 12)
        down = max(0.0, min(1.0, (self.hit + self.rest - 8 - self.frame) / 14))
        return int(min(up, down) * 8) * 20

    def draw_charge(self, screen, x, y):
        """力を ためる 光。まわりから 光の つぶが 集まる"""
        if self.kind == "run" or self.frame >= self.hit:
            return
        part = self.frame / self.hit
        if self.kind == "shot":
            draw_glow(screen, x + 34, y, int(10 + part * 34), self.color)
            return
        draw_glow(screen, x, y, int(40 + part * 80), self.color)
        count = 16 if self.kind == "ultimate" else 10
        for i in range(count):
            run = (part * 2.4 + i * 0.37) % 1.0
            angle = i * 2.4 + part * 3
            far = (1 - run) * 130
            px = int(x + math.cos(angle) * far)
            py = int(y + math.sin(angle) * far * 0.7)
            pygame.draw.circle(screen, self.color, (px, py), 1 + int(run * 3))

    def draw_label(self, screen):
        """技の名前の おび"""
        if not self.is_big() or self.label == "" or self.frame > self.hit + 26:
            return
        slide = min(1.0, self.frame / 10)
        y = 92
        band = ui.remember(("band", 960), lambda: ui.panel_box((960, 54), 200))
        x = int((slide - 1) * 960)
        screen.blit(band, (x, y - 27))
        for edge in (y - 27, y + 26):
            pygame.draw.line(screen, self.color, (x, edge), (x + 960, edge), 2)
        ui.text(screen, self.label, x + 480, y, 34 if self.kind == "ultimate" else 28, self.color, center=True)


class Slash:
    """当たった ところに 出る ななめの 切りあと"""

    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.timer = 14

    def draw(self, screen):
        part = 1 - self.timer / 14
        draw_glow(screen, self.x, self.y, int(70 * (1 - part)) + 8, self.color)
        long = 30 + 70 * min(1.0, part * 2.5)
        thick = 9 * (1 - part)
        for side in (1, -1):
            a = (self.x - long * side, self.y - long * 0.8)
            b = (self.x + long * side, self.y + long * 0.8)
            middle = (self.x + thick, self.y - thick * side)
            other = (self.x - thick, self.y + thick * side)
            pygame.draw.polygon(screen, (255, 255, 240), [a, middle, b, other])


class Shot:
    """仲間から 敵へ とんでいく 光の玉"""

    def __init__(self, start, goal, color):
        self.start = start
        self.goal = goal
        self.color = color
        self.timer = 10

    def draw(self, screen):
        for i in range(4):
            part = max(0.0, 1 - (self.timer + i * 1.5) / 10)
            x = int(self.start[0] + (self.goal[0] - self.start[0]) * part)
            y = int(self.start[1] + (self.goal[1] - self.start[1]) * part - math.sin(part * math.pi) * 30)
            draw_glow(screen, x, y, 44 - i * 8, self.color)
            if i == 0:
                pygame.draw.circle(screen, (255, 255, 245), (x, y), 8)


class Burst:
    """敵の ところで はじける 光（delay フレーム おくれて 始まる）"""

    def __init__(self, x, y, color, delay, size):
        self.x = x
        self.y = y
        self.color = color
        self.timer = 26 + delay
        self.size = size
        self.turn = random.random() * 3

    def draw(self, screen):
        if self.timer > 26:
            return
        part = 1 - self.timer / 26
        draw_glow(screen, self.x, self.y, int(self.size * (1 - part * 0.6)), self.color)
        far = int(self.size * (0.3 + part))
        pygame.draw.circle(screen, self.color, (self.x, self.y), far, max(1, int(7 * (1 - part))))
        for i in range(10):
            angle = self.turn + i * math.pi / 5
            near = far * 0.55
            top = far * (1.15 if i % 2 == 0 else 0.9)
            a = (self.x + math.cos(angle) * near, self.y + math.sin(angle) * near)
            b = (self.x + math.cos(angle) * top, self.y + math.sin(angle) * top)
            pygame.draw.line(screen, (255, 255, 240), a, b, max(1, int(5 * (1 - part))))


class Heal:
    """回復した 仲間を つつんで のぼる 光。HPは 緑の ＋、MPは 青の しずく"""

    LENGTH = 44

    def __init__(self, character, x, y, color, delay):
        self.character = character
        self.x = x
        self.y = y                # 足元
        self.color = color
        self.timer = self.LENGTH + delay
        self.turn = random.random() * 6

    def draw(self, screen):
        if self.timer > self.LENGTH:
            return
        part = 1 - self.timer / self.LENGTH
        power = math.sin(math.pi * min(1.0, part * 1.1 + 0.08))     # ふわっと ついて、ふわっと 消える
        shade = tuple(int(value * 0.5 * max(0.0, power)) for value in self.color)
        draw_glow(screen, self.x, self.y - 50, 84, tuple(value // 12 * 12 for value in shade))
        # 足元の 輪が 広がる
        wide = int(36 + part * 40)
        ring = pygame.Rect(self.x - wide, self.y - wide // 4, wide * 2, wide // 2)
        pygame.draw.ellipse(screen, self.color, ring, max(1, int(5 * (1 - part))))
        # 光の つぶが のぼる
        for i in range(9):
            rise = part * 1.5 - i * 0.055
            if rise <= 0 or rise >= 1:
                continue
            px = int(self.x + math.sin(self.turn + i * 2.4) * 44)
            py = int(self.y - rise * 125)
            size = 3 + int(5 * math.sin(math.pi * rise))
            if self.color == MP_LIGHT:
                pygame.draw.circle(screen, self.color, (px, py), size)
                pygame.draw.polygon(screen, self.color, [(px - size, py - 1), (px, py - size * 2 - 2), (px + size, py - 1)])
                pygame.draw.circle(screen, (235, 245, 255), (px - 1, py), max(1, size // 3))
            else:
                pygame.draw.line(screen, self.color, (px - size, py), (px + size, py), 5)
                pygame.draw.line(screen, self.color, (px, py - size), (px, py + size), 5)
                pygame.draw.line(screen, (240, 255, 240), (px - size + 1, py), (px + size - 1, py), 1)
                pygame.draw.line(screen, (240, 255, 240), (px, py - size + 1), (px, py + size - 1), 1)


class Wave:
    """ステージを 左から 右へ かけぬける 大きな 三日月"""

    def __init__(self, x, y, color, count):
        self.x = x
        self.y = y
        self.color = color
        self.count = count
        self.timer = 22

    def draw(self, screen):
        part = 1 - self.timer / 22
        # 始まりの 白い 光
        if self.timer > 16:
            flash = ui.remember(("flash", self.timer), self.make_flash)
            screen.blit(flash, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        for i in range(self.count):
            go = part * 1.25 - i * 0.12
            if go <= 0:
                continue
            x = self.x + go * 860
            size = 70 + go * 90
            draw_glow(screen, int(x), self.y, 90, self.color)
            crescent(screen, x, self.y, size, 34, self.color)
            crescent(screen, x + 4, self.y, size * 0.9, 16, (255, 255, 245))

    def make_flash(self):
        power = (self.timer - 16) * 26
        flash = pygame.Surface(STAGE.size)
        flash.fill((power, power, power))
        return flash
