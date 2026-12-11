# 一策的公开技能

给 Claude Code、Codex 这类 Agent 用的技能，拿去就能用。

| 技能 | 能帮你做什么 |
|---|---|
| [wish](wish/) | 把随口一句需求变成有野心的“许愿式”提示词，让 Agent 做出你没想到的结果 |
| [english-learning](english-learning/) | 陪中文母语的人练日常英语：中文转英文、全英文对话、沉浸听力 |
| [codex-token-discipline](codex-token-discipline/) | 让 Codex 少浪费额度，还能查额度花在哪 |
| [quant-backtest](quant-backtest/) | 用历史数据比较两种定投策略，看哪种更划算 |
| [wechat-monitor](wechat-monitor/) | 盯住一批微信公众号，每天出选题报告 |
| [memory-auto-manager](memory-auto-manager/) | 给 OpenClaw 自动记笔记，重要的话不会漏 |

## 怎么装

最省事的办法，把这句话发给你的 Agent（以 wish 为例）：

> 帮我安装 https://github.com/Yice-AI/yice-skills 里的 wish 技能

想自己动手，在终端运行：

```bash
git clone https://github.com/Yice-AI/yice-skills.git ~/yice-skills
mkdir -p ~/.claude/skills && ln -s ~/yice-skills/wish ~/.claude/skills/wish
```

Codex 用户把第二行里的 `~/.claude/skills` 换成 `~/.codex/skills`。codex-token-discipline 和 wechat-monitor 的装法不一样，看各自文件夹里的说明。
