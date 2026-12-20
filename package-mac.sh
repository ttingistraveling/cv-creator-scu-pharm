#!/bin/sh
# Rebuild personal distribution archives from the local skill (macOS).
set -eu
cd "$(dirname "$0")"
name=cv-creator-scu-pharm
out="$PWD/outputs/技能安装包"
stage=$(mktemp -d)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$stage"' EXIT
mkdir -p "$out" "$stage/$name"
for path in SKILL.md LICENSE agents assets examples references scripts tests cv cv.cmd requirements.txt 使用说明.md; do
    rsync -a --exclude __pycache__ --exclude '*.pyc' --exclude .DS_Store "$name/$path" "$stage/$name/"
done
python3 - "$stage/$name" <<'PYZIP'
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import sys

source = Path(sys.argv[1])
with ZipFile(source.with_suffix(".zip"), "w", compression=ZIP_DEFLATED) as archive:
    for item in sorted(source.rglob("*")):
        if item.is_file() and not item.is_symlink():
            archive.write(item, item.relative_to(source.parent))
PYZIP
if [ "${1:-}" = --offline ] && [ -d "$name/.runtime" ]; then
    "$name/cv" test
    codesign --verify --deep --strict "$name/.runtime/LibreOffice.app"
    ditto "$name/.runtime" "$stage/$name/.runtime"
    ditto -c -k --norsrc --keepParent "$stage/$name" "$stage/$name-macOS-arm64.zip"
fi
(cd "$stage" && shasum -a 256 ./*.zip > SHA256-auto.txt)
mv "$stage"/*.zip "$stage/SHA256-auto.txt" "$out/"
