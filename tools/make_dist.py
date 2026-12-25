# ==============================================
# tools/make_dist.py  配布用の zip を作る（先生用）
#
#   このリポジトリの フォルダで 実行する：
#     python tools/make_dist.py
#   → dist/object-tower.zip ができる
#
#   入れないもの：
#     my_jobs/（自分の進み具合・書いた解答）、__pycache__/、dist/、
#     tools/（作業用）
# ==============================================
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(HERE, "dist")
ZIP_NAME = "object-tower.zip"
TOP = "object-tower"   # zip を ひらいたときの フォルダ名

SKIP_DIRS = ["my_jobs", "web", "__pycache__", "dist", "tools", "src", "docs", ".git"]
SKIP_FILES = [".gitignore", ".gitattributes"]
SKIP_ENDINGS = [".pyc", ".pyo"]


def files_to_pack():
    found = []
    for folder, dirs, files in os.walk(HERE):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name in SKIP_FILES or any(name.endswith(end) for end in SKIP_ENDINGS):
                continue
            path = os.path.join(folder, name)
            found.append((path, os.path.relpath(path, HERE)))
    return found


def main():
    files = files_to_pack()
    needed = ["main.py", "start.bat", "requirements.txt", "README.md", os.path.join("assets", "allen.png")]
    names = [relative for path, relative in files]
    for name in needed:
        if name not in names:
            print(f"必要な ファイルが ありません：{name}")
            sys.exit(1)
    os.makedirs(DIST, exist_ok=True)
    target = os.path.join(DIST, ZIP_NAME)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as pack:
        for path, relative in files:
            pack.write(path, TOP + "/" + relative.replace(os.sep, "/"))
    size = os.path.getsize(target) // 1024
    pictures = len([n for n in names if n.startswith("assets")])
    print(f"できました：{target}（{size} KB、{len(files)}ファイル、うち画像 {pictures}枚）")
    if os.path.exists(os.path.join(HERE, "my_jobs")):
        print("※ my_jobs フォルダ（あなたの 進み具合・解答）は 入れていません")


if __name__ == "__main__":
    main()
