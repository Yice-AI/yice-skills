# RTK - Rust Token Killer (Codex CLI)

**用途**：压缩命令输出，减少重复和无关信息。RTK 不提供符号、调用关系或影响范围分析，不能替代 Serena。

## 适用场景

- Git 状态、测试、构建、编译检查和日志等命令，可在 RTK 支持时使用对应子命令，保留判断所需的错误、退出状态和上下文。
- 查找配置项、文档或日志中的文字，可使用 RTK 支持的搜索命令。源码文字搜索可辅助定位文件或补充已确认的关系，但匹配结果不证明调用方、继承关系或跨模块影响已经查全。
- 常见映射：`git` → `rtk git`；受支持的 `rg`/`grep` 用法 → `rtk grep`；`npm` → `rtk npm`；`npx` → `rtk npx`；`pytest` → `rtk pytest`；`cargo` → `rtk cargo`；`tsc` → `rtk tsc`。不要假定原命令的所有参数都受支持。
- RTK 自身不可用或不支持某个命令时，使用原生命令，并按问题控制输出范围。这只是在替换输出处理方式，不能被解释为 Serena 不可用时的代码分析替代方案；无需为普通任务默认安装或修复 RTK。

## 不能因输出精简而遗漏证据

- 先确定要回答的问题和影响范围，再选择读取方式。不要先固定只看前几行、几个文件或几个匹配，再把有限结果当成完整结论。
- 输出被截断、折叠或省略时，按相关文件、符号或错误逐步补全；必要时使用原生命令或 `rtk proxy` 查看相关原始输出。不能因没有显示错误或匹配就断言没有问题。
- 需要审查完整改动时，摘要只用于导航，必须核对相关改动本身。不得让过滤隐藏错误、调用上下文或实际文件变化，也不能为了省 token 缩减必要测试。

## Serena 故障时

按Codex 配置目录中 `AGENTS.md` 的共用 Serena 规则区分工具发现、连接、项目、语言和单项功能限制，在授权范围内处理并复测。RTK 可帮助查看诊断日志或运行独立检查，但不能因为 Serena 失败，就把复杂代码分析切换成 RTK 的局部搜索并照常宣布完成。

如果关键调用关系或影响范围仍无法确认，暂停依赖这些未知信息的修改和放行判断，说明缺少的证据；继续能够独立验证、不依赖这些未知信息的工作。单项功能不支持时，可以使用已验证的其他 Serena 能力完成所需分析；无法达到本次目标时保留缺口，不自动扩大安装、换服务或改配置的范围。

## 命令示例

```bash
rtk git status
rtk cargo test
rtk npm run build
rtk pytest -q
```

## Meta Commands

```bash
rtk gain            # Token savings analytics
rtk gain --history  # Recent command savings history
rtk proxy <cmd>     # Run raw command without filtering
```

## Verification

```bash
rtk --version
rtk gain
which rtk
```
