# ==============================================
# tools/make_web.py  ブラウザ版を作る（先生用）
#
#   このリポジトリの フォルダで 実行する（pygbag が 入っている Python を 使う）：
#     python tools/make_web.py
#   → docs/ に、そのまま 公開できる ファイルが できる
#
#   フォントが ないときは、先に python web/make_fonts.py を 実行する。
# ==============================================
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_dist import HERE, files_to_pack

WORK = os.path.join(HERE, "dist", "web_work", "object-tower")
OUT = os.path.join(HERE, "docs")
DESKTOP_ONLY = ["start.bat", "requirements.txt", "README.md"]


def copy(source, *names):
    target = os.path.join(WORK, *names)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copyfile(source, target)


def main():
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    for path, relative in files_to_pack():
        if relative not in DESKTOP_ONLY:
            copy(path, relative)
    web = os.path.join(HERE, "web")
    copy(os.path.join(web, "webport.py"), "webport.py")
    for name in os.listdir(os.path.join(web, "fonts")):
        copy(os.path.join(web, "fonts", name), "assets", "fonts", name)
    # 文字コードを まちがえないように UTF-8 で 動かす
    env = dict(os.environ, PYTHONUTF8="1")
    command = [sys.executable, "-m", "pygbag", "--build", "--no_opt", "--ume_block", "0", "--can_close", "1",
               "--width", "960", "--height", "640", "--title", "オブジェクトの塔 〜星の欠片と闇の王〜",
               "--template", os.path.join(web, "index.tmpl"), WORK]
    subprocess.run(command, check=True, env=env)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(WORK, "build", "web"), OUT)
    open(os.path.join(OUT, ".nojekyll"), "w").close()   # GitHub Pages に そのまま 公開してもらう 目印
    for name in sorted(os.listdir(OUT)):
        print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, "KB")


if __name__ == "__main__":
    main()
