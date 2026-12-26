# ==============================================
# webport.py  ブラウザ版だけで 使う部品（先生用）
#
#   ・文字入力  … 見えない入力らん（index.tmpl の tower）から 文字とキーを 受けとり、
#                 pygame の イベントに 変える（日本語の変換も できる）
#   ・コピペ    … ブラウザの クリップボードを 使う
#   ・保存      … my_jobs フォルダの 中身を、ブラウザの localStorage に うつす
#
#   JavaScript と やりとりする 文章は、文字化けしないように %E3%81.. の形に して わたす。
#
#   PC版の プログラムは 書きかえずに、同じ動きになるように してある。
# ==============================================
import json
import os
from platform import window
from urllib.parse import quote, unquote

import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE_DIR = os.path.join(HERE, "my_jobs")
PREFIX = "tower:"

KEYS = {
    "Enter": pygame.K_RETURN, "Backspace": pygame.K_BACKSPACE, "Delete": pygame.K_DELETE, "Tab": pygame.K_TAB,
    "ArrowLeft": pygame.K_LEFT, "ArrowRight": pygame.K_RIGHT, "ArrowUp": pygame.K_UP, "ArrowDown": pygame.K_DOWN,
    "Home": pygame.K_HOME, "End": pygame.K_END, "PageUp": pygame.K_PAGEUP, "PageDown": pygame.K_PAGEDOWN,
    "F1": pygame.K_F1, "F5": pygame.K_F5, "Escape": pygame.K_ESCAPE,
}

saved = {}          # localStorage に 入れた 内容 {ファイル名: 文章}
clipboard = [""]
cursor = [0, 0]     # 文字入力の 場所（変換の候補を 近くに 出すため）
frame = [0]


# ---------------- 保存 ----------------
def restore():
    """localStorage から my_jobs フォルダを 作りなおす"""
    os.makedirs(SAVE_DIR, exist_ok=True)
    files = json.loads(unquote(str(window.tower.load(PREFIX))))
    for name, text in files.items():
        with open(os.path.join(SAVE_DIR, name), "w", encoding="utf-8") as f:
            f.write(text)
        saved[name] = text


def sync():
    """my_jobs の かわったところを localStorage に 書く"""
    now = {}
    for name in os.listdir(SAVE_DIR):
        if name.endswith(".tmp"):
            continue
        with open(os.path.join(SAVE_DIR, name), encoding="utf-8") as f:
            now[name] = f.read()
    for name in now:
        if saved.get(name) != now[name]:
            window.tower.save(PREFIX + name, quote(now[name]))
            saved[name] = now[name]
    for name in list(saved):
        if name not in now:
            window.tower.remove(PREFIX + name)
            del saved[name]


# ---------------- 文字入力 ----------------
def paste_text():
    return clipboard[0]


def copy_text(text):
    clipboard[0] = text
    window.tower.copy(quote(text))


def set_text_input_rect(rect):
    cursor[0] = rect.x
    cursor[1] = rect.bottom


def post_key(key, mod=0):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod, unicode="", scancode=0))


def before_frame(scene):
    """毎フレームの はじめに 呼ぶ"""
    frame[0] = frame[0] + 1
    if frame[0] % 30 == 0:
        sync()
    typing = hasattr(scene, "handle_event")
    window.tower.typing(1 if typing else 0, cursor[0], cursor[1])
    for kind, value in json.loads(unquote(str(window.tower.pull()))):
        if kind == "text":
            pygame.event.post(pygame.event.Event(pygame.TEXTINPUT, text=value))
        elif kind == "edit":
            pygame.event.post(pygame.event.Event(pygame.TEXTEDITING, text=value, start=0, length=0))
        elif kind == "key" and value in KEYS:
            post_key(KEYS[value])
        elif kind == "copy":
            post_key(pygame.K_c, pygame.KMOD_CTRL)
        elif kind == "all":
            post_key(pygame.K_a, pygame.KMOD_CTRL)
        elif kind == "paste":
            clipboard[0] = value.replace("\r\n", "\n")
            post_key(pygame.K_v, pygame.KMOD_CTRL)


# ---------------- PC版の 部品を 入れかえる ----------------
pygame.key.set_text_input_rect = set_text_input_rect
pygame.key.start_text_input = lambda: None    # 文字は 見えない入力らんから 受けとる
restore()

import editor

editor.paste_text = paste_text
editor.copy_text = copy_text
