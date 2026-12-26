# ==============================================
# main.py  ゲーム本体（ここを実行する）
#     python main.py
# ==============================================
import asyncio
import os
import sys

# 日本語入力の候補ウィンドウを出す（pygame を読みこむ前に設定する）
os.environ["SDL_IME_SHOW_UI"] = "1"

import pygame

if sys.platform == "emscripten":   # ブラウザ版のとき（web/webport.py）
    import webport
else:
    webport = None

import data
import messages
import save_data
import story
import ui
from battle import Battle
from job_lab import run_in_game, trouble
from scenes import TitleScene, StoryScene, TownScene, DungeonScene, BattleScene
from guild_scenes import GuildScene, TrialMapScene


class Game:
    """ゲーム全体（今の画面・パーティー・村・塔）を持つ"""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(story.GAME_TITLE)
        self.screen = pygame.display.set_mode((ui.WIDTH, ui.HEIGHT))
        self.clock = pygame.time.Clock()
        pygame.key.set_repeat(400, 35)  # キーを押しっぱなしで 連続入力
        self.running = True
        self.party = None
        self.roster = []   # ギルドにいる仲間 全員（パーティーに入っていない仲間も）
        self.magic_sword = None          # 試練3で 手に入る 魔法剣
        self.magic_sword_holder = None
        self.charm_bag = None            # 試練4・5で 手に入る お守りぶくろ
        self.charm_bag_key = ""          # どの試練の お守りぶくろか（"charms" / "abstract_charms"）
        self.ultimate = None             # 試練6で 手に入る 必殺技
        self.town = None
        self.dungeon = None
        self.scene = TitleScene(self)
        self.saved_scene = None          # 最後に 自動セーブした 画面

    def new_game(self):
        """はじめから"""
        messages.clear()
        self.party = data.make_party()
        self.roster = list(self.party.members)
        self.magic_sword = None
        self.magic_sword_holder = None
        self.charm_bag = None
        self.charm_bag_key = ""
        self.ultimate = None
        self.town = data.make_town()
        self.dungeon = data.make_dungeon()
        self.scene = StoryScene(self, story.OPENING, "bg_village.jpg", "town", None)

    def continue_game(self):
        """つづきから。読めなければ False"""
        if not save_data.read(self):
            return False
        self.go("town")
        return True

    def auto_save(self):
        """村・ギルド・塔などの 画面に 変わったら セーブする（戦闘と 物語の 途中は しない）"""
        if self.scene is self.saved_scene:
            return
        self.saved_scene = self.scene
        if self.party is not None and type(self.scene) not in [TitleScene, StoryScene, BattleScene]:
            save_data.write(self)

    def close(self):
        """ウィンドウを 閉じるとき：書きかけのコードと 冒険を 保存する"""
        if hasattr(self.scene, "editor"):
            self.scene.save_editor()
        self.saved_scene = None
        self.auto_save()

    def start_battle(self, enemies, boss):
        can_escape = boss is None
        self.scene = BattleScene(self, Battle(self.party, enemies, can_escape), boss)

    def reward_count(self):
        """試練のご褒美を いくつ 使っているか（ボスの強さを きめるのに 使う）"""
        count = 0
        if self.magic_sword is not None and self.magic_sword_holder in self.party.members:
            count = count + 1
        if self.charm_bag is not None:
            count = count + 1
        if self.ultimate is not None:
            count = count + 1
        for member in self.party.members:
            if type(member).__name__ in ["Swordmaster", "Sage", "Bishop"]:
                count = count + 1
        return count

    def start_arena(self, arena_class):
        """試練7：生徒が 作った 闘技場で 戦う"""
        try:
            arena = run_in_game(arena_class)
            enemies = list(run_in_game(arena.monsters))
            title = run_in_game(arena.title)
        except Exception as error:
            messages.say(f"闘技場で エラーが起きた！（{trouble(error)}）")
            self.go("guild")
            return
        self.party.full_recover()
        messages.say(f"――― {title} ―――")
        self.scene = BattleScene(self, Battle(self.party, enemies, True), None)
        self.scene.arena = True

    def go(self, name):
        """name の画面へ切り替える"""
        if name in ["town", "guild", "dungeon_enter"] and self.party is not None and self.party.is_wiped_out():
            # ギルドで 元気な仲間を 外すと、倒れた仲間だけに なることが ある
            leader = self.party.members[0]
            leader.hp = 1
            messages.say(f"{leader.name}は なんとか 立ち上がった。宿屋で 休もう。")
        if name == "title":
            self.scene = TitleScene(self)
        elif name == "town":
            self.scene = TownScene(self)
        elif name == "trials":
            self.scene = TrialMapScene(self, "town")
        elif name == "guild":
            self.scene = GuildScene(self)
        elif name == "dungeon_enter":
            self.scene = DungeonScene(self, True)
        elif name == "dungeon":
            self.scene = DungeonScene(self, False)
        elif name == "boss_story":
            self.scene = StoryScene(self, story.BOSS_ROOM, "bg_lair.jpg", "boss_battle", None)
        elif name == "boss_battle":
            level = max(member.level for member in self.party.members)
            boss = data.make_boss(len(self.party.members), self.reward_count(), level)
            self.start_battle([boss], boss)
        elif name == "ending":
            save_data.write(self)
            self.scene = StoryScene(self, story.ENDING, "bg_title.jpg", "title", "star_light.png")
        elif name == "game_over":
            self.party.gold = self.party.gold // 2
            self.party.full_recover()
            self.scene = StoryScene(self, story.GAME_OVER, "bg_village.jpg", "town", None)

    async def play(self):
        while self.running:
            if webport is not None:
                webport.before_frame(self.scene)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.close()
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.scene.click(event.pos)
                elif event.type in [pygame.KEYDOWN, pygame.TEXTINPUT, pygame.TEXTEDITING, pygame.MOUSEWHEEL]:
                    # 文字入力を使う画面（エディタ・名前入力）にだけ わたす
                    if hasattr(self.scene, "handle_event"):
                        self.scene.handle_event(event)
            self.scene.update()
            self.auto_save()
            self.scene.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(60)
            await asyncio.sleep(0)   # ブラウザ版では ここで 画面に 順番を わたす
        pygame.quit()


# このファイルを直接実行したときだけゲームを始める
if __name__ == "__main__":
    asyncio.run(Game().play())
