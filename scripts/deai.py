#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""去 AI 味：检查和核对脚本（只用 Python 标准库）。

用法：
    python3 scripts/deai.py scan <文件> [--profile auto|narrative|article|marketing|product] [--format text|human|json]
    python3 scripts/deai.py verify <改前文件> <改后文件> [--changelog <改写清单.md|json>] [--profile ...] [--mode light|lean] [--format text|json]
    python3 scripts/deai.py --selftest
scan：按规则库检查一个文件。verify：对照改前改后，核对受保护的内容有没有变，并对改后文件再检查一次。
退出码：0 通过 / 1 有「必须改」的命中，或核对不通过 / 2 用法错误。
"""
import argparse
import bisect
import json
import os
import re
import statistics
import sys

TOOL_VERSION = "1.0.0"
RULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules")
PROFILES = ("narrative", "article", "marketing", "product")
PROFILE_NAMES = {"narrative": "小说和脚本", "article": "文章", "marketing": "营销文案", "product": "产品文档"}
CATEGORY_ORDER = ("usage", "product", "translation", "expository", "narrative")
CATEGORY_NAMES = {"usage": "用词差错", "product": "产品文档用语", "translation": "翻译腔和公文腔",
                  "expository": "说明类口癖", "narrative": "叙事类口癖"}
SEVERITY_NAMES = {"must": "必须改", "suggest": "建议改", "info": "提示"}
SEVERITY_ORDER = {"must": 0, "suggest": 1, "info": 2}
COLS = ("id", "kind", "category", "match", "severity", "scopes", "except", "why", "fix", "source", "status")
WORD = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]")
QUOTE = re.compile(r"「[^」\n]*」|“[^”\n]*”|『[^』\n]*』")
BOOK = re.compile(r"《[^》\n]*》")
URL = re.compile(r"https?://[^\s<>()）」，。；]+")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*%?")
NEGATION = re.compile(r"[不没别非无未莫勿]")
SKIP = (re.compile(r"```.*?(```|\Z)", re.S), re.compile(r"<!--.*?(-->|\Z)", re.S),
        re.compile(r"`[^`\n]+`"))
CACHE = {}

# ---------------- 规则加载 ----------------


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def load():
    """读取规则库。返回 (规则列表, 统计特征列表, 保留词列表)。"""
    if CACHE:
        return CACHE["rules"], CACHE["metrics"], CACHE["glossary"]
    rules = []
    for ln, raw in enumerate(_read(os.path.join(RULES_DIR, "lexicon.tsv")).split("\n"), 1):
        if not raw.strip() or raw.startswith("#"):
            continue
        cols = raw.split("\t")
        if len(cols) != len(COLS):
            raise SystemExit("lexicon.tsv 第 %d 行应当有 %d 列，现在是 %d 列" % (ln, len(COLS), len(cols)))
        r = dict(zip(COLS, cols))
        if r["status"] == "retired":
            continue
        scopes = {}
        for p in r["scopes"].split(","):
            name, _, sev = p.strip().partition(":")
            if name:
                scopes[name] = sev or r["severity"]
        r["_scopes"] = scopes
        if r["kind"] == "pattern":
            r["_rx"] = re.compile(r["match"])
        rules.append(r)
    metrics = [m for m in json.loads(_read(os.path.join(RULES_DIR, "metrics.json"))) if m["status"] != "retired"]
    glossary = []
    for raw in _read(os.path.join(RULES_DIR, "glossary.tsv")).split("\n"):
        if raw.strip() and not raw.startswith("#"):
            glossary.append(raw.split("\t")[0].strip())
    CACHE.update(rules=rules, metrics=metrics, glossary=glossary)
    return rules, metrics, glossary


def severity_for(rule, profile):
    sc = rule["_scopes"]
    return sc.get(profile, sc.get("all"))


# ---------------- 文本预处理 ----------------


def mask(text):
    """把不检查的内容换成等长的空格（保留换行），行号和列号保持不变。"""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    for rx in SKIP:
        text = rx.sub(blank, text)
    return URL.sub(blank, text)


def sentence_lengths(masked):
    """每句的字数。表格行不参与统计。"""
    body = "\n".join("" if line.strip().startswith("|") else line for line in masked.split("\n"))
    out = []
    for para in re.split(r"\n\s*\n", body):
        for sent in re.split(r"[。！？；…]+|\n", para):
            n = len(WORD.findall(sent))
            if n >= 2:
                out.append(n)
    return out


def paragraph_lengths(masked):
    out = []
    for block in re.split(r"\n\s*\n", masked.strip()):
        block = re.sub(r"(?m)^\s*(#{1,6}\s|[-*+]\s|\d+\.\s|>\s*)", "", block)
        n = len(WORD.findall(block.replace("|", "")))
        if n >= 20:
            out.append(n)
    return out


def detect_profile(text):
    """按内容粗略判断体裁；判断不了时按文章处理。"""
    masked = mask(text)
    paras = [p for p in re.split(r"\n\s*\n", masked.strip()) if p.strip()]
    chars = len(WORD.findall(masked)) or 1
    score = dict.fromkeys(PROFILES, 0)
    if paras and sum(1 for p in paras if QUOTE.search(p)) / len(paras) >= 0.3:
        score["narrative"] += 2
    if re.search(r"(他说|她说|道：)", masked):
        score["narrative"] += 1
    if len(re.findall(r"(?m)^#{1,6}\s", text)) >= 2 or re.search(r"(?m)^\|?[\s:|-]*-{3,}", text):
        score["product"] += 1
        score["article"] += 1
    if re.search(r"需求|验收|接口|字段|商家端|后台", masked):
        score["product"] += 1
    if (masked.count("！") + masked.count("!")) / chars * 1000 >= 5 or re.search(r"限时|优惠|立即点击|领取|秒杀", masked):
        score["marketing"] += 2
    best = max(score, key=score.get)
    return best if score[best] else "article"


# ---------------- 检查 ----------------


def _excerpt(orig_line, a, b):
    s, e = max(0, a - 20), min(len(orig_line), b + 20)
    return ("…" if s else "") + orig_line[s:e].strip() + ("…" if e < len(orig_line) else "")


def scan_text(text, profile, profile_source="arg", path="-"):
    rules, metrics, glossary = load()
    masked = mask(text)
    lines, orig_lines = masked.split("\n"), text.split("\n")
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line) + 1)

    def locate(off):
        i = bisect.bisect_right(starts, off) - 1
        return i + 1, off - starts[i] + 1

    protected = []
    for term in glossary:
        a = masked.find(term)
        while a >= 0:
            protected.append((a, a + len(term)))
            a = masked.find(term, a + 1)
    protected.sort()
    pstarts = [a for a, _ in protected]

    def in_glossary(a, b):
        i = bisect.bisect_right(pstarts, a) - 1
        return i >= 0 and b <= protected[i][1]

    def add(out, r, sev, i, a, b, off):
        if in_glossary(off, off + (b - a)):
            return
        quoted = [(qa, qb) for qa, qb in ((m.start(), m.end()) for m in QUOTE.finditer(lines[i])) if qa <= a and b <= qb]
        if "引号" in r["except"] and quoted:
            return
        if profile != "narrative" and any(lines[i][qa + 1:qb - 1].strip() == orig_lines[i][a:b].strip() for qa, qb in quoted):
            return  # 引号里只放了这个词本身，是在讨论它，不是在使用它
        ln, col = locate(off)
        out.append({"rule_id": r["id"], "line": ln, "col": col, "match": orig_lines[i][a:b].strip(),
                    "excerpt": _excerpt(orig_lines[i], a, b), "severity": sev, "category": r["category"],
                    "why": r["why"], "suggestion": r["fix"], "scanner": "script"})

    findings = []
    for r in rules:
        sev = severity_for(r, profile)
        if sev is None:
            continue
        if r["kind"] == "phrase":
            needle = r["match"]
            for i, line in enumerate(lines):
                a = line.find(needle)
                while a >= 0:
                    add(findings, r, sev, i, a, a + len(needle), starts[i] + a)
                    a = line.find(needle, a + len(needle))
        else:
            for m in r["_rx"].finditer(masked):
                ln, col = locate(m.start())
                add(findings, r, sev, ln - 1, col - 1, col - 1 + (m.end() - m.start()), m.start())
    findings.sort(key=lambda f: (f["line"], f["col"], SEVERITY_ORDER[f["severity"]], f["rule_id"]))

    chars = len(WORD.findall(masked))
    sents, paras = sentence_lengths(masked), paragraph_lengths(masked)
    metric_rows = []
    for m in metrics:
        if not (("all" in m["scopes"]) or (profile in m["scopes"])):
            continue
        value = compute_metric(m, masked, chars, sents, paras)
        if value is None:
            continue
        flagged = value >= m["limit"] if m["flag_when"] == "gte" else value <= m["limit"]
        metric_rows.append({"metric_id": m["id"], "name": m["name"], "value": round(value, 2), "unit": m["unit"],
                            "threshold": "%s %s %s" % ("不少于" if m["flag_when"] == "gte" else "不超过", m["limit"], m["unit"]),
                            "flagged": bool(flagged), "_why": m["why"], "_fix": m["fix"]})
    summary = {k: sum(1 for f in findings if f["severity"] == k) for k in SEVERITY_ORDER}
    by_cat = {}
    for f in findings:
        by_cat[f["category"]] = by_cat.get(f["category"], 0) + 1
    flagged = sum(1 for m in metric_rows if m["flagged"])
    report = {"file": path, "profile": profile, "profile_source": profile_source, "tool_version": TOOL_VERSION,
              "stats": {"chars": chars, "sentences": len(sents), "paragraphs": len(paras)},
              "metrics": metric_rows, "findings": findings,
              "summary": {"must": summary["must"], "suggest": summary["suggest"], "info": summary["info"], "by_category": by_cat},
              "score": max(0, 100 - 8 * summary["must"] - 3 * summary["suggest"] - summary["info"] - 6 * flagged),
              "pass": summary["must"] == 0}
    return report


def compute_metric(m, masked, chars, sents, paras):
    """返回统计值；样本太少无法统计时返回 None。"""
    kind = m["compute"]
    if kind == "char_rate":
        return 0.0 if not chars else masked.count(m["needle"]) / chars * m["per"]
    if kind == "sentence_cv":
        if len(sents) < m["min_sentences"]:
            return None
        mean = statistics.mean(sents)
        return statistics.pstdev(sents) / mean if mean else None
    if kind == "paragraph_cv":
        if len(paras) < 3:
            return None
        mean = statistics.mean(paras)
        return statistics.pstdev(paras) / mean if mean else None
    if kind == "parallel_clauses":
        hits = 0
        for para in re.split(r"\n\s*\n", masked):
            for sent in re.split(r"[。！？；…]+", para):
                run, prev = 0, None
                for clause in re.split(r"[，,]", sent):
                    w = WORD.search(clause)
                    ch = w.group(0) if w else ""
                    run = run + 1 if (ch and ch == prev and ch in m["openers"]) else (1 if ch in m["openers"] else 0)
                    prev = ch
                    if run >= m["count"]:
                        hits += 1
                        run = 0
        return float(hits)
    raise SystemExit("metrics.json 里有不认识的统计方式：%s" % kind)


# ---------------- 输出 ----------------


def _clean(obj):
    """去掉以下划线开头的内部字段，输出对外的结构。"""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    return obj


def _num(v):
    """整数不留小数点。"""
    return int(v) if float(v).is_integer() else v


def render_text(report):
    s = report["summary"]
    L = ["# deai 检查报告（zh-deai %s）" % report["tool_version"], "文件: %s" % report["file"],
         "体裁: %s%s ｜ 字数 %d ｜ 句 %d ｜ 段 %d" % (report["profile"], "（自动判断）" if report["profile_source"] == "auto" else "",
                                               report["stats"]["chars"], report["stats"]["sentences"], report["stats"]["paragraphs"]),
         "必须改 %d ｜ 建议改 %d ｜ 提示 %d ｜ 对比分 %d" % (s["must"], s["suggest"], s["info"], report["score"]), ""]
    for m in report["metrics"]:
        L.append("%s %s = %s %s（参考值 %s）%s" % (m["metric_id"], m["name"], _num(m["value"]), m["unit"], m["threshold"],
                                              "  FLAG" if m["flagged"] else ""))
    L += ["", "| 规则 | 行 | 列 | 严重程度 | 类别 | 命中 | 说明 |", "|---|---|---|---|---|---|---|"]
    for f in report["findings"]:
        L.append("| %s | %d | %d | %s | %s | %s | %s |" % (
            f["rule_id"], f["line"], f["col"], f["severity"], f["category"], f["excerpt"].replace("|", "\\|"), f["why"].replace("|", "\\|")))
    L.append("")
    L.append("%s（must %d, suggest %d, info %d）" % ("PASS" if report["pass"] else "FAIL", s["must"], s["suggest"], s["info"]))
    return "\n".join(L)


def render_human(report):
    s = report["summary"]
    L = ["# 去 AI 味检查结果（人读版）", "",
         "文件：%s ｜ 体裁：%s%s ｜ 字数：%d" % (report["file"], PROFILE_NAMES[report["profile"]],
                                           "（自动判断）" if report["profile_source"] == "auto" else "", report["stats"]["chars"]),
         "结论：" + (("**不通过**，必须改 %d 处，建议改 %d 处，提示 %d 处。" % (s["must"], s["suggest"], s["info"])) if not report["pass"]
                     else ("**通过**，没有发现 AI 味。" if not s["suggest"] and not s["info"]
                           else "**没有必须改的地方**，建议改 %d 处，提示 %d 处。" % (s["suggest"], s["info"]))),
         ""]
    if report["metrics"]:
        L += ["## 整体特征", "", "| 特征 | 数值 | 参考值 | 是否超过 |", "|---|---|---|---|"]
        for m in report["metrics"]:
            L.append("| %s | %s %s | %s | %s |" % (m["name"], _num(m["value"]), m["unit"], m["threshold"], "超过" if m["flagged"] else "没有"))
        L.append("")
        for m in report["metrics"]:
            if m["flagged"]:
                L.append("- %s：%s 建议做法：%s" % (m["name"], m["_why"], m["_fix"]))
        if any(m["flagged"] for m in report["metrics"]):
            L.append("")
    if not report["findings"]:
        L += ["## 命中明细", "", "没有命中任何规则。"]
    for cat in CATEGORY_ORDER:
        rows = [f for f in report["findings"] if f["category"] == cat]
        if not rows:
            continue
        L += ["## %s（%d 处）" % (CATEGORY_NAMES[cat], len(rows)), ""]
        for f in rows:
            L.append("- %s，第 %d 行「%s」：%s 建议做法：%s（%s）" % (
                SEVERITY_NAMES[f["severity"]], f["line"], f.get("match") or f["excerpt"].strip("…"), f["why"], f["suggestion"], f["rule_id"]))
        L.append("")
    L += ["对比分：%d。这个分数只用来对比同一篇文字改前改后，不是在判断这篇文字是不是 AI 写的。" % report["score"]]
    return "\n".join(L)


def render_json(report):
    return json.dumps(_clean(report), ensure_ascii=False, indent=2)


# ---------------- 改写后核对 ----------------


def _protected(text, profile):
    """改写前后应当保持不变的内容：书名号里的内容、引用行，以及（小说和脚本以外）引号里 5 个字以上的内容。"""
    out = BOOK.findall(text)
    for m in QUOTE.finditer(text):
        quoted = re.sub(r"[「」“”『』]", "", m.group(0))
        line_start = text.rfind("\n", 0, m.start()) + 1
        in_quote_block = text[line_start:].lstrip().startswith(">")
        if in_quote_block or (profile != "narrative" and len(WORD.findall(quoted)) >= 5):
            out.append(m.group(0))
    return sorted(out)


def _negation_count(text):
    """否定词的数量。先去掉规则库命中的口癖，避免「不禁」这类词干扰。"""
    masked = mask(text)
    rules, _, _ = load()
    chars = list(masked)
    spans = []
    for r in rules:
        if r["kind"] == "phrase":
            a = masked.find(r["match"])
            while a >= 0:
                spans.append((a, a + len(r["match"])))
                a = masked.find(r["match"], a + len(r["match"]))
        else:
            spans += [(m.start(), m.end()) for m in r["_rx"].finditer(masked)]
    for a, b in spans:
        chars[a:b] = " " * (b - a)
    return len(NEGATION.findall("".join(chars)))


ACTION = {"删除": "delete", "等义替换": "replace", "拆句": "split", "合句": "merge", "调整语序": "reorder", "纠正用词": "correct"}
CERTAINTY = {"确定": "sure", "需确认": "guess"}


def parse_changelog(path):
    """读取改写清单。支持 JSON，以及 templates/changelog.md 生成的 Markdown 表格。"""
    text = _read(path)
    if path.endswith(".json"):
        return json.loads(text).get("changes", [])
    changes = []
    for line in text.split("\n"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and re.match(r"^[A-Z]\d-\d{3}$", cells[1]):
            changes.append({"change_id": cells[0], "rule_id": cells[1], "action": ACTION.get(cells[2], cells[2]),
                            "before": cells[3], "after": cells[4], "certainty": CERTAINTY.get(cells[5], cells[5])})
    return changes


def verify_texts(before, after, profile, mode, changes=None):
    b_chars = len(WORD.findall(mask(before)))
    ratio = round(len(WORD.findall(mask(after))) / (b_chars or 1), 2)
    lo, hi = (0.5, 1.15) if mode == "lean" else (0.7, 1.15)
    rescan = scan_text(after, profile, "arg", "-")
    problems = []
    if sorted(NUMBER.findall(before)) != sorted(NUMBER.findall(after)):
        problems.append("数字前后不一致")
    if URL.findall(before) != URL.findall(after):
        problems.append("网址前后不一致")
    bp, ap = _protected(before, profile), _protected(after, profile)
    if bp != ap:
        gone = [x for x in bp if x not in ap]
        problems.append("受保护的内容有变化%s" % ("，例如「%s」" % gone[0] if gone else ""))
    b_neg, a_neg = _negation_count(before), _negation_count(after)
    if a_neg < b_neg:
        problems.append("否定词从 %d 个减少到 %d 个" % (b_neg, a_neg))
    if not lo <= ratio <= hi:
        problems.append("字数比值 %.2f 超出 %.2f 到 %.2f 的范围" % (ratio, lo, hi))
    if rescan["summary"]["must"]:
        problems.append("改后文件里还有 %d 处必须改的命中" % rescan["summary"]["must"])
    change_problems = []
    for c in changes or []:
        if c.get("before") and c["before"] not in before:
            change_problems.append("改动 %s 的「改前」原文在改前文件里找不到：%s" % (c.get("change_id"), c["before"][:20]))
        elif c.get("action") != "delete" and c.get("after") and c["after"] not in after:
            change_problems.append("改动 %s 的「改后」内容在改后文件里找不到：%s" % (c.get("change_id"), c["after"][:20]))
    problems += change_problems
    res = {"numbers_ok": "数字前后不一致" not in problems, "urls_ok": "网址前后不一致" not in problems,
           "protected_ok": not any(p.startswith("受保护") for p in problems), "negation_ok": a_neg >= b_neg,
           "length_ratio": ratio, "length_ok": lo <= ratio <= hi, "rescan_must": rescan["summary"]["must"],
           "pass": not problems, "profile": profile, "problems": problems, "rescan": rescan}
    return res


def render_verify(res, fmt):
    if fmt == "json":
        out = dict(res)
        out["rescan"] = json.loads(render_json(res["rescan"]))
        return json.dumps(_clean(out), ensure_ascii=False, indent=2)
    L = ["# deai 改写核对（zh-deai %s）" % TOOL_VERSION, "体裁：%s ｜ 字数比值：%.2f" % (res["profile"], res["length_ratio"])]
    for key, name in (("numbers_ok", "数字"), ("urls_ok", "网址"), ("protected_ok", "受保护的内容"), ("negation_ok", "否定词"), ("length_ok", "字数")):
        L.append("%s：%s" % (name, "一致" if res[key] else "有变化"))
    L.append("改后再次检查：必须改 %d 处" % res["rescan_must"])
    L += res["problems"]
    L.append("%s（%d 项不通过）" % ("PASS" if res["pass"] else "FAIL", len(res["problems"])))
    return "\n".join(L)


# ---------------- 自检 ----------------

SEED_TEXT = (
    "林然把外卖放在桌上。「慢点吃，没人和你抢。」\n\n"
    "他心跳漏了一拍，指节泛白。「这笔账，先记着。」他说，声音没抖，但比刚才稳。\n\n"
    "空气仿佛凝固。他拿了一支烟，没抽。「睡吧，我守着。」\n\n"
    "「这句话，我记住了。」「你去，我跟。」她低吼一声，理智的弦绷断了。\n\n"
    "「行，我认。」「破案了！」有人喊了一声。这次的手感比之前的都重。"
)
SEEDS = ("心跳漏了一拍", "这笔账", "声音没抖", "慢点吃", "睡吧", "你去", "这句话", "破案了", "行，我认", "比之前", "没抽", "低吼", "理智的弦")
PRODUCT_TEXT = ("## 需求说明\n\n值得注意的是，本系统将对导出功能进行优化，涉及到账号模块的改造。\n\n"
                "首先，导出流程要形成闭环；其次，交互要友好、响应要快速、设计要合理。统计口径保持不变。\n\n"
                "流程为：商家列表 → 筛选 → 导出 → 下载 → 通知，共 5 步，预计 2026-12-31 上线，目标提升 20%。\n\n"
                "涉及到帐号的校验应当正确处理。「帐号」是常见的错别字。")
HUMAN_TEXT = ("早上出门前，我先看了一眼天气。预报说下午有雨，于是把伞放进了包里。\n\n"
              "地铁站口新开了一家包子铺，排队的人不少。我要了两个鲜肉包、一杯豆浆，一共六块钱。\n\n"
              "到公司的时候雨还没下。同事说昨天那场雨下得很急，他没带伞，衣服湿了大半。")
EVEN_TEXT = "".join("他早上七点出门走路去上班。中午和同事一起吃了午饭。" for _ in range(15))


def selftest():
    r = scan_text(SEED_TEXT, "narrative")
    hits = "\n".join(f["excerpt"] for f in r["findings"])
    missing = [s for s in SEEDS if s not in hits]
    assert not missing, "需求里的口癖没有全部命中：%s" % "、".join(missing)
    assert detect_profile(SEED_TEXT) == "narrative" and detect_profile(PRODUCT_TEXT) == "product", "体裁判断有误"
    r = scan_text(PRODUCT_TEXT, "product")
    assert r["summary"]["must"] == 3, r["summary"]           # 涉及到 ×2、帐号（引号里的那一个不报）
    assert not any("口径" in f["match"] for f in r["findings"]), "术语表里的词不应当报告"
    mention = scan_text("文章里常见「值得注意的是」「闭环」这类词。", "article")["findings"]
    assert not mention, "引号里只放了词本身时，是在讨论这个词，不应当报告"
    assert scan_text("「破案了」", "narrative")["findings"], "小说里的对话即使只有一句话，也应当检查"
    assert all(f["severity"] != "must" for p in ("article", "narrative") for f in scan_text(HUMAN_TEXT, p)["findings"]), "人写的文字被误报"
    assert not scan_text(HUMAN_TEXT, "article")["findings"], "人写的文字不应当有任何命中"
    flagged = [m["metric_id"] for m in scan_text(EVEN_TEXT, "article")["metrics"] if m["flagged"]]
    assert "M2-001" in flagged, "句子长短均匀时没有标出"
    assert not [m for m in scan_text(HUMAN_TEXT * 3, "article")["metrics"] if m["flagged"]], "人写的文字不应当被统计特征标出"
    fixed = PRODUCT_TEXT.replace("涉及到账号", "涉及账号").replace("涉及到帐号", "涉及帐号").replace("帐号的校验", "账号的校验")
    ok = verify_texts(PRODUCT_TEXT, fixed, "product", "light")
    assert ok["pass"], ok["problems"]
    bad = verify_texts(PRODUCT_TEXT, fixed.replace("2026-12-31", "2027-12-31"), "product", "light")
    assert not bad["pass"] and not bad["numbers_ok"], "数字变了却没有发现"
    return True


# ---------------- 入口 ----------------


def main(argv=None):
    ap = argparse.ArgumentParser(description="去 AI 味：检查（scan）和改写后核对（verify）")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("scan", help="检查一个文件")
    s.add_argument("file")
    s.add_argument("--profile", default="auto", choices=("auto",) + PROFILES)
    s.add_argument("--format", default="text", choices=("text", "human", "json"))
    v = sub.add_parser("verify", help="对照改前改后两个文件")
    v.add_argument("before")
    v.add_argument("after")
    v.add_argument("--changelog", help="改写清单，Markdown 或 JSON")
    v.add_argument("--profile", default="auto", choices=("auto",) + PROFILES)
    v.add_argument("--mode", default="light", choices=("light", "lean"))
    v.add_argument("--format", default="text", choices=("text", "json"))
    ap.add_argument("--selftest", action="store_true", help="用内置样例自检")
    a = ap.parse_args(argv)
    if a.selftest:
        try:
            ok = selftest()
        except AssertionError as e:
            print("selftest FAIL: %s" % e)
            return 1
        print("selftest PASS" if ok else "selftest FAIL")
        return 0 if ok else 1
    if not a.cmd:
        ap.print_usage()
        return 2
    if a.cmd == "scan":
        if not os.path.isfile(a.file):
            print("文件不存在: %s" % a.file)
            return 2
        text = _read(a.file)
        profile, source = (detect_profile(text), "auto") if a.profile == "auto" else (a.profile, "arg")
        report = scan_text(text, profile, source, a.file)
        print({"text": render_text, "human": render_human, "json": render_json}[a.format](report))
        return 0 if report["pass"] else 1
    for p in (a.before, a.after):
        if not os.path.isfile(p):
            print("文件不存在: %s" % p)
            return 2
    if a.changelog and not os.path.isfile(a.changelog):
        print("文件不存在: %s" % a.changelog)
        return 2
    before, after = _read(a.before), _read(a.after)
    profile = detect_profile(before) if a.profile == "auto" else a.profile
    changes = parse_changelog(a.changelog) if a.changelog else None
    res = verify_texts(before, after, profile, a.mode, changes)
    print(render_verify(res, a.format))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
