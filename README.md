<div align="center">

<img src="docs/images/hero.png" alt="改前改后对比：左边的小说片段里，脚本标出了 8 处 AI 口癖，用红色底纹表示；右边是改写后的结果" width="880">

# deai-zh

### 中文去 AI 味：把文字里的机器味洗掉，原意不动

[![CI](https://github.com/anthonyhann/deai-zh/actions/workflows/ci.yml/badge.svg)](https://github.com/anthonyhann/deai-zh/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![rules](https://img.shields.io/badge/规则库-177%20条词句%20%2B%205%20项整体特征%20%2B%2013%20条上下文判断-3fb950)](#-规则库)
[![python](https://img.shields.io/badge/Python-3.9%2B-3776ab?logo=python&logoColor=white)](scripts/deai.py)
[![deps](https://img.shields.io/badge/依赖-零-brightgreen)](scripts/deai.py)

[安装](#-安装) · [动图演示](#-动图演示) · [使用方法](#-使用方法) · [它能做什么](#-它能做什么) · [规则库](#-规则库) · [参与](#-参与)

</div>

AI 写出来的中文有一股味道。小说里的人靠心跳和手指出场，开口就是「慢点吃，没人和你抢」；文章用「值得注意的是」开头，用「总而言之」收尾；需求文档里全是「闭环」「对齐」「合理」。

**deai-zh** 按一套带出处的规则把这股味道标出来，改写时只动标出来的地方，改完再核对一遍原意有没有变。

- **在 AI 助手里用**：`npx skills add anthonyhann/deai-zh` 装进你的 AI 助手，然后说一句「用 deai-zh 改写这篇文章」。助手先检查、再改写、最后核对，交给你改写稿、改动清单和核对结果。
- **在命令行里用**：一条命令出检查报告，不需要 AI，也不需要安装任何依赖。

## 🎬 动图演示

### 检查一篇小说片段

一条命令，报告逐行列出每一处口癖：在哪一行、原文是什么、为什么读起来像 AI、建议怎么改。

<img src="docs/images/scan.gif" alt="动图：输入检查命令后，终端里逐行出现检查报告，标出 8 处建议修改的口癖" width="880">

### 改写之后核对

核对脚本对照改前改后两个文件，检查数字、网址、引文、否定词和字数有没有变，并对改写稿再检查一次。前半段是核对通过；后半段把原文里的「37 块钱」改成了「87 块钱」，核对立刻报出「数字前后不一致」。

<img src="docs/images/verify.gif" alt="动图：先演示改写后核对通过，再演示改动一个数字之后核对不通过" width="880">

### 在 AI 助手里使用

装好 skill 之后，直接对助手说 `/deai` 或 `/deai-check`。下面是对话的示意，回复里的内容取自仓库的示例文件和真实的检查结果。

<img src="docs/images/assistant.gif" alt="动图：在 AI 助手里输入 /deai 改写小说片段，助手给出改写稿位置、改动数量和核对结果；再输入 /deai-check 检查一段需求说明，助手列出必须改的地方" width="760">

## ✨ 它能做什么

| 能力 | 说明 |
| --- | --- |
| 标出 AI 口癖 | 规则库里有 177 条词句规则，覆盖小说、文章、营销文案、产品文档 |
| 纠正常见用词差错 | 错别字、易混词、多余的搭配，例如「帐号」「截止 3 月 1 日」「凯旋归来」 |
| 按体裁区别对待 | 同一句话，在小说里和在产品文档里严重程度不同。四种体裁可以指定，也可以让脚本判断 |
| 统计整体特征 | 破折号密度、冒号密度、句子长短、段落长短、排比，提示那些单看一句看不出、通篇才明显的问题 |
| 补充需要读上下文的判断 | 空话、伪洞察、每段结尾都升华，这类问题脚本查不出来，由 AI 助手按一份 13 条的清单补充 |
| 只改标出来的地方 | 没有命中的句子一个字不动；数字、网址、术语、引文、否定词保持不变 |
| 改写后核对 | 脚本对照改前改后，发现改坏了就报错，例如数字变了、否定词少了、整句被误删 |
| 规则即数据 | 规则放在文本文件里，带编号、分类、适用体裁和出处。增删规则不用改程序 |

下面是一份产品文档的完整检查报告。「涉及到」「帐号」被标为必须改，箭头串成的一长串被标为提示。

<img src="docs/images/report-prd.png" alt="截图：检查一份产品文档的完整报告，标出用词差错 2 处、产品文档用语 1 处、翻译腔 1 处、说明类口癖 1 处" width="880">

## 🚀 安装

### 一条命令装进所有助手

```bash
npx skills add anthonyhann/deai-zh
```

这是 [skills](https://github.com/vercel-labs/skills) 的官方安装器。它会检测本机装了哪些 AI 助手，再让你选择装到哪几个。支持 Claude Code、Codex、Cursor、OpenCode、OpenClaw、Gemini CLI、GitHub Copilot 等六十多种助手。需要 Node.js 22.20 或更高版本。

```bash
npx skills add anthonyhann/deai-zh -g          # 装到用户目录，所有项目都能用
npx skills add anthonyhann/deai-zh@v1.0.0 -g    # 安装指定的版本
```

它还不支持 CatPaw。需要 CatPaw，或者本机没有 Node.js，用下面的安装脚本。

### 用安装脚本

```bash
curl -fsSL https://raw.githubusercontent.com/anthonyhann/deai-zh/main/install.sh | bash
```

脚本先调用上面的官方安装器，再把 CatPaw 补上。本机没有 Node.js，或者官方安装器没有完成时，脚本改为直接下载仓库的压缩包，装进常见助手的 skills 目录。

| 想做什么 | 命令 |
| --- | --- |
| 先看看会做什么 | `curl -fsSL https://raw.githubusercontent.com/anthonyhann/deai-zh/main/install.sh \| bash -s -- --dry-run` |
| 只装到某几个助手 | `bash install.sh --agents claude-code,codex,catpaw` |
| 装到当前项目 | `bash install.sh --project` |
| 复制文件，不建立链接 | `bash install.sh --copy` |

把脚本保存到本地以后，直接用 `bash install.sh 选项` 的写法。

### 手工放进 skills 目录

```bash
# Claude Code
git clone https://github.com/anthonyhann/deai-zh.git ~/.claude/skills/deai-zh

# Codex
git clone https://github.com/anthonyhann/deai-zh.git ~/.codex/skills/deai-zh

# CatPaw
git clone https://github.com/anthonyhann/deai-zh.git ~/.catpaw/skills/deai-zh

# OpenClaw
git clone https://github.com/anthonyhann/deai-zh.git ~/.openclaw/skills/deai-zh
```

其他支持 `SKILL.md` 的工具，放进它约定的 skills 目录即可。目录位置以你所用工具的说明为准。

### 只用命令行

```bash
git clone https://github.com/anthonyhann/deai-zh.git
cd deai-zh
python3 scripts/deai.py scan examples/story-before.md --format human
```

需要 Python 3.9 或更高版本。脚本只用标准库，不需要安装任何东西。

## 📖 使用方法

### 在 AI 助手里

| 你想做什么 | 怎么说 | 会得到什么 |
| --- | --- | --- |
| 改写一篇文章 | `/deai 改写 这篇文章.md` | 改写稿（另存为新文件）、改写清单、核对结果 |
| 只检查，不改写 | `/deai-check 看看这段话：……` | 一份检查报告，每一处命中都带行号、原因和改法 |

改写时助手遵守这几条规矩：

1. 只改标出来的地方，没有命中的句子不动。
2. 数字、网址、专有名词、业务术语、引用的原话、否定词，改写前后保持不变。
3. 每一处改动都写进改写清单，注明依据的规则和改动类型。
4. 原文意思拿不准的不改，单独列出来请你确认。

### 在命令行里

```bash
# 检查一个文件，输出给人看的报告
python3 scripts/deai.py scan 文章.md --format human

# 指定体裁：narrative 小说和脚本 ｜ article 文章 ｜ marketing 营销文案 ｜ product 产品文档
python3 scripts/deai.py scan 需求文档.md --profile product --format human

# 改写之后核对
python3 scripts/deai.py verify 改前.md 改写稿.md --changelog 改写清单.md
```

| 项目 | 说明 |
| --- | --- |
| 输出格式 | `human` 给人读，带原因和改法；`text` 每行一条，给程序读；`json` 结构化结果，结构见 [docs/contracts](docs/contracts/report.schema.json) |
| 退出码 | `0` 没有必须改的地方，或核对通过；`1` 有必须改的地方，或核对不通过；`2` 用法错误 |
| 体裁 | 不传 `--profile` 时，脚本按内容判断，判断不了时按文章处理 |

仓库的 `examples/` 目录里有一组小说片段和一组产品文档，各有改前、改后和改写清单，可以直接拿来试：

```bash
python3 scripts/deai.py scan examples/prd-before.md --profile product --format human
python3 scripts/deai.py verify examples/prd-before.md examples/prd-after.md --changelog examples/prd-changelog.md
```

### 增加一条规则

1. 在 `scripts/rules/lexicon.tsv` 里加一行，写明匹配内容、严重程度、适用体裁、说明和出处。
2. 在 `evals/rules/` 对应类别的文件里加一行测试，写一个正例和一个反例。
3. 运行 `bash evals/run.sh`，确认新规则命中正例、不误伤反例。

有的词是你们的正式名称，不想被标出来，把它登记到 `scripts/rules/glossary.tsv`。

规则文件的完整写法见 [references/rule-format.md](references/rule-format.md)。

## 🧭 它是怎么工作的

```text
一段文字
   │
   ├─ ① 脚本检查      按规则匹配词句，统计整体特征，输出带行号的命中清单
   │
   ├─ ② 助手补充判断  按 13 条清单读一遍原文，找出需要上下文才能确定的问题
   │
   ├─ ③ 按规矩改写    只改标出来的地方，每处改动记进改写清单
   │
   └─ ④ 核对          对照改前改后，检查数字、网址、引文、否定词、字数，再检查一遍改写稿
```

检查分两层，是因为两类问题性质不同。能用文字匹配和统计查出来的，交给脚本：结果稳定，每次运行都一样，可以做回归测试。空话和伪洞察要读上下文才判断得了，交给 AI 助手。

改写之后的核对是固定步骤。它查不出意思上的细微变化，但能拦住最常见的改坏方式：数字被改、整句被删、否定被写反。

目录结构：

```text
deai-zh/
├── install.sh               一条命令装进本机已经安装的 AI 助手
├── SKILL.md                 入口：命令、体裁、检查步骤、改写的规矩
├── scripts/
│   ├── deai.py              检查、核对、自检
│   └── rules/
│       ├── lexicon.tsv      词句规则（177 条）
│       ├── metrics.json     整体特征（5 项）
│       └── glossary.tsv     保留词
├── references/
│   ├── judgment.md          需要读上下文判断的 13 条问题
│   ├── rewrite.md           每一类怎么改，附改前改后的例子
│   ├── product-doc.md       产品文档里的自造术语、元话语和含糊说法
│   ├── rule-format.md       规则文件的写法
│   └── sources.md           规则的出处
├── templates/               检查报告和改写清单的骨架
├── examples/                小说片段和产品文档的改前、改后、改写清单
├── evals/                   规则正反例、成对样例、回归脚本、行为用例
└── docs/                    设计文档、调研记录、README 用的图片
```

## 📚 规则库

| 类别 | 条数 | 收了什么 | 例子 |
| --- | --- | --- | --- |
| 叙事类口癖 | 43 | 用身体反应代替情绪、环境映射内心、克制又工整的台词、点明主题 | 「心跳漏了一拍」「空气仿佛凝固」「这笔账，先记着」「他拿了一支烟，没抽」 |
| 说明类口癖 | 56 | 清嗓子式的铺垫、排序词、二元句式、万能开场、升华结尾、商业套话 | 「值得注意的是」「首先」「其次」「不是……而是……」「赋能」「抓手」「闭环」 |
| 翻译腔和公文腔 | 12 | 名词化的动词、「被……所……」、没有信息的公文腔 | 「进行优化」「被这部电影所感动」「旨在」 |
| 用词差错 | 32 | 错别字、易混词、多余的搭配 | 「帐号」「截止 3 月 1 日」「涉及到」「凯旋归来」 |
| 产品文档用语 | 34 | 自造术语、元话语、含糊的说法、过程话 | 「不变量」「本文将介绍」「合理」「适当」「尽量」 |

每条规则有三种严重程度：

| 程度 | 含义 | 改写时 |
| --- | --- | --- |
| 必须改 | 明确的错别字、多余的字或错误用法 | 直接改 |
| 建议改 | 读起来像 AI 的写法 | 结合语境改；不改要写明原因 |
| 提示 | 单独出现问题不大，密集出现才有 AI 味 | 可以不改 |

规则来自公开的盘点文章、论文和《咬文嚼字》等编校资料，出处逐条记在 [references/sources.md](references/sources.md)。其中 41 条是整理规则时凭经验加入的，还没有找到公开出处，状态标为待确认。

## ⚠️ 局限

- **它不是 AI 检测器。** 报告里的分数只用来对比同一篇文字的改前改后，不能用来判断一段文字是不是 AI 写的。
- **换了说法的口癖查不出来。** 脚本按文字和句式匹配。「行，我认」被改成「成，我认了」，脚本不会再报告。所以改写之后还要通读一遍。
- **会有误报和漏报。** 规则库不是穷尽的，人写的文字也可能被标出口癖。被误报的词可以登记到 `glossary.tsv`。
- **统计特征的参考值还需要校准。** 这五项只用少量文档试过，目前只在情况很明显时提示。
- **只处理简体中文。**

## 🧪 测试

```bash
python3 scripts/deai.py --selftest     # 内置样例自检
bash evals/run.sh                      # 自检、177 条规则的正反例、成对样例、配置检查
```

每次推送和每个 PR 都会在 Python 3.9、3.12、3.13 上运行这些测试，并检查 JSON 输出和公开的接口约定是否一致。

## 🙋 参与

最需要的帮助是补充规则。你在哪里看到了新的 AI 口癖，可以用「提交 AI 口癖」的议题模板告诉我们，贴上例句和出处就可以。

- [贡献指南](.github/CONTRIBUTING.md)：怎么加规则、怎么改脚本、提交前要跑哪些测试
- [行为准则](CODE_OF_CONDUCT.md)
- [安全策略](SECURITY.md)：数据与隐私、已知限制、怎么报告安全问题
- [更新日志](CHANGELOG.md)

## 📄 许可与致谢

本项目采用 [MIT 许可](LICENSE)。

立项时参考了这些工作，规则库的条目尽量注明了出处：

- [MrGeDiao/shuorenhua](https://github.com/MrGeDiao/shuorenhua) 和 [tentenco/shuorenhua-zh-tw](https://github.com/tentenco/shuorenhua-zh-tw)：先划定可改的范围、列出必须保留的内容，改完逐条列出改动。本项目改写流程里的核对思路来自它们。
- [hongcha1101/de-aigc-ch](https://github.com/hongcha1101/de-aigc-ch)：中文 AI 写作特征的整理和检测脚本，整体特征的参考值参考了它给出的数值。
- StoryScope 论文（[arXiv 2604.03136](https://arxiv.org/abs/2604.03136)）：对 AI 写的故事和人所写故事的比较，叙事类规则的分类依据。
- 《咬文嚼字》历年「十大语文差错」、《新华日报》的编校差错盘点等公开资料：用词差错类规则的来源。

调研的完整记录见 [docs/research.md](docs/research.md)，设计上的取舍见 [docs/design.md](docs/design.md)。
