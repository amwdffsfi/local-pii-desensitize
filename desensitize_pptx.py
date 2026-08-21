# -*- coding: utf-8 -*-
"""PPT(pptx) 敏感信息脱敏：遍历每个形状文本框 run、表格单元格 run、幻灯片备注打码 -> 另存副本。
原文件不动；全程本地、不联网。
用法: python desensitize_pptx.py <输入.pptx>
输出: <输入目录>/<文件名>_脱敏版.pptx
依赖: pip install python-pptx
"""
import importlib.util
import os
import sys
from pptx import Presentation

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_PY = os.path.join(HERE, "desensitize.py")
spec = importlib.util.spec_from_file_location("desens", SKILL_PY)
desens = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desens)
mask = desens.desensitize_text


def mask_runs(container):
    """container 需有 .paragraphs（如 text_frame）。逐 run 脱敏，保留原格式。"""
    for para in container.paragraphs:
        for r in para.runs:
            if r.text and r.text.strip():
                r.text = mask(r.text)


def run(src):
    prs = Presentation(src)
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                mask_runs(shape.text_frame)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        mask_runs(cell.text_frame)
        if slide.has_notes_slide:
            notes = slide.notes_slide
            if notes.notes_text_frame is not None:
                mask_runs(notes.notes_text_frame)
    base, ext = os.path.splitext(src)
    out = base + "_脱敏版" + ext
    prs.save(out)
    return out


def main():
    if len(sys.argv) < 2:
        print("用法: python desensitize_pptx.py <输入.pptx>")
        sys.exit(1)
    src = sys.argv[1]
    if not os.path.exists(src):
        print(f"文件不存在: {src}")
        sys.exit(1)
    out = run(src)
    print(f"脱敏副本已保存: {out}")


if __name__ == '__main__':
    main()
