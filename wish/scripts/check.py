#!/usr/bin/env python3
"""改了 rules.md 之后跑一遍：用几句样例原话实际改写，拦下清单、软话和套话。

用法：python3 scripts/check.py（需要装好并登录 Codex 命令行）
不合格时退出码为 1，并说明哪一句、哪条要求没过，照提示改 rules.md 再跑。
"""
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "rules.md"
CODEX = shutil.which("codex") or "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"

# 不用 rules.md 范例里的原话；带背景的几句用来检查项目细节、往期数据有没有被搬进改写。
CASES = [
    "这个接口有点慢",
    "帮我把注册流程做得顺一点",
    "写一封给老用户的召回邮件",
    "这个报表导出老是出错，修一下",
    "背景：会员改版准备上线，方案有第三、五、六节，涉及新老用户、年付、月付、升级、退款，电脑、手机、App 三端。\n"
    "原话：还有没有没测的？能确保万无一失吗",
    "背景：公众号写了十几篇，最好的一篇 800 阅读。\n原话：下一篇想写个爆款",
    "背景：准备开一家线上课程，课还没录，资料都在仓库里。\n原话：我还没准备开课，先看看还有什么没准备的",
    "背景：写好了一个产品发布会的演讲稿。\n原话：你觉得这个稿子讲出去能打动人吗",
]

HARD = r"\d|[十百千万]倍|一半|零|每一|每个|所有|全部|全揪|不可能|证明|反例|从零|这辈子|同类里?最|最好的|最火"
SOFT = r"更好|更强|顺一点|稳定可靠|万无一失"
CLICHE = r"最严重的(事故|问题|后果)|最大的事故|出大事|彻底失败|彻底搞砸|一败涂地"
SCENE = r"\d|[一二三四五六七八九十半]个?(秒|分钟|小时|天|周|个?月|年)|今晚|明早|当场|那一刻|第一"


def problems(text: str, original: str = "") -> list[str]:
    if not text:
        return ["没有拿到改写结果"]
    said = original.splitlines()[-1].removeprefix("原话：") if original else ""
    multi = len(re.findall(r"[，,；;（(]", said)) >= 4
    max_chars, max_sentences = (120, 3) if multi else (90, 2)
    found = []
    length = len(re.sub(r"\s", "", text))
    if length > max_chars:
        found.append(f"{length} 字，超过 {max_chars} 字：删掉次要要求")
    sentences = [s for s in re.split(r"[。！？!?]", text) if s.strip()]
    if len(sentences) > max_sentences:
        found.append(f"{len(sentences)} 句，超过 {max_sentences} 句：合并或删掉")
    if "×" in text or re.search(r"（[^）]*[、/][^）]*[、/][^）]*）", text) or text.count("、") >= 3:
        found.append("在列举：改成“每一个”“所有”概括")
    if re.search(r"第[一二三四五六七八九十]+、", text) or re.search(r"(^|\n)\s*([-•]|\d+[.、])", text):
        found.append("出现逐条或编号：改成一句愿望")
    if not re.search(HARD, text) and not re.search(SCENE, text):
        found.append("愿望不够狠：换成数字或绝对说法")
    if re.search(SOFT, text):
        found.append("目标是软话：换成数字或绝对说法")
    if re.search(CLICHE, text):
        found.append("套话，放到哪个项目都能说：换成这件事独有的画面（哪一个、什么时候、看见什么）")
    if "假设" in text and not re.search(SCENE, text):
        found.append("假设得太空：补上真实的时刻和看得见的数字")
    if re.search(r"往期[^。；]*?(?<!\d)[2-9] ?倍", text):
        found.append("拿平平的往期当基准：改成跟外面最强的比，或定绝对数字")
    if re.search(r"火|爆款|播放|转化|销量|收入|留存", said) and not re.search(r"\d", text):
        found.append("要的是数据结果，目标却没有具体数字")
    if re.search(r"个?平台|发布|群发|发给", said) and not re.search(r"过目|确认|点头|同意", text):
        found.append("要对外发布，却没写发之前要用户过目")
    return found


def rewrite(original: str, rules: Path = RULES) -> str:
    prompt = (
        f"{rules.read_text()}\n\n只输出改写后的提示词本身：不要解释，不要引号，不要任何前后缀。"
        f"不要读文件，不要运行命令。\n\n要改写的内容：\n{original}"
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.txt"
        subprocess.run(
            [CODEX, "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only",
             "-c", "model_reasoning_effort=low", "-o", str(out), prompt],
            cwd=tmp, capture_output=True, timeout=180, stdin=subprocess.DEVNULL,
        )
        return out.read_text().strip() if out.exists() else ""


def main() -> int:
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(rewrite, CASES))
    failed = 0
    for original, text in zip(CASES, results):
        issues = problems(text, original)
        failed += bool(issues)
        print(f"{'✗' if issues else '✓'} 原话：{original.splitlines()[-1].removeprefix('原话：')}\n  改写：{text}")
        for issue in issues:
            print(f"  ！{issue}")
    print(f"\n{len(CASES) - failed}/{len(CASES)} 合格")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
