# -*- coding: utf-8 -*-
"""Word(docx) 敏感信息脱敏：读取 -> 接入 desensitize_text -> 逐段落/表格/页眉页脚打码 -> 另存副本。
原文件不动；全程本地、不联网。
用法: python desensitize_docx.py <输入.docx>
输出: <输入目录>/<文件名>_脱敏版.docx
依赖: pip install python-docx
"""
import importlib.util
import os
import sys
from docx import Document
from docx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_PY = os.path.join(HERE, "desensitize.py")
spec = importlib.util.spec_from_file_location("desens", SKILL_PY)
desens = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desens)
mask = desens.desensitize_text


def mask_para(p):
    text = p.text
    if not text.strip():
        return
    new = mask(text)
    for r in p._p.findall(qn('w:r')):
        p._p.remove(r)
    p.add_run(new)


def run(src):
    doc = Document(src)
    for p in doc.paragraphs:
        mask_para(p)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                txt = cell.text
                if txt.strip():
                    cell.text = mask(txt)
    for section in doc.sections:
        for hp in section.header.paragraphs:
            mask_para(hp)
        for fp in section.footer.paragraphs:
            mask_para(fp)
    base, ext = os.path.splitext(src)
    out = base + "_脱敏版" + ext
    doc.save(out)
    return out


def main():
    if len(sys.argv) < 2:
        print("用法: python desensitize_docx.py <输入.docx>")
        sys.exit(1)
    src = sys.argv[1]
    if not os.path.exists(src):
        print(f"文件不存在: {src}")
        sys.exit(1)
    out = run(src)
    print(f"脱敏副本已保存: {out}")


if __name__ == '__main__':
    main()
