# ==============================================
# charms.py  お守り（ポリモーフィズムの試練で使う親クラス）
#
#   Charm … お守りの親クラス。生徒はこれを継承して、effect を オーバーライドする。
#   戦闘では、毎ターンのはじめに「お守りぶくろ」の activate_all が呼ばれる。
# ==============================================
from messages import say


class Charm:
    """お守りの親クラス"""

    def __init__(self, name, icon):
        self.name = name   # なまえ
        self.icon = icon   # アイコンの画像ファイル名（assets フォルダの中）

    def effect(self, allies, enemies):
        """ターンのはじめの効果。子クラスで オーバーライドする
        allies … 生きている仲間のリスト / enemies … 生きている敵のリスト"""
        say(f"{self.name}は しずかに 光っている。")
