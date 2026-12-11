#!/usr/bin/env bash
# deai-zh 评估 runner：脚本自检 + 规则正反例 + 成对样例 + 人写样例 + 行为用例配置与死链检查。
# 用法：bash evals/run.sh （在 skill 根目录执行；需 python3）
set -u
cd "$(dirname "$0")/.."
S=scripts/deai.py
r=0

t() { # t <名称> <期望: 0|1> <实际退出码>
  if [ "$2" = "$3" ]; then echo "[PASS] $1（exit=$3）"; else echo "[FAIL] $1 期望 exit=$2 实际 exit=$3"; r=1; fi
}

python3 "$S" --selftest > /dev/null 2>&1; t "用例1 脚本自检（内置样例）" 0 $?
python3 evals/check_rules.py > /dev/null 2>&1; t "用例2 规则正反例（每条规则命中正例、不误伤反例）" 0 $?

# 用例3~7：成对样例。改前应标出口癖，改后应干净且核对通过；人写的文字不应有命中
python3 - <<'PY'
import importlib.util, pathlib, sys
spec = importlib.util.spec_from_file_location('deai', 'scripts/deai.py'); d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
rd = pathlib.Path('evals/fixtures')
def text(n): return (rd / n).read_text(encoding='utf-8')
res = []
nb = d.scan_text(text('narrative-before.md'), 'narrative')
keys = ('慢点吃', '这笔账', '声音没抖', '睡吧', '你去', '这句话', '破案了', '行，我认', '比之前', '没抽', '低吼', '理智的弦', '心跳漏了一拍')
res.append(('用例3 叙事样例改前标出 13 类口癖', sum(1 for k in keys if any(k in f['match'] for f in nb['findings'])) == 13))
na = d.scan_text(text('narrative-after.md'), 'narrative')
res.append(('用例4 叙事样例改后没有命中', not na['findings']))
v = d.verify_texts(text('narrative-before.md'), text('narrative-after.md'), 'narrative', 'light', d.parse_changelog(str(rd / 'narrative-changelog.md')))
res.append(('用例5 叙事样例核对通过（含改写清单）', v['pass']))
pb = d.scan_text(text('product-before.md'), 'product')
res.append(('用例6 产品文档样例改前有必须改的命中', pb['summary']['must'] >= 2 and pb['summary']['suggest'] >= 3))
pa = d.scan_text(text('product-after.md'), 'product')
v = d.verify_texts(text('product-before.md'), text('product-after.md'), 'product', 'light', d.parse_changelog(str(rd / 'product-changelog.md')))
res.append(('用例7 产品文档样例改后干净且核对通过', not pa['findings'] and v['pass']))
hh = d.scan_text(text('human-written-sample.md'), 'article')
res.append(('用例8 人写的文字没有被误报', hh['summary']['must'] == 0 and hh['summary']['suggest'] == 0))
bad = 0
for name, ok in res:
    print('[PASS]' if ok else '[FAIL]', name)
    if not ok:
        bad = 1
sys.exit(bad)
PY
[ $? -eq 0 ] || r=1

# 用例9：用错文件时给出用法错误（exit 2）
python3 "$S" scan evals/fixtures/__not_exist__.md > /dev/null 2>&1; t "用例9 文件不存在时 exit 2" 2 $?

# 用例10：行为用例清单、设计源和用例文件一一对应；说明文档没有死链
python3 - <<'PY'
import json, pathlib, re, sys
bad = 0
ids = [pathlib.Path(p).stem for p in re.findall(r'- (evals/cases/[\w-]+\.yaml)', pathlib.Path('evals/eval.yaml').read_text(encoding='utf-8'))]
for i in ids:
    if not pathlib.Path('evals/cases', i + '.yaml').exists():
        print('[FAIL] eval.yaml 里的用例文件不存在：', i); bad = 1
real = sorted(p.stem for p in pathlib.Path('evals/cases').glob('*.yaml'))
if sorted(ids) != real:
    print('[FAIL] eval.yaml 和 evals/cases 不一致：', sorted(set(ids) ^ set(real))); bad = 1
tp = [x['id'] for x in json.load(open('test-prompts.json', encoding='utf-8'))['prompts']]
if sorted(tp) != real:
    print('[FAIL] test-prompts.json 和 evals/cases 不一致：', sorted(set(tp) ^ set(real))); bad = 1
for md in list(pathlib.Path('.').glob('*.md')) + list(pathlib.Path('references').glob('*.md')) + list(pathlib.Path('templates').glob('*.md')):
    t = re.sub(r'```.*?```', '', md.read_text(encoding='utf-8'), flags=re.S)
    t = re.sub(r'`[^`\n]*`', '', t)
    for label, link in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', t):
        if link.startswith('http'): continue
        if not (md.parent / link.split('#')[0]).exists():
            print('[FAIL] 死链：', md, '→', link); bad = 1
print('[PASS] 用例10 行为用例清单、设计源和死链检查' if not bad else '[FAIL] 用例10 行为用例清单、设计源和死链检查')
sys.exit(bad)
PY
[ $? -eq 0 ] || r=1

if [ "$r" = 0 ]; then echo "EVAL RUN PASS"; else echo "EVAL RUN FAIL"; fi
exit $r
