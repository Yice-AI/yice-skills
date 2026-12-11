#!/usr/bin/env bash
set -euo pipefail

REPO="${CODEX_TOKEN_DISCIPLINE_REPO:-Yice-AI/yice-skills}"
REF="${CODEX_TOKEN_DISCIPLINE_REF:-main}"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
MAIN_SKILL_DIR="$CODEX_HOME/skills/codex-token-discipline"
REPORT_SKILL_DIR="$CODEX_HOME/skills/codex-token-report"
CAVEMAN_SKILL_DIR="$CODEX_HOME/skills/caveman"
BIN_DIR="$HOME/.local/bin"
RAW_BASE="https://raw.githubusercontent.com/$REPO/$REF/codex-token-discipline"
SKIP_DEPS="${CODEX_TOKEN_DISCIPLINE_SKIP_DEPS:-0}"
FORCE_AGENTS="${CODEX_TOKEN_DISCIPLINE_FORCE_AGENTS:-0}"
CURL_CONNECT_TIMEOUT="${CODEX_TOKEN_DISCIPLINE_CURL_CONNECT_TIMEOUT:-10}"
CURL_MAX_TIME="${CODEX_TOKEN_DISCIPLINE_CURL_MAX_TIME:-60}"
CURL_RETRY="${CODEX_TOKEN_DISCIPLINE_CURL_RETRY:-3}"
CURL_RETRY_DELAY="${CODEX_TOKEN_DISCIPLINE_CURL_RETRY_DELAY:-2}"

export PATH="$BIN_DIR:$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

download() {
  local path="$1"
  curl -fsSL \
    --connect-timeout "$CURL_CONNECT_TIMEOUT" \
    --max-time "$CURL_MAX_TIME" \
    --retry "$CURL_RETRY" \
    --retry-delay "$CURL_RETRY_DELAY" \
    --retry-all-errors \
    "$RAW_BASE/$path"
}

fetch_to_stdout() {
  local url="$1"
  curl -fsSL \
    --connect-timeout "$CURL_CONNECT_TIMEOUT" \
    --max-time "$CURL_MAX_TIME" \
    --retry "$CURL_RETRY" \
    --retry-delay "$CURL_RETRY_DELAY" \
    --retry-all-errors \
    "$url"
}

install_rtk() {
  if command -v rtk >/dev/null 2>&1 && rtk gain >/dev/null 2>&1; then
    echo "RTK already installed: $(rtk --version 2>/dev/null || echo detected)"
    return 0
  fi

  if command -v rtk >/dev/null 2>&1 && ! rtk gain >/dev/null 2>&1; then
    echo "Found an rtk command, but it does not support 'rtk gain'. It may be a different project named rtk." >&2
    echo "Skipping RTK auto-install to avoid overwriting an existing command." >&2
    return 0
  fi

  echo "Installing RTK..."
  fetch_to_stdout https://raw.githubusercontent.com/rtk-ai/rtk/master/install.sh | sh

  if command -v rtk >/dev/null 2>&1 && rtk gain >/dev/null 2>&1; then
    echo "RTK installed: $(rtk --version 2>/dev/null || echo detected)"
  else
    echo "RTK installation did not put 'rtk' on PATH. Add the install location to PATH, then verify with: rtk gain" >&2
  fi
}

install_uv() {
  if command -v uv >/dev/null 2>&1; then
    return 0
  fi

  echo "Installing uv for Serena..."
  if command -v brew >/dev/null 2>&1; then
    brew install uv
  else
    fetch_to_stdout https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  fi
}

