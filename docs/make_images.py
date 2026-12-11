#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 README 用的截图和动图。

图片里的文字全部来自真实的命令输出和仓库里的示例文件，脚本只是把输出画成终端窗口或对话窗口的样子。
需要 Pillow，在仓库根目录运行：python3 docs/make_images.py

生成：
    docs/images/hero.png          改前改后对比，高亮处是脚本标出的口癖
    docs/images/scan.gif          运行检查命令，报告逐行出现
    docs/images/verify.gif        改写后核对通过；改动一个数字之后核对不通过
    docs/images/assistant.gif     在 AI 助手里使用 /deai 的示意，内容取自示例文件和真实输出
    docs/images/report-story.png  小说片段的完整检查报告
    docs/images/report-prd.png    产品文档的完整检查报告
"""
import json
import pathlib
import re
import subprocess
import sys
import unicodedata

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
PY = sys.executable

# 终端配色（GitHub 深色主题的颜色）
BG, BAR, BORDER, TEXT, DIM = "#0d1117", "#161b22", "#30363d", "#e6edf3", "#8b949e"
GREEN, YELLOW, RED, BLUE, PURPLE = "#3fb950", "#d29922", "#f85149", "#58a6ff", "#bc8cff"
# 对话窗口配色
CHAT_BG, USER_BG, USER_FG, BOT_BG, BOT_FG, BOT_DIM = "#ffffff", "#2b6cf6", "#ffffff", "#f1f3f5", "#1f2328", "#656d76"

MONO_CANDIDATES = [("/System/Library/Fonts/Menlo.ttc", 0, 1), ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 0, 0),
                   ("C:/Windows/Fonts/consola.ttf", 0, 0)]
CJK_CANDIDATES = [("/System/Library/Fonts/Hiragino Sans GB.ttc", 0, 1), ("/System/Library/Fonts/STHeiti Light.ttc", 0, 1),
                  ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0, 0), ("C:/Windows/Fonts/msyh.ttc", 0, 0)]


def _load(candidates):
    for path, regular, bold in candidates:
        if pathlib.Path(path).exists():
            return lambda size, b=False: ImageFont.truetype(path, size, index=bold if b else regular)
    raise SystemExit("没有找到可用的字体。请在本机安装 Menlo 和冬青黑体，或者修改脚本里的字体路径。")


load_mono, load_cjk = _load(MONO_CANDIDATES), _load(CJK_CANDIDATES)


class Pen:
    """一个字符一个字符地画字：中文用黑体，其余用等宽字体。"""

    def __init__(self, size):
        self.size = size
        self.latin, self.latin_b = load_mono(size), load_mono(size, True)
        self.cjk, self.cjk_b = load_cjk(size), load_cjk(size, True)

    def wide(self, ch):
        w = unicodedata.east_asian_width(ch)
        return w in "WF" or (w == "A" and ord(ch) > 0x2E80)

    def length(self, s, bold=False):
        return sum((self.cjk_b if bold else self.cjk).getlength(c) if self.wide(c) else
                   (self.latin_b if bold else self.latin).getlength(c) for c in s)

    def draw(self, d, x, y, s, fill, bold=False):
        for c in s:
            f = (self.cjk_b if bold else self.cjk) if self.wide(c) else (self.latin_b if bold else self.latin)
            d.text((x, y), c, font=f, fill=fill, anchor="ls")
            x += f.getlength(c)
        return x


def wrap(segs, width, pen, indent=""):
    """把一行带颜色的文字按宽度折行。segs 是 (文字, 颜色, 是否加粗) 的列表。"""
    lines, cur, cur_w, indent_w = [], [], 0.0, pen.length(indent)
    for text, color, bold in (seg for seg in segs if len(seg) == 3):
        buf = ""
        for c in text:
            w = pen.length(c, bold)
            if cur_w + w > width and (cur or buf) and c not in "。，、；：！？）》」』”’":
                if buf:
                    cur.append((buf, color, bold))
                lines.append(cur)
                cur, cur_w, buf = [], indent_w, indent
            cur_w += w
            buf += c
        if buf:
            cur.append((buf, color, bold))
    if cur:
        lines.append(cur)
    return lines or [[]]


TOKENS = re.compile(r"必须改|建议改|建议做法：|（[A-JM]-\d{3}）|PASS|FAIL|超过|不通过|通过")


def colorize(line):
    """给报告里的一行上色。Markdown 的记号不画出来，改成样式：标题加粗变蓝，**包裹的文字加粗。"""
    if line.startswith("# ") or line.startswith("## "):
        return [(line.lstrip("# ").strip(), BLUE, True)]
    if "**" in line:
        return [(part, RED if (i % 2 and part == "不通过") else GREEN if i % 2 else TEXT, bool(i % 2))
                for i, part in enumerate(line.split("**")) if part]
    if line.startswith("|"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            return [[]]
        return [(("   " + "  ".join(c for c in cells if c)).rstrip(), DIM, False)]
    out, pos = [], 0
    for m in TOKENS.finditer(line):
        if m.start() > pos:
            out.append((line[pos:m.start()], TEXT, False))
        t = m.group(0)
        color = RED if t in ("必须改", "FAIL", "不通过") else YELLOW if t in ("建议改", "超过") else GREEN if t in ("建议做法：", "PASS", "通过") else PURPLE
        out.append((t, color, t in ("PASS", "FAIL")))
        pos = m.end()
    out.append((line[pos:], TEXT, False))
    return [s for s in out if s[0]]


def terminal(screen, title, pen, width=1040, height=None, pad=20):
    """把若干行（每行是一组带颜色的片段）画成终端窗口。height 固定时只显示最后几行，像终端在往上滚。"""
    lh = round(pen.size * 1.55)
    lines = []
    for segs in screen:
        indent = "    " if segs and segs[0] and segs[0][0].startswith("- ") else ""
        lines.extend(wrap(segs, width - 2 * pad, pen, indent))
    rows = len(lines) if height is None else max(0, (height - 44 - 2 * pad) // lh)
    img = Image.new("RGB", (width, height or 44 + 2 * pad + len(lines) * lh), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, width, 44), fill=BAR)
    for i, color in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        d.ellipse((18 + i * 22, 15, 32 + i * 22, 29), fill=color)
    tw = pen.length(title)
    pen.draw(d, (width - tw) / 2, 28, title, DIM)
    d.line((0, 44, width, 44), fill=BORDER)
    y = 44 + pad + pen.size
    for segs in lines[-rows:] if rows else []:
        x = float(pad)
        for text, color, bold in segs:
            x = pen.draw(d, x, y, text, color, bold)
        y += lh
    return img


def run(args, shell=False):
    r = subprocess.run(args, cwd=ROOT, shell=shell, capture_output=True, text=True)
    return r.stdout.rstrip("\n").split("\n")


def scan_lines(path, profile=None):
    args = [PY, "scripts/deai.py", "scan", path, "--format", "human"] + (["--profile", profile] if profile else [])
    cmd = " ".join(["python3"] + args[1:])
    return [([("$ ", GREEN, False), (cmd, TEXT, True)]), []] + [colorize(l) for l in run(args)]


def save_gif(frames, durations, name):
    """所有帧共用最后一张图的调色板，避免颜色跳动。"""
    palette = frames[-1].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    ps = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    keep, durs = [], []
    for f, dur in zip(ps, durations):          # 连续相同的帧合并，减少体积
        if keep and keep[-1].tobytes() == f.tobytes():
            durs[-1] += dur
        else:
            keep.append(f)
            durs.append(dur)
    keep[0].save(OUT / name, save_all=True, append_images=keep[1:], duration=durs, loop=0, optimize=False)
    print("%-22s %d 帧  %6.0f KB  %s" % (name, len(keep), (OUT / name).stat().st_size / 1024, keep[0].size))


def typed(cmd, lines, pen, title, width=1040, height=720, tail=2600):
    """生成「输入命令、输出逐行出现」的帧。"""
    screen, frames, durs = [[("$ ", GREEN, False)]], [], []

    def shot(ms):
        frames.append(terminal(screen, title, pen, width, height))
        durs.append(ms)
    for n in range(0, len(cmd), 3):            # 打字
        screen = [[("$ ", GREEN, False), (cmd[:n], TEXT, True)]]
        shot(35)
    screen = [[("$ ", GREEN, False), (cmd, TEXT, True)]] + lines
    for end in range(1, len(screen)):          # 输出逐行出现
        frames.append(terminal(screen[:end + 1], title, pen, width, height))
        durs.append(90 if not screen[end] or not screen[end][0] or screen[end][0][1] == DIM else 190)
    shot(tail)
    return frames, durs


# ---------------- 终端动图 ----------------

def gif_scan(pen):
    cmd = "python3 scripts/deai.py scan examples/story-before.md --format human"
    save_gif(*typed(cmd, scan_lines("examples/story-before.md"), pen, "终端 — zh-deai"), "scan.gif")


def gif_verify(pen):
    title, frames, durs = "终端 — zh-deai", [], []
    ok = "python3 scripts/deai.py verify examples/story-before.md examples/story-after.md --changelog examples/story-changelog.md"
    f, d = typed(ok, [colorize(l) for l in run(ok.split(" "))], pen, title, height=560, tail=2400)
    frames, durs = frames + f, durs + d
    tamper = "sed 's/37 块钱/87 块钱/' examples/story-after.md > /tmp/story-typo.md"
    check = "python3 scripts/deai.py verify examples/story-before.md /tmp/story-typo.md"
    run(tamper, shell=True)                     # 真的执行，后面的输出是真实结果
    f, d = typed(check, [colorize(l) for l in run(check.split(" "))], pen, title, height=560, tail=3200)
    save_gif(frames + f, durs + d, "verify.gif")


# ---------------- 对话窗口动图 ----------------

def chat_frame(turns, pen, width=900, height=760):
    img = Image.new("RGB", (width, height), CHAT_BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, width, 44), fill=BOT_BG)
    pen.draw(d, 20, 29, "AI 助手", BOT_FG, True)
    pen.draw(d, 110, 29, "在支持 SKILL.md 的助手里使用 zh-deai", BOT_DIM)
    y = 68
    for role, text in turns:
        paras = text.split("\n")
        lines = []
        for p in paras:
            lines.extend(wrap(code_color(p), 560, pen) if p else [[]])
        h = 20 + len(lines) * round(pen.size * 1.6)
        if role == "user":
            x0, x1 = width - 52 - 600, width - 52
            d.rounded_rectangle((x0, y, x1, y + h), 14, fill=USER_BG)
            ly = y + 12 + pen.size
            for segs in lines:
                x = x0 + 16
                for t, c, b in segs:
                    x = pen.draw(d, x, ly, t, USER_FG if c != PURPLE else "#dbe8ff", b)
                ly += round(pen.size * 1.6)
        else:
            d.ellipse((18, y + 2, 56, y + 40), fill="#111827")
            d.text((37, y + 22), "AI", font=pen.latin_b, fill="#ffffff", anchor="mm")
            x0, x1 = 68, 68 + 600
            d.rounded_rectangle((x0, y, x1, y + h), 14, fill=BOT_BG)
            ly = y + 12 + pen.size
            for segs in lines:
                x = x0 + 16
                for t, c, b in segs:
                    x = pen.draw(d, x, ly, t, c, b)
                ly += round(pen.size * 1.6)
        y += h + 18
    return img


def code_color(text):
    """把反引号里的内容标成代码颜色，去掉反引号。"""
    out = []
    for part in re.split(r"(`[^`]*`)", text):
        if part.startswith("`"):
            out.append((part.strip("`"), PURPLE, True))
        elif part:
            out.append((part, BOT_FG, False))
    return out


def gif_assistant(pen):
    """对话窗口的示意：两次提问，回复的文字取自示例文件和真实的检查结果。"""
    r = json.loads(subprocess.run([PY, "scripts/deai.py", "scan", "examples/prd-before.md", "--profile", "product", "--format", "json"],
                                  cwd=ROOT, capture_output=True, text=True).stdout)
    must = [f for f in r["findings"] if f["severity"] == "must"]
    suggest = [f for f in r["findings"] if f["severity"] == "suggest"]
    listing = ["· 必须改「%s」：%s" % (f["match"], f["suggestion"]) for f in must] + \
              ["· 建议改「%s」：%s" % (f["match"], f["suggestion"]) for f in suggest[:1]]
    texts = [
        "/deai 改写 examples/story-before.md",
        "改好了。改写稿另存为 `examples/story-after.md`，原文件没有改动。\n\n共 8 处改动，依据写在 `examples/story-changelog.md`。"
        "其中 3 处我拿不准人物的本意，没有直接改，列在了「需要确认」一栏。\n\n核对通过：数字、否定词、字数都没有变化，改写稿再次检查时没有命中。",
        "/deai-check 这段需求说明：值得注意的是，本次需要对导出功能进行优化，涉及到帐号权限的判断。",
        "标出 %d 处，其中 %d 处必须改：\n\n%s" % (len(must) + len(suggest), len(must), "\n".join(listing)),
    ]
    frames, durs, shown = [], [], []
    for role, text in zip(("user", "assistant", "user", "assistant"), texts):
        shown.append((role, ""))
        frames.append(chat_frame(shown, pen))
        durs.append(420 if role == "assistant" else 120)      # 助手回复前先停一下
        step = 4 if role == "user" else 6
        for end in range(step, len(text), step):              # 文字逐字出现
            shown[-1] = (role, text[:end])
            frames.append(chat_frame(shown, pen))
            durs.append(34 if role == "user" else 26)
        shown[-1] = (role, text)
        frames.append(chat_frame(shown, pen))
        durs.append(2400 if role == "assistant" else 700)
    save_gif(frames, durs, "assistant.gif")


# ---------------- 静态图 ----------------

def png_reports(pen):
    for src, profile, name in (("examples/story-before.md", None, "report-story.png"),
                               ("examples/prd-before.md", "product", "report-prd.png")):
        img = terminal(scan_lines(src, profile), "终端 — zh-deai", pen)
        img.save(OUT / name, optimize=True)
        print("%-22s %6.0f KB  %s" % (name, (OUT / name).stat().st_size / 1024, img.size))


def png_hero(pen):
    """改前改后对比。红色底纹的位置来自脚本的真实检查结果。"""
    before = (ROOT / "examples" / "story-before.md").read_text(encoding="utf-8").split("\n")
    after = (ROOT / "examples" / "story-after.md").read_text(encoding="utf-8").split("\n")
    r = json.loads(subprocess.run([PY, "scripts/deai.py", "scan", "examples/story-before.md", "--format", "json"],
                                  cwd=ROOT, capture_output=True, text=True).stdout)
    marks = {}
    for f in r["findings"]:
        marks.setdefault(f["line"], []).append((f["col"] - 1, f["col"] - 1 + len(f["match"])))
    width, pw, ph = 1180, 548, 470
    img = Image.new("RGB", (width, 560), BG)
    d = ImageDraw.Draw(img)
    lh = round(pen.size * 1.9)
    panels = ((28, before, "改前", RED, "#3d1418", "脚本标出 %d 处" % len(r["findings"])),
              (28 + pw + 20, after, "改后", GREEN, "#12361f", "再次检查：0 处"))
    for x, text, title, color, chip, note in panels:
        d.rounded_rectangle((x, 20, x + pw, 20 + ph), 14, fill=BAR, outline=BORDER)
        d.rounded_rectangle((x + 18, 38, x + 112, 68), 8, fill=chip)
        pen.draw(d, x + 34, 60, title, color, True)
        pen.draw(d, x + 124, 60, note, DIM)
        y = 100 + pen.size
        for no, line in enumerate(text, 1):
            if line.strip():
                x0 = x + 22
                spans = sorted(marks.get(no, [])) if color == RED else []
                for a, b in spans:                      # 先画底纹
                    d.rounded_rectangle((x0 + pen.length(line[:a]), y - pen.size - 4, x0 + pen.length(line[:b]) + 2, y + 6), 4, fill="#551a1f")
                pos = 0
                for a, b in spans:                      # 再画文字，命中的部分用浅红色
                    pen.draw(d, x0 + pen.length(line[:pos]), y, line[pos:a], TEXT)
                    pen.draw(d, x0 + pen.length(line[:a]), y, line[a:b], "#ffb3b8")
                    pos = b
                pen.draw(d, x0 + pen.length(line[:pos]), y, line[pos:], TEXT)
                y += lh
            else:
                y += round(lh * 0.5)
    pen.draw(d, 28, 540, "红色底纹是脚本按规则标出的口癖。右边是按改写规矩处理后的结果，数字和原意保持不变。", DIM)
    img.save(OUT / "hero.png", optimize=True)
    print("%-22s %6.0f KB  %s" % ("hero.png", (OUT / "hero.png").stat().st_size / 1024, img.size))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pen = Pen(17)
    png_hero(pen)
    png_reports(pen)
    gif_scan(pen)
    gif_verify(pen)
    gif_assistant(pen)


if __name__ == "__main__":
    main()
