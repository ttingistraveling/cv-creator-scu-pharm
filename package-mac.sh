#!/bin/sh
# Rebuild personal distribution archives from the local skill (macOS).
set -eu
cd "$(dirname "$0")"
name=cv-creator-scu-pharm
out="$PWD/outputs/技能安装包"
stage=$(mktemp -d)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$stage"' EXIT
mkdir -p "$out" "$stage/$name"
for path in SKILL.md LICENSE agents assets references scripts cv cv.cmd requirements.txt 使用说明.md; do
    rsync -a --exclude __pycache__ --exclude '*.pyc' --exclude .DS_Store --exclude smoke_test.py "$name/$path" "$stage/$name/"
done
pack_skill() {
python3 - "$stage/$name" "$1" <<'PYZIP'
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import sys

source = Path(sys.argv[1])
with ZipFile(sys.argv[2], "w", compression=ZIP_DEFLATED, compresslevel=1) as archive:
    for item in sorted(source.rglob("*")):
        if item.is_symlink():
            link = ZipInfo(str(item.relative_to(source.parent)))
            link.create_system = 3
            link.external_attr = item.lstat().st_mode << 16
            archive.writestr(link, str(item.readlink()))
        elif item.is_dir():
            archive.write(item, item.relative_to(source.parent))
        elif item.is_file():
            archive.write(item, item.relative_to(source.parent))
PYZIP
}
pack_skill "$stage/$name.zip"
python3 check_release.py "$stage/$name.zip"
if [ "${1:-}" = --offline ]; then
    test -d "$name/.runtime" || { echo "Missing offline runtime" >&2; exit 1; }
    "$name/cv" doctor
    codesign --verify --deep --strict "$name/.runtime/LibreOffice.app"
    mkdir -p "$stage/$name/.runtime"
    ditto "$name/.runtime/LibreOffice.app" "$stage/$name/.runtime/LibreOffice.app"
    rsync -a --exclude __pycache__ --exclude "*.pyc" "$name/.runtime/python/" "$stage/$name/.runtime/python/"
    codesign --verify --deep --strict "$stage/$name/.runtime/LibreOffice.app"
    pack_skill "$stage/$name-macOS-arm64.zip"
    python3 check_release.py "$stage/$name-macOS-arm64.zip"
fi
(cd "$stage" && shasum -a 256 ./*.zip > SHA256-auto.txt)
mv "$stage"/*.zip "$stage/SHA256-auto.txt" "$out/"
