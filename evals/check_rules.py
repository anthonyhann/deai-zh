#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规则回归：每条规则都有正例和反例；正例必须命中这条规则，反例不能命中这条规则。

用法（在 skill 根目录）：python3 evals/check_rules.py
退出码：0 全部通过 / 1 有不通过的规则 / 2 规则文件读不出来。
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import deai  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))


def main():
    rules, _, _ = deai.load()
    tests = {}
    for name in sorted(os.listdir(os.path.join(ROOT, "rules"))):
        if not name.endswith(".jsonl"):
            continue
        with open(os.path.join(ROOT, "rules", name), encoding="utf-8") as f:
            for ln, line in enumerate(f, 1):
                if line.strip():
                    t = json.loads(line)
                    tests[t["rule_id"]] = t
    failed = False
    for r in rules:
        t = tests.get(r["id"])
        if not t:
            print("[FAIL] %s %s 没有测试" % (r["id"], r["match"]))
            failed = True
            continue
        if not t.get("should_match") or not t.get("should_not_match"):
            print("[FAIL] %s 正例和反例都要有" % r["id"])
            failed = True
            continue
        for text in t["should_match"]:
            if r["id"] not in [f["rule_id"] for f in deai.scan_text(text, t["profile"])["findings"]]:
                print("[FAIL] %s 正例没有命中：%s" % (r["id"], text))
                failed = True
        for text in t["should_not_match"]:
            if r["id"] in [f["rule_id"] for f in deai.scan_text(text, t["profile"])["findings"]]:
                print("[FAIL] %s 反例被误伤：%s" % (r["id"], text))
                failed = True
    for rid in sorted(set(tests) - {r["id"] for r in rules}):
        print("[FAIL] 测试里的 %s 在规则库中找不到" % rid)
        failed = True
    if not failed:
        print("[PASS] 规则回归：%d 条规则，每条都有正例和反例，全部通过" % len(rules))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
