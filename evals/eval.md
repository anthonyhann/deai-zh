# zh-deai 评估入口

> 规则语义见 [`../SKILL.md`](../SKILL.md)；本文件只定义回归入口。

## 脚本回归

在 skill 根目录运行：

```bash
bash evals/run.sh
```

期望 `EVAL RUN PASS`。覆盖脚本自检、规则正反例（每条规则都要命中正例、不误伤反例）、成对样例（改前标得出来、改后干净、核对通过）、人写样例不误报、文件不存在时的退出码、行为用例清单与设计源是否一致、说明文档的死链。

## 行为回归

```bash
skill-up validate evals/eval.yaml && skill-up run evals/eval.yaml
```

4 个用例，覆盖四件事：

| 用例 | 验证什么 |
|---|---|
| `check-narrative` | 检查一篇小说片段：给出结论和数量，按类别列命中，并补充需要读上下文判断的问题 |
| `rewrite-narrative` | 改写小说片段：只改标出来的地方，数字保留，拿不准的列为需要确认，核对通过 |
| `rewrite-product` | 改写产品文档：数字和日期保留，核对通过 |
| `check-human-no-overflag` | 检查一篇人写的文字：如实报告没有命中，不为了凑数硬找问题 |

行为用例需要本机安装 skill-up，以及一个 AI 命令行工具。评测脚本 `scripts/run-agent.sh` 默认调用 Claude Code 的命令行 `claude`，换别的工具时设置环境变量 `SKILLUP_CLAUDE_CMD`。

## 样例文件

- `fixtures/narrative-before.md`、`narrative-after.md`、`narrative-changelog.md`：小说片段的改前、改后和改写清单。
- `fixtures/product-before.md`、`product-after.md`、`product-changelog.md`：产品文档的改前、改后和改写清单。
- `fixtures/human-written-sample.md`：人写的文字，用来检查会不会误报。
- `rules/*.jsonl`：每条规则的正例和反例，由 `check_rules.py` 运行。