install_serena() {
  if command -v serena >/dev/null 2>&1; then
    echo "Serena already installed: $(serena --version 2>/dev/null || echo detected)"
  else
    install_uv
    echo "Installing Serena..."
    uv tool install -p 3.13 serena-agent || uv tool install serena-agent
  fi

  local serena_cmd
  serena_cmd="$(command -v serena || true)"
  if [[ -z "$serena_cmd" && -x "$HOME/.local/bin/serena" ]]; then
    serena_cmd="$HOME/.local/bin/serena"
  fi

  if [[ -z "$serena_cmd" ]]; then
    echo "Serena installed, but 'serena' was not found on PATH. Add ~/.local/bin to PATH and configure MCP manually." >&2
    return 0
  fi

  if command -v codex >/dev/null 2>&1; then
    if codex mcp get serena >/dev/null 2>&1; then
      echo "Serena MCP already configured via Codex."
      return 0
    fi

    if codex mcp add serena -- "$serena_cmd" start-mcp-server --context=codex --project-from-cwd >/dev/null 2>&1; then
      echo "Serena MCP configured via Codex."
      return 0
    fi

    echo "codex mcp add failed; falling back to config.toml append." >&2
  fi

  local config_file tmp_file
  config_file="$CODEX_HOME/config.toml"
  touch "$config_file"
  if grep -q '^[[:space:]]*\[mcp_servers\.serena\]' "$config_file"; then
    local backup_file
    backup_file="$CODEX_HOME/backups_state/config-before-serena-mcp-$(date +%Y%m%d_%H%M%S).toml"
    mkdir -p "$(dirname "$backup_file")"
    cp "$config_file" "$backup_file"
    tmp_file="$(mktemp)"
    awk '
      /^\[mcp_servers\.serena\][[:space:]]*$/ {skip=1; next}
      skip == 1 && /^\[/ {skip=0}
      skip != 1 {print}
    ' "$config_file" > "$tmp_file"
    mv "$tmp_file" "$config_file"
    echo "Rewriting Serena MCP in $config_file (backup: $backup_file)"
  fi

  cat >> "$config_file" <<EOF

[mcp_servers.serena]
command = "$serena_cmd"
args = ["start-mcp-server", "--context=codex", "--project-from-cwd"]
EOF

  echo "Serena MCP configured in $config_file"
}

has_existing_token_discipline() {
  local agents_file="$1"
  grep -Eiq 'Global Token Discipline|RTK|rtk git|rtk grep|Serena|semantic lookup|narrow file ranges|old conversation|handoff|screenshots|base64' "$agents_file"
}

write_global_agents_block() {
  local agents_file="$1"
  local tmp_file

  if grep -q '<!-- codex-token-discipline:start -->' "$agents_file"; then
    tmp_file="$(mktemp)"
    awk '
      /<!-- codex-token-discipline:start -->/ {skip=1; next}
      /<!-- codex-token-discipline:end -->/ {skip=0; next}
      skip != 1 {print}
    ' "$agents_file" > "$tmp_file"
  elif [[ "$FORCE_AGENTS" == "1" ]] && grep -q '^# Global Token Discipline[[:space:]]*$' "$agents_file"; then
    tmp_file="$(mktemp)"
    awk '
      BEGIN {skip=0}
      /^# Global Token Discipline[[:space:]]*$/ {skip=1; next}
      skip == 1 && /^# / {skip=0}
      skip != 1 {print}
    ' "$agents_file" > "$tmp_file"
  elif [[ "$FORCE_AGENTS" != "1" ]] && has_existing_token_discipline "$agents_file"; then
    echo "Existing token-discipline-like rules found in $agents_file; leaving them unchanged."
    echo "Set CODEX_TOKEN_DISCIPLINE_FORCE_AGENTS=1 to append the managed block anyway."
    return 0
  else
    tmp_file="$(mktemp)"
    cp "$agents_file" "$tmp_file"
  fi

  cat >> "$tmp_file" <<'EOF'

<!-- codex-token-discipline:start -->
# Global Token Discipline

- Apply these rules during normal coding work. Do not wait for the user to mention tokens, cost, RTK, or Serena.
- Treat RTK and Serena as paired defaults: RTK controls shell output; Serena controls codebase exploration and symbol-level edits.
- Before substantive code exploration, discover the Serena tools in the full tool registry (including deferred tools), read `initial_instructions` once, and activate the actual repository/worktree by absolute path. A multi-repository parent directory or a repeated project name is not sufficient identification. Do not infer unavailability from the initially displayed tool list.
- Before first activation, compare the project's source languages with its Serena configuration. Automatic detection may select only the dominant language. For a new mixed-language project, use native `serena project create <absolute-path> --language <language>` with repeated `--language` flags before activation; for existing projects, preserve shared configuration and use authorized `.serena/project.local.yml` overrides where needed. A file edit or project reactivation does not prove that a running instance has loaded the new settings.
- If an existing instance is missing a configured language, first check Serena's native Dashboard language management, which can start the missing language service without restarting Codex. Obtain the current instance's address from its `open_dashboard` tool, verify the active absolute project path, and back up the project configuration before an authorized change. Native language management also saves configuration: compare its changes, preserve existing local overrides and unrelated work, and revert only proven incidental save changes. Retest the original failed symbol/reference query and project switching. Use a fresh connection when the setting cannot be updated live; do not generalize this language fix to every connection failure. Reference: https://oraios.github.io/serena/02-usage/040_workflow.html
- Use Serena for symbol overview, definitions, references, diagnostics, and suitable symbol edits. Verify a real symbol query and relevant references before relying on a project's semantic setup. On repository/worktree changes, activate the new path and verify its live languages; preserve the current target in task summaries and recheck it after resuming. Previously loaded projects may retain cached settings across activation.
- If Serena fails, distinguish missing session tools, connection/startup failure, wrong project/language, and a failed query. Inspect and repair the relevant local integration within authorization, then retry the failed query. For complex code tasks, RTK/text searches may assist diagnosis but do not replace required semantic navigation or count as completion. Continue independent authorized work; clearly report any unresolved blocker without claiming every project/session has been verified. Do not restart Codex or alter unrelated settings without authorization.
- Keep RTK applicability, invocation, and fallback rules in `RTK.md` in the same Codex configuration directory as this `AGENTS.md`; do not maintain a second command-rule list here.
- Prefer semantic lookup/editing tools before broad file reads when exploring or modifying code.
- Prefer narrow file ranges, symbol references, focused search results, and structured queries over whole-file or whole-repo dumps.
- Avoid reading generated files, build artifacts, lockfiles, large JSON, screenshots, or old conversation logs unless required.
- Never print raw Codex rollout/session JSONL, archived sessions, shell snapshots, or encrypted reasoning. Use `codex-token-report --session <thread-id>` for safe session audits.
- For UI work, prefer DOM checks and small cropped screenshots over full-page images.
- For cross-session continuity, use short handoff/context summaries instead of rereading old conversations.
- Keep progress updates and final replies concise while preserving decisions, changed files, verification, and blockers. Use compressed wording for routine updates.
<!-- codex-token-discipline:end -->
EOF

  mv "$tmp_file" "$agents_file"
  echo "Global token discipline block installed in $agents_file"
}

need curl

mkdir -p "$MAIN_SKILL_DIR/scripts" "$REPORT_SKILL_DIR" "$CAVEMAN_SKILL_DIR" "$BIN_DIR" "$CODEX_HOME"

if [[ "$SKIP_DEPS" != "1" ]]; then
  install_rtk
  install_serena
else
  echo "Skipping dependency installation because CODEX_TOKEN_DISCIPLINE_SKIP_DEPS=1"
fi

rtk_rules_tmp="$(mktemp)"
if ! download "RTK.md" > "$rtk_rules_tmp"; then
  rm -f "$rtk_rules_tmp"
  exit 1
fi
if [[ -e "$CODEX_HOME/RTK.md" ]]; then
  mkdir -p "$CODEX_HOME/backups_state"
  rtk_rules_backup="$(mktemp "$CODEX_HOME/backups_state/RTK-before-token-discipline-XXXXXX")"
  cp -p "$CODEX_HOME/RTK.md" "$rtk_rules_backup"
  echo "Existing RTK rules backed up to $rtk_rules_backup"
fi
mv "$rtk_rules_tmp" "$CODEX_HOME/RTK.md"

download "skills/codex-token-discipline/SKILL.md" > "$MAIN_SKILL_DIR/SKILL.md"
download "skills/codex-token-discipline/scripts/codex-token-report" > "$MAIN_SKILL_DIR/scripts/codex-token-report"
download "skills/codex-token-report/SKILL.md" > "$REPORT_SKILL_DIR/SKILL.md"
download "skills/caveman/SKILL.md" > "$CAVEMAN_SKILL_DIR/SKILL.md"
if [[ -e "$BIN_DIR/codex-token-report" && "$MAIN_SKILL_DIR/scripts/codex-token-report" -ef "$BIN_DIR/codex-token-report" ]]; then
  chmod 0755 "$BIN_DIR/codex-token-report"
else
  install -m 0755 "$MAIN_SKILL_DIR/scripts/codex-token-report" "$BIN_DIR/codex-token-report"
fi

AGENTS_FILE="$CODEX_HOME/AGENTS.md"
touch "$AGENTS_FILE"
write_global_agents_block "$AGENTS_FILE"

echo "Installed Codex Token Discipline."
echo "Main skill: $MAIN_SKILL_DIR"
echo "Report skill: $REPORT_SKILL_DIR"
echo "Caveman skill: $CAVEMAN_SKILL_DIR"
echo "Report command: $BIN_DIR/codex-token-report"
echo "Global instructions: $AGENTS_FILE"
echo "RTK usage rules: $CODEX_HOME/RTK.md"
echo
if command -v rtk >/dev/null 2>&1; then
  echo "RTK detected: $(rtk --version 2>/dev/null || echo yes)"
else
  echo "RTK not detected. The rules still help, but RTK command savings require RTK."
fi
if command -v serena >/dev/null 2>&1; then
  echo "Serena detected: $(serena --version 2>/dev/null || echo yes)"
else
  echo "Serena not detected. Semantic lookup savings require Serena MCP or another semantic tool."
fi
echo "Verify the current task has loaded the updated skill and rules. Existing Serena connections need their own project/language check."
