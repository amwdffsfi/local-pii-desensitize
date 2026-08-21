# -*- coding: utf-8 -*-
"""Excel(xlsx/xlsm)/CSV 敏感信息脱敏：遍历单元格 / 字段文本打码 -> 另存副本。
特点：识别表头行（第一行）中的列标题（姓名/身份证号/手机号/住址/银行卡/出生日期等），
      对该列全部数据套用对应脱敏规则；无明确列标题的单元格再走通用兜底（覆盖裸露的
      身份证/手机/银行卡格式）。原文件不动；全程本地、不联网。
用法: python desensitize_xlsx.py <输入.xlsx/.xlsm/.csv>
输出: <输入目录>/<文件名>_脱敏版.<原扩展名>
依赖: pip install openpyxl  (CSV 用标准库，无需额外依赖)
注意: Excel 中身份证、银行卡等长号码请设为「文本」格式，否则会被存为数字而跳过脱敏。
"""
import importlib.util
import os
import sys
import csv
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_PY = os.path.join(HERE, "desensitize.py")
spec = importlib.util.spec_from_file_location("desens", SKILL_PY)
desens = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desens)
mask = desens.desensitize_text  # 兜底：无标签但格式明显的（身份证/手机/银行卡等）

# ---- 列级（无标签）脱敏函数 ----
def _mask_id(s):
    return s[:6] + '*' * 8 + s[-4:]

def _mask_phone(s):
    return s[:3] + '****' + s[-4:]

def _mask_name(s):
    s = s.strip()
    if len(s) <= 1:
        return s if not s else '*'
    return s[0] + '*' * (len(s) - 1)

def _mask_addr(s):
    s = s.strip()
    keep = 6
    if len(s) <= keep:
        return s if not s else s[0] + '*' * (len(s) - 1)
    return s[:keep] + '*' * (len(s) - keep)

def _mask_bank(s):
    if len(s) < 8:
        return s
    return s[:4] + '*' * (len(s) - 8) + s[-4:]

def _mask_birth(s):
    return re.sub(r'\d', '*', s)


def _rule_for(header):
    """根据列标题返回对应脱敏函数；无匹配返回 None。"""
    h = header.strip()
    if any(k in h for k in ('姓名', '名字', '持卡人')):
        return _mask_name
    if '身份证' in h:
        return _mask_id
    if any(k in h for k in ('手机', '电话')):
        return _mask_phone
    if any(k in h for k in ('住址', '地址', '户籍', '居住地')):
        return _mask_addr
    if any(k in h for k in ('银行卡', '卡号', '账号', '账户')):
        return _mask_bank
    if any(k in h for k in ('出生', '生日')):
        return _mask_birth
    return None


def _process_rows(rows, has_header=True):
    """rows: list[list[str]]。返回脱敏后的行列。表头行（首行）不脱敏。"""
    if not rows:
        return rows
    col_rules = []
    start = 0
    if has_header:
        header = rows[0]
        col_rules = [_rule_for(h) if isinstance(h, str) else None for h in header]
        start = 1
    out = []
    if has_header:
        out.append(rows[0])
    for ri in range(start, len(rows)):
        row = rows[ri]
        new_row = []
        for ci, c in enumerate(row):
            if isinstance(c, str) and c.strip():
                rule = col_rules[ci] if ci < len(col_rules) else None
                new_row.append(rule(c) if rule else mask(c))
            else:
                new_row.append(c)
        out.append(new_row)
    return out


def run_xlsx(src):
    from openpyxl import load_workbook
    wb = load_workbook(src)
    for ws in wb.worksheets:
        rows = [[c.value if c.value is not None else '' for c in row]
                for row in ws.iter_rows()]
        # 过滤完全空行，避免误判；简单处理：保留原结构
        processed = _process_rows(rows, has_header=True)
        # 写回
        for ri, row in enumerate(processed):
            for ci, val in enumerate(row):
                ws.cell(row=ri + 1, column=ci + 1).value = val
    base, ext = os.path.splitext(src)
    out = base + "_脱敏版" + ext
    wb.save(out)
    return out


def run_csv(src):
    base, ext = os.path.splitext(src)
    out = base + "_脱敏版" + ext
    with open(src, encoding='utf-8-sig', newline='', errors='ignore') as f:
        rows = list(csv.reader(f))
    processed = _process_rows(rows, has_header=True)
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(processed)
    return out


def run(src):
    ext = os.path.splitext(src)[1].lower()
    if ext == '.csv':
        return run_csv(src)
    return run_xlsx(src)


def main():
    if len(sys.argv) < 2:
        print("用法: python desensitize_xlsx.py <输入.xlsx/.xlsm/.csv>")
        sys.exit(1)
    src = sys.argv[1]
    if not os.path.exists(src):
        print(f"文件不存在: {src}")
        sys.exit(1)
    out = run(src)
    print(f"脱敏副本已保存: {out}")


if __name__ == '__main__':
    main()
