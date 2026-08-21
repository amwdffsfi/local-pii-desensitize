# -*- coding: utf-8 -*-
"""统一脱敏入口：按扩展名自动路由到对应处理器（无需关心格式）。
用法: python desensitize_any.py <输入文件>
支持: .txt .pdf .docx .xlsx .xlsm .csv .pptx .png .jpg .jpeg .bmp .tif .tiff
输出: <输入目录>/<文件名>_脱敏版.<原扩展名>（原文件不动）
      图片类还会额外输出 <文件名>_脱敏版.txt（提取文本脱敏版）
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

DISPATCH = {
    '.txt': 'desensitize',
    '.pdf': 'desensitize',
    '.docx': 'desensitize_docx',
    '.xlsx': 'desensitize_xlsx',
    '.xlsm': 'desensitize_xlsx',
    '.csv': 'desensitize_xlsx',
    '.pptx': 'desensitize_pptx',
    '.png': 'desensitize_image',
    '.jpg': 'desensitize_image',
    '.jpeg': 'desensitize_image',
    '.bmp': 'desensitize_image',
    '.tif': 'desensitize_image',
    '.tiff': 'desensitize_image',
}


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    if len(sys.argv) < 2:
        print("用法: python desensitize_any.py <输入文件.txt/.pdf/.docx/.xlsx/.csv/.pptx/.png/.jpg/.jpeg/.bmp/.tif/.tiff>")
        sys.exit(1)
    src = sys.argv[1]
    if not os.path.exists(src):
        print(f"文件不存在: {src}")
        sys.exit(1)
    ext = os.path.splitext(src)[1].lower()
    mod_name = DISPATCH.get(ext)
    if not mod_name:
        print(f"不支持的格式: {ext}（支持: {', '.join(sorted(DISPATCH))}）")
        sys.exit(1)
    m = load_module(mod_name)
    out = m.run(src)
    print(f"脱敏副本已保存: {out}")
    if ext in ('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff'):
        base = os.path.splitext(src)[0]
        print(f"提取文本脱敏版已保存: {base}_脱敏版.txt")


if __name__ == '__main__':
    main()
