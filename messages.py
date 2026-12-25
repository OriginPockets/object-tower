# ==============================================
# messages.py  画面下の「メッセージ欄」に出す文章をためておく場所
#   ターミナル版の print() の代わりに say() を使います。
# ==============================================

LOG = []


def say(text):
    """メッセージを1行増やす"""
    LOG.append(text)
    if len(LOG) > 200:
        del LOG[0]


def recent(count):
    """新しいほうから count 行を返す"""
    return LOG[-count:]


def clear():
    LOG.clear()
