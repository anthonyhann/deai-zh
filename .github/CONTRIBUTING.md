# 贡献指南

感谢你愿意一起把这件事做得更好。

这个项目最需要的帮助是补充规则：你在哪里看到了新的 AI 口癖，把它记下来，比改任何代码都有用。

## 三种参与方式

| 你想做什么 | 怎么做 |
|---|---|
| 报告一条新的 AI 口癖 | 用「提交 AI 口癖」议题模板，贴上例句和出处 |
| 这个词被误报了 | 用「Bug 反馈」议题模板，贴上被误报的句子，说明它为什么是正常写法 |
| 改规则、改脚本、改文档 | 提 PR，步骤见下面「提交改动」 |

## 本地开发

脚本只用 Python 标准库，不需要安装任何依赖。

```bash
python3 scripts/deai.py --selftest     # 内置样例自检
bash evals/run.sh                      # 自检、规则正反例、成对样例、配置检查
```

想自己试一试：

```bash
python3 scripts/deai.py scan examples/story-before.md --format human
python3 scripts/deai.py verify examples/story-before.md examples/story-after.md --changelog examples/story-changelog.md
```

## 增加一条规则

1. 在 `scripts/rules/lexicon.tsv` 里加一行。各列的含义见文件开头的注释和 `references/rule-format.md`。编号用所属类别的字母加下一个序号。
2. 在 `evals/rules/` 对应类别的文件里加一行测试，写一个正例和一个反例。反例写容易被误伤的正常用法，比如规则收了「旅程」，反例就写「用户旅程」。
3. 运行 `bash evals/run.sh`，确认新规则命中正例、不命中反例。

对新增规则的要求：

- **写明出处。** 公开文章、论文或者你自己的观察都可以。凭经验加入的条目把 `status` 写成 `needs-review`。
- **只针对写法。** 一条规则描述的是某种写法，不针对使用这种写法的人，也不针对某种方言、口音或地域的表达。带有嘲讽或歧视意味的条目不会被合并。
- **给出能用的改法。** `fix` 一栏写清楚可以怎么改，或者说明改写方向。
- **考虑体裁。** 同一个写法在小说里和在产品文档里问题不同，用 `scopes` 列写明适用范围。

## 改脚本

- 只用 Python 标准库，不引入第三方依赖。
- 保持三种输出格式（`text`、`human`、`json`）和退出码（0、1、2）的约定，别人可能在脚本里调用它。
- `json` 输出的结构要和 `docs/contracts/report.schema.json` 一致，改了结构就同步改这个文件。
- 新增功能要有对应的回归用例，加到 `evals/run.sh` 里。

## 提交改动

提交之前运行：

```bash
python3 scripts/deai.py --selftest
bash evals/run.sh
```

两条都要通过。PR 模板里有一份清单，照着勾选就可以。

## 更新截图和动图

README 里的截图和动图由 `docs/make_images.py` 根据真实的命令输出生成，需要 Pillow：

```bash
python3 docs/make_images.py
```

改了输出格式之后重新运行一次，把新图片一起提交。
