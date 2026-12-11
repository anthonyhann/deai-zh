#!/usr/bin/env bash
# deai-zh 安装脚本：一条命令把 skill 装进本机已经安装的 AI 助手。
#
# 用法：
#   curl -fsSL https://raw.githubusercontent.com/anthonyhann/deai-zh/main/install.sh | bash
#   bash install.sh [--agents 名称,名称] [--project] [--copy] [--tag 版本号] [--no-npx] [--dry-run]
#
# 做法：
#   1. 调用官方安装器 npx skills。它会发现本机装了哪些助手，把 skill 装进各个助手的 skills 目录。
#   2. 把 CatPaw 补上。官方安装器还不支持它，这一步单独处理。
# 本机没有 Node.js，或者官方安装器没有装上时，改为直接下载仓库的压缩包，装进常见助手的 skills 目录。
#
# 选项：
#   --agents 名称,名称   只装到指定的助手。名称见下面的表格，例如 claude-code,codex,catpaw
#   --project            装到当前项目，而不是装到用户目录（默认装到用户目录，所有项目都能用）
#   --copy               复制文件，而不是建立链接
#   --tag 版本号         安装指定的版本，例如 v1.0.0
#   --no-npx             不调用官方安装器，直接下载压缩包安装
#   --dry-run            只显示会做什么，不实际安装
#
# 想从自己的分支或本地目录安装，用环境变量 ZH_DEAI_SOURCE 指定来源，例如 ZH_DEAI_SOURCE=./deai-zh bash install.sh
set -euo pipefail

OWNER="anthonyhann"
REPO="deai-zh"
SKILL="deai-zh"
SOURCE="${ZH_DEAI_SOURCE:-$OWNER/$REPO}"
REF="main"
AGENTS=""
PROJECT=0
COPY=0
DRY=0
USE_NPX=1

# 各助手的名称、判断是否已安装的目录、全局 skills 目录、项目内的 skills 目录。
# 名称和目录来自官方安装器的文档（vercel-labs/skills 的 docs/agents.md）。
AGENTS_TABLE="
claude-code|.claude|~/.claude/skills|.claude/skills
codex|.codex|~/.agents/skills|.agents/skills
cline|.cline|~/.agents/skills|.agents/skills
cursor|.cursor|~/.cursor/skills|.agents/skills
opencode|.config/opencode|~/.config/opencode/skills|.agents/skills
gemini-cli|.gemini|~/.gemini/skills|.agents/skills
github-copilot|.copilot|~/.copilot/skills|.agents/skills
amp|.config/agents|~/.config/agents/skills|.agents/skills
goose|.config/goose|~/.config/goose/skills|.agents/skills
openclaw|.openclaw|~/.openclaw/skills|skills
catpaw|.catpaw|~/.catpaw/skills|.catpaw/skills
hermes-agent|.hermes|~/.hermes/skills|.hermes/skills
kiro-cli|.kiro|~/.kiro/skills|.kiro/skills
qwen-code|.qwen|~/.qwen/skills|.qwen/skills
windsurf|.codeium/windsurf|~/.codeium/windsurf/skills|.windsurf/skills
kilo|.kilo|~/.kilo/skills|.agents/skills
roo|.roo|~/.roo/skills|.roo/skills
iflow-cli|.iflow|~/.iflow/skills|.iflow/skills
crush|.config/crush|~/.config/crush/skills|.crush/skills
"

usage() {
  sed -n '2,/^set -euo pipefail/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
  case "$1" in
    --agents) AGENTS="$2"; shift 2 ;;
    --project) PROJECT=1; shift ;;
    --copy) COPY=1; shift ;;
    --tag) REF="$2"; shift 2 ;;
    --no-npx) USE_NPX=0; shift ;;
    --dry-run) DRY=1; shift ;;
    -h | --help) usage; exit 0 ;;
    *) echo "不认识的参数：$1"; echo; usage; exit 2 ;;
  esac
done

say() { printf '%s\n' "$*"; }
run() {
  if [ "$DRY" = 1 ]; then
    say "  将执行：$*"
  else
    "$@"
  fi
}

# 把 ~/xxx 这样的写法展开成实际的目录
expand() {
  case "$1" in
    "~/"*) printf '%s/%s\n' "$HOME" "${1#\~/}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

# 从表格里取出一行：名称、检测目录、全局目录、项目内目录
agent_row() {
  printf '%s\n' "$AGENTS_TABLE" | awk -F'|' -v n="$1" '$1 == n {print $2 "|" $3 "|" $4; exit}'
}

is_detected() { [ -d "$HOME/$(agent_row "$1" | cut -d'|' -f1)" ]; }

skills_dir() { # $1 = 助手名称
  if [ "$PROJECT" = 1 ]; then
    printf '%s/%s\n' "$PWD" "$(agent_row "$1" | cut -d'|' -f3)"
  else
    expand "$(agent_row "$1" | cut -d'|' -f2)"
  fi
}

# ---------------- 1. 官方安装器 ----------------

