# 规则文件的写法

> 这里约定三样东西：脚本怎么调用，规则文件怎么写，哪些内容不检查。数据结构的完整说明见仓库 `docs/` 下的设计文档。

## 1. 脚本调用

只有一个脚本 `scripts/deai.py`，用 Python 3 标准库运行。

```
python3 scripts/deai.py scan <文件> [--profile auto|narrative|article|marketing|product] [--format text|human|json]
python3 scripts/deai.py verify <改前文件> <改后文件> [--changelog <改写清单.md|json>] [--profile auto|narrative|article|marketing|product] [--mode light|lean] [--format text|json]
python3 scripts/deai.py --selftest
```

| 参数 | 说明 |
|---|---|
| `scan` | 检查一个文件，输出检查报告 |
| `--profile` | 体裁。`auto` 表示由脚本根据内容判断，判断不了时按 `article` 处理，并在报告里写明 |
| `--format` | `text` 给程序读，每行一条结果；`human` 给人读，带规则名和改法；`json` 给脚本读 |
| `verify` | 对照改前改后两个文件，输出核对结果。改写清单支持 Markdown（`templates/changelog.md` 的表格）和 JSON 两种写法；给了 `--changelog` 时一并检查清单里的每处改动是否都能在原文里找到。`--profile` 不传时按改前文件的内容判断体裁 |
| `--mode` | `light`（默认）要求字数比值在 0.7 到 1.15 之间；`lean` 是精简模式，下限为 0.5 |
| `--selftest` | 用内置样例自检，不需要文件 |

退出码：

| 退出码 | 含义 |
|---|---|
| 0 | `scan`：没有「必须改」的命中；`verify`：核对通过；`--selftest`：通过 |
| 1 | `scan`：有「必须改」的命中；`verify`：核对不通过；`--selftest`：不通过 |
| 2 | 用法错误，或文件不存在 |

`scan` 读取的文件必须是 UTF-8 编码的纯文本或 Markdown。

## 2. 规则文件

规则放在 `scripts/rules/` 下，共三个文件。改规则只需要改文件，不需要改程序。

### 2.1 词和句式：`lexicon.tsv`

每行一条规则，各列之间用制表符分隔。以 `#` 开头的行是注释，会被忽略。

列的顺序固定为：

| 列 | 内容 | 示例 |
|---|---|---|
| 1 `id` | 编号，格式是「类别字母加三位序号」 | `B-001` |
| 2 `kind` | `phrase`（按文字匹配）或 `pattern`（按正则匹配） | `phrase` |
| 3 `category` | `narrative`、`expository`、`translation`、`usage`、`product` 之一 | `expository` |
| 4 `match` | 要匹配的文字；`pattern` 类型写正则表达式 | `值得注意的是` |
| 5 `severity` | `must`（必须改）、`suggest`（建议改）、`info`（提示） | `suggest` |
| 6 `scopes` | 适用体裁，用逗号分隔。体裁后面可以加「:严重程度」，在这个体裁下单独调整程度 | `article,marketing,product:info` |
| 7 `except` | 例外，可以留空。写「引号」表示命中在引号里时不报；写「术语表」表示命中属于保留词时不报；其他文字只是给人看的说明 | `在引号里` |
| 8 `why` | 为什么像 AI 或者为什么错 | 清嗓子式的铺垫，删掉不影响意思 |
| 9 `fix` | 改法建议，可以留空 | 直接删掉，从下一句开始 |
| 10 `source` | 出处 | `E1` 或网址 |
| 11 `status` | `active`（启用）、`needs-review`（待确认）、`retired`（停用） | `active` |

`needs-review` 的规则照常参与检查，只是提醒维护者：它的出处或判断标准还没有确认。`retired` 的规则不再参与检查，编号保留，不拿来给别的规则用。

编号的前缀和类别的对应关系：

| 前缀 | 类别 | 内容 |
|---|---|---|
| `A` | `narrative` | 叙事类口癖 |
| `B` | `expository` | 说明类口癖 |
| `C` | `translation` | 翻译腔和公文腔 |
| `D` | `usage` | 用词差错 |
| `E` | `product` | 产品文档用语 |
| `M` | 统计特征 | 见 2.2 |
| `J` | 模型判断 | 见 2.3 |

### 2.2 统计特征：`metrics.json`

每一项统计特征是一个对象，包含 `id`、`name`、统计方式 `compute`、参考阈值 `flag_when` 和 `limit`、适用体裁 `scopes`。统计方式只能取下面几种，新增统计方式才需要改程序：

| `compute` | 统计什么 | 参数 |
|---|---|---|
| `char_rate` | 某个字符或字符串每千字出现的次数 | `needle`、`per` |
| `sentence_cv` | 全文句子字数的离散程度；表格行不参与统计，不到指定句数时不统计 | `min_sentences` |
| `paragraph_cv` | 各段字数的离散程度；不到 3 段时不统计 | `min_paragraph_chars` |
| `parallel_clauses` | 连续几个小句用同一个字开头 | `openers`、`count` |

### 2.3 模型判断：`references/judgment.md`

需要读上下文才能确定的问题写成 `J` 类规则，由模型在检查和改写时阅读。每条包含编号、要找什么、怎么判断、正常的写法长什么样。`SKILL.md` 规定模型先读脚本报告，再按这份清单补充发现。

### 2.4 保留词：`glossary.tsv`

每行三项，用制表符分隔：词语、类型（`name` 专有名词、`domain` 业务术语、`preferred` 团队约定的说法）、说明。说明可以留空。

## 3. 不检查的部分

`scan` 跳过下面这些内容，不统计也不报告：

- 用三个反引号围起来的代码块，以及行内代码。
- 网址。
- HTML 注释，即 `<!--` 和 `-->` 之间的内容。
- 术语表里登记的词所在的命中。

## 4. 改写后必须核对的内容

`verify` 对照改前改后两个文件，逐项检查：

| 检查项 | 通过的条件 |
|---|---|
| 数字 | 两个文件里出现的数字及各自的出现次数完全一致 |
| 网址 | 完全一致 |
| 受保护的内容 | 书名号里的内容、引用行（以 `>` 开头），以及引号里 5 个字以上的内容（小说和脚本除外，因为对话是改写的主要对象），完全一致 |
| 否定 | 否定词（不、没、别、非、无、未、莫、勿）的总数没有减少 |
| 字数 | 比值在允许范围内 |
| 再次检查 | 对改后文件的检查报告里，「必须改」的命中为 0 |

任何一项不通过，`verify` 返回退出码 1，并在输出里列出具体是哪一项。
