#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地敏感信息脱敏工具（纯标准库，无需联网）
用法：
  python desensitize.py input.txt  -o output.txt
  python desensitize.py input.pdf  -o output.txt   # 需要 pdfplumber
支持识别并打码：身份证号、手机号、姓名（标签后）、住址（标签后）、银行卡、独立出生日期
"""
import re
import sys
import os

# 1. 身份证号 18 位（最后一位可能是 X）
ID_CARD_RE = re.compile(
    r'\b\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx]\b'
)
# 2. 手机号 11 位（1 开头，第二位 3-9）
PHONE_RE = re.compile(r'\b1[3-9]\d{9}\b')
# 3. 姓名：标签后紧跟 2-4 个汉字，如 "姓名：张三" "名字:李四"
NAME_RE = re.compile(r'(姓名|名字|户名|持卡人)[\s:：]*([一-龥]{2,4})')
# 4. 住址/地址：标签后跟较长文本，打码中间（不含 \s，避免跨行贪婪）
ADDR_RE = re.compile(
    r'(住址|地址|住所地|户籍地|户籍|居住地址|现住址|通讯地址|家庭住址|联系地址)[\s:：]*'
    r'([一-龥0-9a-zA-Z号楼栋单元室号街道路区市县省]+)'
)
# 5. 银行卡（可选）
BANK_RE = re.compile(r'\b\d{16,19}\b')
# 6. 独立出生日期（身份证已脱生日段，但数据里另写的明文生日需单独处理）
#    匹配 1990-01-01 / 1990年01月01日 / 1990.01.01 / 1990/1/1 等
BIRTH_RE = re.compile(r'\b\d{4}[-/年.]+\d{1,2}[-/月.]+\d{1,2}日?\b')


def mask_id_card(m):
    s = m.group(0)
    return s[:6] + '*' * 8 + s[-4:]


def mask_phone(m):
    s = m.group(0)
    return s[:3] + '****' + s[-4:]


def mask_name(m):
    label, name = m.group(1), m.group(2)
    masked = name[0] + '*' * (len(name) - 1) if len(name) > 1 else '*'
    return f'{label}：{masked}'


def mask_addr(m):
    # 地址脱敏：保留前 6 个字符（大致到市/区），其余全打星，隐藏区县以下具体位置
    label, addr = m.group(1), m.group(2)
    keep = 6
    if len(addr) <= keep:
        masked = addr[0] + '*' * (len(addr) - 1)
    else:
        masked = addr[:keep] + '*' * (len(addr) - keep)
    return f'{label}：{masked}'


def mask_birth(m):
    # 保留原分隔格式（含 年/月/日 汉字），仅将数字打码
    return re.sub(r'\d', '*', m.group(0))


def desensitize_text(text):
    text = BIRTH_RE.sub(mask_birth, text)
    text = NAME_RE.sub(mask_name, text)
    text = ADDR_RE.sub(mask_addr, text)
    text = ID_CARD_RE.sub(mask_id_card, text)
    text = PHONE_RE.sub(mask_phone, text)
    text = BANK_RE.sub(
        lambda m: m.group(0)[:4] + '*' * (len(m.group(0)) - 8) + m.group(0)[-4:],
        text,
    )
    return text


def extract_pdf(path):
    try:
        import pdfplumber
    except ImportError:
        raise RuntimeError(
            "未安装 pdfplumber，无法读取 PDF。请先安装：pip install pdfplumber，"
            "或先把 PDF 转成 txt 再处理。"
        )
    out = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            out.append(page.extract_text() or '')
    return '\n'.join(out)


def run(src, out=None):
    """处理 txt/pdf：读取 -> 脱敏 -> 另存副本，返回输出路径。原文件不动。"""
    if not os.path.exists(src):
        raise FileNotFoundError(f"文件不存在: {src}")
    if src.lower().endswith('.pdf'):
        text = extract_pdf(src)
    else:
        with open(src, encoding='utf-8', errors='ignore') as f:
            text = f.read()
    result = desensitize_text(text)
    if out is None:
        base, ext = os.path.splitext(src)
        out = base + "_脱敏版" + ext
    with open(out, 'w', encoding='utf-8') as f:
        f.write(result)
    return out


def main():
    if len(sys.argv) < 2:
        print("用法: python desensitize.py <输入文件.txt/.pdf> [-o 输出文件]")
        sys.exit(1)
    inp = sys.argv[1]
    outp = sys.argv[sys.argv.index('-o') + 1] if '-o' in sys.argv else None
    if not os.path.exists(inp):
        print(f"文件不存在: {inp}")
        sys.exit(1)
    if inp.lower().endswith('.pdf'):
        text = extract_pdf(inp)
    else:
        with open(inp, encoding='utf-8', errors='ignore') as f:
            text = f.read()
    result = desensitize_text(text)
    if outp:
        with open(outp, 'w', encoding='utf-8') as f:
            f.write(result)
        print(f"脱敏完成，已写入: {outp}")
    else:
        print(result)


if __name__ == '__main__':
    main()
