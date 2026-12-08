#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reqlint.py — 需求分析说明书的严格子集校验器（"Markdown 的解释器"）。

信任来自门禁，不来自格式：本脚本对《需求分析说明书》MD 做机器可判的
结构校验与引用完整性校验，ERROR 即退出码 1（阻塞交付/CI），WARN 仅报告。
零依赖（仅 Python 标准库）。用法：python reqlint.py <spec.md> [-q]
"""
import re
import sys

GATE_ENUM = ("draft", "validated", "reviewed", "approved")
PRIORITY_ENUM = ("Must", "Should", "Could", "Wont")
DISPOSITION_ENUM = ("采纳", "有意不做", "待议")
INVEST_KEYS = ("independent", "negotiable", "valuable", "estimable", "small", "testable")

EXPECTED_HEADINGS = [
    "1. 背景与业务目标",
    "2. 干系人",
    "3. 业务目标与成功指标",
    "4. 故事地图",
    "5. 用户故事",
    "6. 非功能需求",
    "7. 约束",
    "8. 范围声明（WON'T）",
    "9. 对标覆盖矩阵",
    "10. 跨切面决策",
    "11. 假设与开放问题",
]

REQUIRED_CROSSCUT = ("后台管理", "权限模型", "多租户")


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _is_table_row(line):
    return line.strip().startswith("|")


def _is_sep_row(line):
    return _is_table_row(line) and set(line.replace("|", "").strip()) <= set("-: ")


def _parse_tables(lines, start, end):
    """返回 [(header_lineno, header_cells, [(lineno, cells), ...])]"""
    tables = []
    i = start
    while i < end:
        if _is_table_row(lines[i]) and not _is_sep_row(lines[i]):
            if i + 1 < end and _is_sep_row(lines[i + 1]):
                header = _cells(lines[i])
                rows = []
                j = i + 2
                while j < end and _is_table_row(lines[j]):
                    if not _is_sep_row(lines[j]):
                        rows.append((j + 1, _cells(lines[j])))
                    j += 1
                tables.append((i + 1, header, rows))
                i = j
                continue
        i += 1
    return tables


class Lint:
    def __init__(self, text):
        self.lines = text.replace("\r\n", "\n").split("\n")
        self.errors = []
        self.warnings = []

    def err(self, lineno, code, msg):
        self.errors.append("L%d [%s] %s" % (lineno, code, msg))

    def warn(self, lineno, code, msg):
        self.warnings.append("L%d [%s] %s" % (lineno, code, msg))

    def run(self):
        self._front_matter()
        sec = self._headings()
        if sec.get("4. 故事地图"):
            slices = self._story_map(sec)
        else:
            slices = set()
        if sec.get("5. 用户故事"):
            self._stories(sec, slices)
        for name, fn in (
            ("2. 干系人", self._stakeholders),
            ("3. 业务目标与成功指标", self._success_metrics),
            ("6. 非功能需求", self._nfr),
            ("7. 约束", self._constraints),
            ("8. 范围声明（WON'T）", self._wont),
            ("9. 对标覆盖矩阵", self._benchmark),
            ("10. 跨切面决策", self._crosscut),
            ("11. 假设与开放问题", self._assumptions),
        ):
            if sec.get(name):
                fn(sec, name)

    # ---- front matter ----
    def _front_matter(self):
        lines = self.lines
        if not lines or lines[0].strip() != "---":
            self.err(1, "FRONT_MATTER", "文档必须以 front matter（--- 开头块）起始")
            return False
        end = None
        for i in range(1, min(len(lines), 30)):
            if lines[i].strip() == "---":
                end = i
                break
        if end is None:
            self.err(1, "FRONT_MATTER", "front matter 缺少结束 ---")
            return False
        fields = {}
        for i in range(1, end):
            m = re.match(r"^([A-Za-z-]+):\s*(.*)$", lines[i])
            if m:
                fields[m.group(1)] = m.group(2).strip()
        if fields.get("format-version") != "1":
            self.err(1, "FORMAT_VERSION", "format-version 必须为 1，实际: %r"
                     % fields.get("format-version"))
        if not fields.get("feature"):
            self.err(1, "FEATURE", "feature 不得为空")
        if fields.get("gate") not in GATE_ENUM:
            self.err(1, "GATE", "gate 必须为 %s 之一，实际: %r"
                     % ("/".join(GATE_ENUM), fields.get("gate")))
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", fields.get("date", "")):
            self.err(1, "DATE", "date 必须为 YYYY-MM-DD，实际: %r"
                     % fields.get("date"))
        return True

    # ---- headings ----
    def _headings(self):
        found = {}
        actual = []
        for i, line in enumerate(self.lines):
            if line.startswith("## ") and not line.startswith("###"):
                actual.append((i, line[3:].strip()))
        expected_set = set(EXPECTED_HEADINGS)
        seen = set()
        for lineno, name in actual:
            if name not in expected_set:
                self.err(lineno + 1, "HEADING", "非法二级标题（须严格等于固定枚举）: %r" % name)
            elif name in seen:
                self.err(lineno + 1, "HEADING", "二级标题重复: %r" % name)
            else:
                seen.add(name)
        for name in EXPECTED_HEADINGS:
            if name not in seen:
                self.err(1, "HEADING", "缺少必填章节: ## %s" % name)
        bounds = {}
        ordered = sorted(actual, key=lambda t: t[0])
        for k, (lineno, name) in enumerate(ordered):
            end = ordered[k + 1][0] if k + 1 < len(ordered) else len(self.lines)
            bounds[name] = (lineno, end)
        return bounds

    def _subsection(self, sec, name, sub):
        start, end = sec[name]
        sub_start = None
        for i in range(start + 1, end):
            if self.lines[i].startswith("### ") and self.lines[i][4:].strip() == sub:
                sub_start = i
                break
        if sub_start is None:
            self.err(start + 1, "SUBHEADING", "## %s 下缺少 ### %s" % (name, sub))
            return None
        for i in range(sub_start + 1, end):
            if self.lines[i].startswith("### "):
                return (sub_start, i)
        return (sub_start, end)

    # ---- 2 干系人 ----
    def _stakeholders(self, sec, name):
        for hno, header, rows in self._one_table(sec, name, "干系人表"):
            if header != ["姓名", "角色", "职责", "影响力"]:
                self.err(hno, "TABLE_HEADER", "干系人表头必须为 |姓名|角色|职责|影响力|，实际: %s" % header)
            if not rows:
                self.err(hno, "TABLE_ROWS", "干系人表至少 1 行")
            for rno, cells in rows:
                if any(not c for c in cells):
                    self.err(rno, "TABLE_CELL", "干系人行存在空单元格")

    def _one_table(self, sec, name, label):
        start, end = sec[name]
        tables = _parse_tables(self.lines, start + 1, end)
        if not tables:
            self.err(start + 1, "TABLE", "%s 缺少数格（Markdown 表格）" % label)
            return []
        return tables

    # ---- 3 成功指标 ----
    def _success_metrics(self, sec, name):
        start, end = sec[name]
        for i in range(start + 1, end):
            if re.search(r"SM-\d+", self.lines[i]):
                return
        self.err(start + 1, "SM", "业务目标与成功指标至少包含一条 SM-nn")

    # ---- 4 故事地图 ----
    def _story_map(self, sec, name="4. 故事地图"):
        start, end = sec[name]
        ba_ids = []
        ba = self._subsection(sec, name, "骨干活动")
        if ba:
            tables = _parse_tables(self.lines, ba[0], ba[1])
            if tables:
                hno, header, rows = tables[0]
                if header != ["ID", "活动"]:
                    self.err(hno, "TABLE_HEADER", "骨干活动表头必须为 |ID|活动|")
                for rno, cells in rows:
                    if cells and re.match(r"^BA-\d+$", cells[0]):
                        ba_ids.append(cells[0])
                    elif cells:
                        self.err(rno, "BA_ID", "骨干活动 ID 必须形如 BA-nn: %r" % cells[0])
        if not ba_ids:
            self.err(start + 1, "BACKBONE", "故事地图缺少骨干活动（BA-nn）")
        slices = set()
        sl = self._subsection(sec, name, "发布切片")
        if sl:
            tables = _parse_tables(self.lines, sl[0], sl[1])
            if tables:
                hno, header, rows = tables[0]
                want = ["切片", "名称"] + ba_ids
                if header != want:
                    self.err(hno, "TABLE_HEADER", "发布切片表头必须为 |%s|" % "|".join(want))
                for rno, cells in rows:
                    if not cells or not re.match(r"^RS-\d+$", cells[0]):
                        self.err(rno, "SLICE_ID", "切片 ID 必须形如 RS-nnn")
                        continue
                    slices.add(cells[0])
                    for k in range(2, len(want)):
                        val = cells[k] if k < len(cells) else ""
                        if val != "X":
                            self.err(rno, "COVERAGE",
                                     "切片 %s 未覆盖骨干活动 %s（端到端竖条禁止空洞，实际: %r）"
                                     % (cells[0], want[k], val))
        if not slices:
            self.err(start + 1, "SLICE_NONE", "故事地图缺少发布切片（RS-nnn）")
        return slices

    # ---- 5 用户故事 ----
    def _stories(self, sec, slices, name="5. 用户故事"):
        start, end = sec[name]
        story_heads = [(i, self.lines[i]) for i in range(start + 1, end)
                       if self.lines[i].startswith("### ")]
        if not story_heads:
            self.err(start + 1, "STORY_NONE", "用户故事章节为空")
            return
        seen_ids = set()
        stories = {}
        blocks = []
        for k, (lineno, head) in enumerate(story_heads):
            stop = story_heads[k + 1][0] if k + 1 < len(story_heads) else end
            blocks.append((lineno, stop, head[4:].strip()))
        for lineno, stop, title_text in blocks:
            m = re.match(r"^(US-\d{3})\s+\S", title_text)
            if not m:
                self.err(lineno + 1, "STORY_ID", "故事标题必须形如 '### US-nnn 标题'，实际: %r" % title_text)
                continue
            sid = m.group(1)
            if sid in seen_ids:
                self.err(lineno + 1, "DUP_ID", "故事 ID 重复: %s" % sid)
            seen_ids.add(sid)
            stories[sid] = {"ac": 0, "lineno": lineno + 1, "priority": None}
            self._story_yaml(lineno + 1, stop, sid, slices, stories[sid])
        # AC 扫描（全章）
        current = None
        ac_positions = []
        for i in range(start + 1, end):
            mh = re.match(r"^### (US-\d{3})\s", self.lines[i])
            if mh:
                current = mh.group(1)
                continue
            ma = re.match(r"^\*\*AC-(US-\d{3})-(\d+)\s+\S.*\*\*$", self.lines[i].strip())
            if ma:
                ac_positions.append((i, current, ma.group(1)))
        for i, owner, ref in ac_positions:
            if owner is None:
                self.err(i + 1, "AC_ORPHAN", "验收块不在任何故事之下")
                continue
            if ref != owner:
                self.err(i + 1, "AC_STORY", "验收块 %s 挂在故事 %s 之下（引用了不存在/不一致的故事）"
                         % ("AC-" + ref, owner))
                continue
            stories[owner]["ac"] += 1
            body_end = end
            for j in range(i + 1, end):
                if re.match(r"^\*\*AC-", self.lines[j].strip()) or self.lines[j].startswith("### "):
                    body_end = j
                    break
            gwt = {"Given": False, "When": False, "Then": False}
            for j in range(i + 1, body_end):
                mb = re.match(r"^-\s+(Given|When|Then)\s+\S", self.lines[j])
                if mb:
                    gwt[mb.group(1)] = True
            for k, ok in gwt.items():
                if not ok:
                    self.err(i + 1, "AC_GWT", "故事 %s 的验收块缺少 %s 行" % (owner, k))
        for sid, info in stories.items():
            if info["priority"] in ("Must", "Should", "Could") and info["ac"] == 0:
                self.err(info["lineno"], "AC_MISSING", "故事 %s（%s）没有任何 BDD 验收块" % (sid, info["priority"]))

    def _story_yaml(self, body_start, stop, sid, slices, info):
        lines = self.lines
        j = body_start  # body_start-1 是标题行（1-based 报错误导），从标题下一行起
        while j < stop and not lines[j].strip():
            j += 1
        if j >= stop or lines[j].strip() != "```yaml":
            self.err(body_start, "YAML_BLOCK", "故事 %s 标题后必须紧跟 ```yaml 机读块" % sid)
            return
        block = []
        k = j + 1
        closed = False
        while k < stop:
            if lines[k].strip() == "```":
                closed = True
                break
            block.append((k + 1, lines[k]))
            k += 1
        if not closed:
            self.err(body_start, "YAML_BLOCK", "故事 %s 的 yaml 块未闭合" % sid)
            return
        fields = {}
        for bno, raw in block:
            if not raw.strip():
                continue
            if re.match(r"^\s+-\s", raw) or raw.startswith("- ") or raw.startswith("  "):
                self.err(bno, "YAML_SUBSET", "yaml 块超出严格子集（禁止列表/缩进续行）: %r" % raw)
                continue
            m = re.match(r"^([A-Za-z-]+):\s*(.*)$", raw)
            if not m:
                self.err(bno, "YAML_SUBSET", "yaml 块行必须是 key: value: %r" % raw)
                continue
            fields[m.group(1)] = (bno, m.group(2).strip())
        if set(fields) != {"id", "slice", "priority", "invest"}:
            self.err(block[0][0] if block else body_start, "YAML_KEYS",
                     "yaml 块字段集合必须恰为 id/slice/priority/invest，实际: %s" % sorted(fields))
        if "id" in fields and fields["id"][1] != sid:
            self.err(fields["id"][0], "YAML_ID", "yaml id=%r 与标题 %s 不一致" % (fields["id"][1], sid))
        if "priority" in fields:
            p = fields["priority"][1]
            if p not in PRIORITY_ENUM:
                self.err(fields["priority"][0], "PRIORITY", "priority 必须为 %s，实际: %r"
                         % ("/".join(PRIORITY_ENUM), p))
            else:
                info["priority"] = p
        if "slice" in fields:
            s = fields["slice"][1]
            if not s:
                self.err(fields["slice"][0], "YAML_SUBSET", "slice 值为空（疑似列表写法，超出子集）")
            elif s not in slices:
                self.err(fields["slice"][0], "SLICE", "slice %r 未在故事地图发布切片中定义" % s)
        if "invest" in fields:
            bno, v = fields["invest"]
            self._invest(bno, sid, v, info)

    def _invest(self, bno, sid, v, info):
        if not (v.startswith("{") and v.endswith("}")):
            self.err(bno, "INVEST", "invest 必须为单行内联字典 {...}")
            return
        inner = v[1:-1]
        got = {}
        for part in inner.split(","):
            if not part.strip():
                continue
            m = re.match(r"^([A-Za-z]+):\s*(true|false)$", part.strip())
            if not m:
                self.err(bno, "INVEST", "invest 项必须为 key: true|false，非法片段: %r" % part)
                return
            got[m.group(1)] = m.group(2) == "true"
        if set(got) != set(INVEST_KEYS):
            self.err(bno, "INVEST", "invest 六项必须齐全: %s，实际: %s"
                     % ("/".join(INVEST_KEYS), sorted(got)))
            return
        for k in INVEST_KEYS:
            if not got[k]:
                self.warnings.append("L%d [INVEST_FALSE] %s invest.%s=false（LLM 判项，仅报告）" % (bno, sid, k))

    # ---- 6 NFR ----
    def _nfr(self, sec, name):
        for hno, header, rows in self._one_table(sec, name, "NFR 表"):
            if header != ["维度", "指标化要求", "验证方式"]:
                self.err(hno, "TABLE_HEADER", "NFR 表头必须为 |维度|指标化要求|验证方式|，实际: %s" % header)
            if not rows:
                self.err(hno, "TABLE_ROWS", "NFR 至少 1 行")
            for rno, cells in rows:
                req = cells[1] if len(cells) > 1 else ""
                if not re.search(r"\d", req):
                    self.err(rno, "QUANT", "NFR 指标化要求必须含量化数字: %r" % req)

    # ---- 7 约束 ----
    def _constraints(self, sec, name):
        for hno, header, rows in self._one_table(sec, name, "约束表"):
            if header != ["类型", "内容", "来源"]:
                self.err(hno, "TABLE_HEADER", "约束表头必须为 |类型|内容|来源|")
            if not rows:
                self.err(hno, "TABLE_ROWS", "约束至少 1 行（确无约束时写 类型=无 并注明理由）")

    # ---- 8 WON'T ----
    def _wont(self, sec, name):
        start, end = sec[name]
        for i in range(start + 1, end):
            if self.lines[i].startswith("- "):
                return
        self.err(start + 1, "WONT", "WON'T 清单不得为空：显式列出本期不做项，或写 '- 本期无排除项：理由'")

    # ---- 9 对标 ----
    def _benchmark(self, sec, name):
        start, end = sec[name]
        tables = _parse_tables(self.lines, start + 1, end)
        if not tables:
            self.err(start + 1, "TABLE", "对标覆盖矩阵缺少数格")
            return
        hno, header, rows = tables[0]
        want = ["对标项目", "版本或提交", "功能", "引用锚点", "处置", "理由"]
        if header != want:
            self.err(hno, "TABLE_HEADER", "对标矩阵表头必须为 |%s|" % "|".join(want))
        if not rows:
            self.err(hno, "TABLE_ROWS", "对标矩阵至少 1 行（无对标须显式声明）")
        for rno, cells in rows:
            def cell(i):
                return cells[i] if i < len(cells) else ""
            if not re.match(r"^https?://", cell(3)):
                self.err(rno, "CITE", "对标条目引用锚点必须是 URL（防幻觉）: %r" % cell(3))
            if cell(4) not in DISPOSITION_ENUM:
                self.err(rno, "DISPOSITION", "处置必须为 采纳/有意不做/待议，实际: %r" % cell(4))
            if not cell(5):
                self.err(rno, "TABLE_CELL", "对标条目理由不得为空（有意不做必须给理由）")

    # ---- 10 跨切面 ----
    def _crosscut(self, sec, name):
        for hno, header, rows in self._one_table(sec, name, "跨切面决策表"):
            if header != ["维度", "结论", "理由", "ADR"]:
                self.err(hno, "TABLE_HEADER", "跨切面表头必须为 |维度|结论|理由|ADR|")
            dims = {cells[0] for cells in (r[1] for r in rows) if cells}
            for need in REQUIRED_CROSSCUT:
                if need not in dims:
                    self.err(hno, "CROSSCUT", "跨切面必答题缺少维度: %s" % need)
            for rno, cells in rows:
                if len(cells) >= 2 and not cells[1]:
                    self.err(rno, "TABLE_CELL", "跨切面维度 %s 结论不得为空（可以是'不需要'，但必须有决定和理由）"
                             % (cells[0] if cells else "?"))
                adr = cells[3] if len(cells) > 3 else ""
                if adr and not re.match(r"^(无|ADR-\d{4})$", adr):
                    self.err(rno, "ADR_REF", "ADR 列必须为 无 或 ADR-nnnn: %r" % adr)

    # ---- 11 假设 ----
    def _assumptions(self, sec, name):
        start, end = sec[name]
        ledger = self._subsection(sec, name, "假设台账")
        if ledger:
            tables = _parse_tables(self.lines, ledger[0], ledger[1])
            if tables:
                hno, header, rows = tables[0]
                if header != ["ID", "内容", "已确认", "负责人"]:
                    self.err(hno, "TABLE_HEADER", "假设台账表头必须为 |ID|内容|已确认|负责人|")
                for rno, cells in rows:
                    if not cells or not re.match(r"^ASM-\d+$", cells[0]):
                        self.err(rno, "ASM_ID", "假设 ID 必须形如 ASM-nn")
                    if len(cells) > 2 and cells[2] not in ("Y", "N"):
                        self.err(rno, "ASM_CONFIRM", "已确认列必须为 Y/N: %r" % cells[2])
            else:
                self.err(start + 1, "TABLE", "假设台账缺少数格")
        openq = self._subsection(sec, name, "开放问题")
        if openq:
            has = False
            for i in range(openq[0] + 1, openq[1]):
                if self.lines[i].strip().startswith("- "):
                    has = True
                    break
                if self.lines[i].strip() and not self.lines[i].startswith("###"):
                    has = True
                    break
            if not has:
                self.warn(openq[0] + 1, "OPEN_Q", "开放问题为空（若确无问题请写 '- 无'）")


def lint_text(text):
    lint = Lint(text)
    lint.run()
    return lint.errors, lint.warnings


def main(argv):
    quiet = "-q" in argv
    paths = [a for a in argv if not a.startswith("-")]
    if not paths:
        print("usage: python reqlint.py <spec.md> [-q]")
        return 2
    total = 0
    for p in paths:
        with open(p, "r", encoding="utf-8") as f:
            errors, warnings = lint_text(f.read())
        for w in warnings:
            print("WARN  " + w)
        for e in errors:
            print("ERROR " + e)
        total += len(errors)
        if not quiet:
            print("%s: %d error(s), %d warning(s)" % (p, len(errors), len(warnings)))
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
