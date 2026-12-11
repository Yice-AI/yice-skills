# Codex Token Discipline

A Codex skill plus installer for reducing token waste during high-intensity software development without intentionally lowering coding quality.

It combines four practical habits:

- RTK-wrapped shell commands where available.
- Semantic code navigation before broad file reads.
- Task-relevant context, including callers, dependencies, configuration, and tests needed to assess the change.
- Local token reports when requested or needed to investigate usage.

The installer bundles three skills:

- `codex-token-discipline`: default code-task token discipline plus token-saving workflow and diagnosis.
- `codex-token-report`: direct trigger for token usage and savings reports.
- `caveman`: optional compressed response mode for shorter wording.

## One-line Install

```bash
curl -fsSL https://raw.githubusercontent.com/Yice-AI/yice-skills/main/codex-token-discipline/scripts/install.sh | bash
```

Verify that the task has loaded the updated skills and global instructions. A new task provides a clean check of the installed rules; an existing Serena connection still needs its own project and language checks. Do not restart Codex or discard task history as a default repair step.

## Install With Codex Skill Installer

If you only want the skills, install:

Ask Codex to install `Yice-AI/yice-skills`, paths `codex-token-discipline/skills/codex-token-discipline`, `codex-token-discipline/skills/codex-token-report`, and `codex-token-discipline/skills/caveman`, using the built-in `skill-installer`.

The one-line installer is recommended because it also installs `codex-token-report` and writes global token-discipline defaults to `~/.codex/AGENTS.md`.

By default, the one-line installer also attempts to install and configure the supporting tools used by this workflow:

- RTK, for compressed shell-command output and estimated token savings from `rtk gain`.
- Serena, for semantic code lookup/editing through Codex MCP.

RTK and Serena are intended to work together in every new coding session: RTK keeps shell output small, while Serena should be used for project activation, symbol overviews, definitions/references, diagnostics, and symbol-level edits before broad file reads.

RTK is not a fallback for unavailable Serena. It may help inspect logs or run independent checks, but partial text-search results do not establish the affected callers or dependencies. Restore Serena within authorization and verify the failed query; defer edits that depend on unresolved code relationships. See [RTK usage boundaries](RTK.md).

To skip dependency installation and only install this repository's files:

```bash
CODEX_TOKEN_DISCIPLINE_SKIP_DEPS=1 bash -c "$(curl -fsSL https://raw.githubusercontent.com/Yice-AI/yice-skills/main/codex-token-discipline/scripts/install.sh)"
```

## Skill vs Global Defaults

Installing a Codex skill and installing global defaults are related, but they are not the same thing.

A skill is like a manual Codex can open when the current request matches the skill description. This skill intentionally matches ordinary software-development tasks too, because token discipline should apply while reading, searching, editing, debugging, reviewing, building, and testing code, not only after the user asks about cost.

Global `AGENTS.md` instructions carry the shared discovery, project-selection, and recovery rules. `RTK.md` defines when output compression is appropriate and when more evidence is required. Reading less must not omit the code relationships or validation needed for the task.

That is why this repository ships both:

- `skills/codex-token-discipline/SKILL.md` for token-saving diagnosis and workflows.
- `scripts/install.sh` to install the skills, report command, `RTK.md`, and the managed global defaults in `~/.codex/AGENTS.md` (or the configured `CODEX_HOME`).

If you install only the skill, it is useful when triggered. If you run the one-line installer, new Codex conversations get the token-discipline rules by default.

## What It Installs

- `~/.codex/skills/codex-token-discipline/SKILL.md`
- `~/.codex/skills/codex-token-report/SKILL.md`
- `~/.codex/skills/caveman/SKILL.md`
- `~/.local/bin/codex-token-report`
- `RTK.md` in the Codex configuration directory; an existing copy is backed up before replacement.
- A marked `Global Token Discipline` block in `~/.codex/AGENTS.md`
- RTK, if it is missing and can be installed.
- Serena, if it is missing and can be installed.
- Serena MCP config through `codex mcp add serena`, falling back to `~/.codex/config.toml` only when the Codex CLI helper is unavailable.

The installer does not upload local data and does not modify project repositories.

## Usage

```bash
codex-token-report
codex-token-report --project
codex-token-report --days 14 --top 20 --large-events
codex-token-report --session 019ec265-0f07-7923-a09b-cabb3aac9481
```

Use `codex-token-report` to answer:

- How many tokens did Codex use recently?
- Which conversations are most expensive?
- How much wrapped command output did RTK reduce, and what token savings does it estimate?
- Which large events warrant investigation, without assuming that image counts alone establish their token cost?
- Is the current project better or worse than recent baseline?
- Which commands or events made one specific session expensive, without dumping raw rollout JSONL?

After installation, verify:

```bash
rtk gain
codex mcp get serena
codex-token-report --project --large-events
```

Do not infer that all old tasks are updated from one new connection. Test the actual connection that needs to resume work. For a missing language in an existing connection, Serena's native Dashboard can add the language service while it is running; verify the instance, project, saved configuration, and original query.

## Existing Installations

If you already have token-discipline rules in `~/.codex/AGENTS.md`, you usually do not need to uninstall this skill.

The skill and global rules are compatible:

- The discipline skill also applies to ordinary code tasks; reporting is requested only when relevant.
- The global rules keep everyday development sessions efficient.
- If the installer finds its marked block between `<!-- codex-token-discipline:start -->` and `<!-- codex-token-discipline:end -->`, rerunning it updates that block.
- If the installer sees existing token-discipline-like rules but no marked block, it leaves them unchanged to avoid duplicates.

If you previously wrote your own global rules and want full control, either keep your existing `AGENTS.md` and run the installer normally, or force the managed block:

```bash
CODEX_TOKEN_DISCIPLINE_FORCE_AGENTS=1 bash -c "$(curl -fsSL https://raw.githubusercontent.com/Yice-AI/yice-skills/main/codex-token-discipline/scripts/install.sh)"
```

## Notes

- RTK measures reductions in wrapped command output and estimates tokens from bytes. These are not exact model-token counts or billing savings. See [RTK's explanation](https://github.com/rtk-ai/rtk/blob/develop/docs/guide/resources/savings-explained.md).
- Serena usually does not expose saved-token counters. Describe verified reductions in repeated reads rather than inventing a savings percentage.
- Image counts and base64 size are diagnostic clues, not proof of the main token cost. Preserve the visual evidence required by the task.
- Codex rollout/session JSONL can contain huge single-line system prompts and encrypted reasoning. Do not inspect it with raw `cat`, `sed`, `head`, or `tail`; use `codex-token-report --session <thread-id>`.
- A visible tool is not supported by every language backend. Pyright does not implement `find_implementations`; its other verified symbol, reference, diagnostic, and editing operations remain useful. Use supported Serena queries for the required analysis and disclose any remaining gap. Do not automatically switch language services. See [the Pyright maintainer's answer](https://github.com/microsoft/pyright/discussions/10335).

## Installer checks

```bash
python3 -m unittest discover -s tests -v
```

These tests run the installer in disposable directories with local download fixtures and dependency installation disabled. They cover fresh installation, updates and repeat runs, preservation of personal instructions, and failed RTK-rule downloads. They do not modify the real Codex home or start Codex.
