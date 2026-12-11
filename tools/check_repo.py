#!/usr/bin/env python3
"""合并前检查：每个技能能被识别，公开内容里没有私人信息。"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEAKS = {
    "本机用户目录": r"/Users/(?!<)[A-Za-z0-9_]+/",
    "邮箱": r"[A-Za-z0-9._%+-]+@(qq|gmail|163|126|outlook|proton)\.[a-z]+",
    "内网地址": r"\b(10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)\b",
    "密钥": r"(sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY)",
}


def main() -> int:
    errors = []
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    readme = (ROOT / "README.md").read_text()
    for name in filter(None, tracked):
        path = ROOT / name
        if path.name == "SKILL.md":
            front = re.match(r"---\n(.*?)\n---", path.read_text(), re.S)
            if not front:
                errors.append(f"{name}：开头缺少 --- 包起来的 name 和 description")
                continue
            got = re.search(r"^name:\s*(\S+)", front[1], re.M)
            if not got or got[1] != path.parent.name:
                errors.append(f"{name}：name 要和所在文件夹同名（{path.parent.name}）")
            if not re.search(r"^description:\s*\S", front[1], re.M):
                errors.append(f"{name}：缺少 description")
            if f"({name.split('/')[0]}" not in readme:
                errors.append(f"{name}：根目录 README.md 的技能表里没有它，补一行")
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        for label, pattern in LEAKS.items():
            for match in re.finditer(pattern, text):
                errors.append(f"{name}:{text[:match.start()].count(chr(10)) + 1}：疑似{label}，公开仓库不能有")
    print("\n".join(errors) or "检查通过")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