OFFICIAL=""
for a in ${AGENTS//,/ }; do
  [ "$a" = "catpaw" ] || OFFICIAL="$OFFICIAL $a"
done

NPX_OK=0
if [ "$USE_NPX" = 1 ] && { [ -z "$AGENTS" ] || [ -n "$OFFICIAL" ]; }; then
  if command -v npx >/dev/null 2>&1; then
    ARGS=(skills add "$SOURCE" --skill "$SKILL" -y -q)
    [ "$PROJECT" = 0 ] && ARGS+=(-g)
    [ "$COPY" = 1 ] && ARGS+=(--copy)
    [ -n "$OFFICIAL" ] && ARGS+=(-a $OFFICIAL)
    say "第 1 步：调用官方安装器 npx skills"
    if [ "$DRY" = 1 ]; then
      say "  将执行：npx -y ${ARGS[*]}"
    elif npx -y "${ARGS[@]}"; then
      NPX_OK=1
      say "  完成。"
    elif [ -n "$OFFICIAL" ]; then
      say "官方安装器没有装上。请检查网络，或者去掉 --agents 里的名称后重试。" >&2
      exit 1
    else
      say "  官方安装器没有完成，可能是没有检测到助手，也可能是网络原因。改为直接下载压缩包安装。" >&2
    fi
  else
    say "本机没有 npx（需要 Node.js 22.20 或更高版本），改为直接下载压缩包安装。"
  fi
else
  say "第 1 步：跳过官方安装器"
fi

# 把一个目录链接或复制到目标位置
place() { # $1 = 来源目录，$2 = 目标目录
  if [ "$COPY" = 0 ]; then
    rm -rf "$2"
    mkdir -p "$(dirname "$2")"
    ln -s "$1" "$2"
    say "  已链接：$2"
  else
    rm -rf "$2"
    mkdir -p "$2"
    cp -R "$1/." "$2"
    say "  已复制：$2"
  fi
}

# ---------------- 2. 补上官方安装器没有覆盖到的助手 ----------------

# 需要本脚本处理的助手：
#   官方安装器装好了，只补 CatPaw；指定了 --agents 就按指定的来；否则是本机检测到的全部助手
TARGETS=""
if [ "$NPX_OK" = 1 ]; then
  TARGETS="catpaw"
elif [ -n "$AGENTS" ]; then
  TARGETS="$AGENTS"
else
  for a in $(printf '%s\n' "$AGENTS_TABLE" | awk -F'|' 'NF {print $1}'); do
    is_detected "$a" && TARGETS="$TARGETS $a"
  done
fi
TARGETS="$(printf '%s\n' $TARGETS | sort -u | tr '\n' ' ')"

if [ -z "${TARGETS// /}" ]; then
  say "没有检测到已安装的助手。用 --agents 指定助手名称，例如 --agents claude-code,catpaw"
  exit 1
fi
say "第 2 步：处理 ${TARGETS}"

# 通用目录：官方安装器把 skill 放在这里，其他助手链接到这里。本脚本直接下载时也这样做。
if [ "$PROJECT" = 1 ]; then
  CANON="$PWD/.agents/skills/$SKILL"
else
  CANON="$HOME/.agents/skills/$SKILL"
fi

# 来源目录：官方安装器装好的那一份、本地目录，或者下载得到的压缩包
SRC=""
if [ "$DRY" = 0 ]; then
  if [ "$NPX_OK" = 1 ] && [ -d "$CANON" ]; then
    SRC="$CANON"
  elif [ -d "$SOURCE" ]; then
    SRC="$SOURCE"
    say "  使用本地目录：$SRC"
  else
    TMP="$(mktemp -d)"
    trap 'rm -rf "$TMP"' EXIT
    case "$REF" in
      v*) GIT_REF="refs/tags/$REF" ;;
      *) GIT_REF="refs/heads/$REF" ;;
    esac
    say "  下载 ${SOURCE}（${REF}）"
    DOWNLOADED=0
    for url in "https://codeload.github.com/$OWNER/$REPO/tar.gz/$GIT_REF" \
               "https://github.com/$OWNER/$REPO/archive/$GIT_REF.tar.gz" \
               "https://api.github.com/repos/$OWNER/$REPO/tarball/$REF"; do
      if curl -fsSL --retry 2 --max-time 180 "$url" 2>/dev/null | tar -xz -C "$TMP" 2>/dev/null && [ -d "$TMP"/*/ ]; then
        DOWNLOADED=1
        break
      fi
    done
    [ "$DOWNLOADED" = 1 ] || { say "下载失败，请检查网络后重试。" >&2; exit 1; }
    SRC="$(cd "$TMP"/*/ && pwd)"
    if [ "$COPY" = 0 ]; then
      rm -rf "$CANON"                      # 临时目录退出时会被清掉，所以先放进通用目录，再从那里链接
      mkdir -p "$(dirname "$CANON")"
      cp -R "$SRC/." "$CANON"
      SRC="$CANON"
    fi
  fi
  [ -f "$SRC/SKILL.md" ] || { say "来源目录里没有 SKILL.md：$SRC" >&2; exit 1; }
fi

for a in $TARGETS; do
  row="$(agent_row "$a")"
  [ -n "$row" ] || { say "不认识的助手名称：${a}。可用的名称见脚本开头的表格。" >&2; exit 2; }
  dest="$(skills_dir "$a")/$SKILL"
  if [ "$DRY" = 1 ]; then
    say "  将安装到：$dest"
  elif [ "$dest" = "$SRC" ]; then
    say "  已安装：$dest"
  else
    place "$SRC" "$dest"
  fi
done

if [ "$DRY" = 1 ]; then
  say "以上是预演，没有实际安装。"
  exit 0
fi

say ""
say "安装完成。打开助手，对它说「用 deai-zh 改写这篇文章」或者「/deai-check 看看这段话」。"
say "助手没有发现这个 skill 时，重启一次助手再试。"
