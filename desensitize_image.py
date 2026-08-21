# -*- coding: utf-8 -*-
"""图片敏感信息脱敏（本地 OCR + 物理打码）

依赖: Pillow, pytesseract, 本地 tesseract 引擎(需含 chi_sim 中文包)
用法: python desensitize_image.py <图片> [-o 输出图片]
支持: .png .jpg .jpeg .bmp .tif .tiff
流程:
  1. 本地 OCR 提取图片文字 + 每个词的坐标 (chi_sim+eng, 全程不联网)
  2. 对命中敏感规则的词, 在图上对应位置画黑色块物理遮盖
  3. 另存脱敏图片副本 (原图不动), 同时输出提取文本脱敏版 .txt
隐私红线: 纯本地 OCR, 绝不默认走云端; 引擎缺失仅提示安装, 不回退云端。
"""
import os
import sys
import importlib.util

from PIL import Image, ImageDraw
import pytesseract

HERE = os.path.dirname(os.path.abspath(__file__))


def find_tesseract():
    """探测本地 tesseract 可执行文件; 优先常见安装路径, 再回退 PATH。"""
    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    import shutil
    p = shutil.which("tesseract")
    return p


TESS = find_tesseract()


def _load_desens_text():
    spec = importlib.util.spec_from_file_location(
        "desensitize", os.path.join(HERE, "desensitize.py")
    )
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.desensitize_text


desensitize_text = _load_desens_text()

BLACK = (0, 0, 0)


def require_engine():
    if not TESS:
        raise RuntimeError(
            "未检测到本地 tesseract OCR 引擎。请先安装(纯本地, 保护隐私):\n"
            "  方式一: winget install --id UB-Mannheim.TesseractOCR -e\n"
            "  方式二: 官网 https://github.com/UB-Mannheim/tesseract/wiki 下载安装\n"
            "安装时务必勾选 'Additional language data -> chi_sim'(中文语言包)。\n"
            "本工具坚持本地 OCR, 绝不默认走云端。"
        )
    tessdata = os.path.join(HERE, "tessdata")
    if not os.path.exists(os.path.join(tessdata, "chi_sim.traineddata")):
        raise RuntimeError(
            "缺少中文语言包 chi_sim。本工具已自带 tessdata 目录, 请将 chi_sim.traineddata 放入:\n"
            f"  {tessdata}\n"
            "下载(任选, 国内可走 jsdelivr 镜像):\n"
            "  https://cdn.jsdelivr.net/gh/tesseract-ocr/tessdata_fast@main/chi_sim.traineddata\n"
            "  https://github.com/tesseract-ocr/tessdata_fast/raw/main/chi_sim.traineddata"
        )


def ocr_image(path):
    img = Image.open(path).convert("RGB")
    # 强制使用本 Skill 自带 tessdata(含 chi_sim 中文包), 不依赖系统目录
    os.environ["TESSDATA_PREFIX"] = os.path.join(HERE, "tessdata")
    if TESS:
        pytesseract.pytesseract.tesseract_cmd = TESS
    data = pytesseract.image_to_data(
        img, lang="chi_sim+eng", output_type=pytesseract.Output.DICT
    )
    return img, data


def mask_image(img, data):
    """返回需遮盖的词索引列表与逐行(原, 脱敏)文本。

    图片与文本脱敏策略解耦:
      - 图片: 隐私字段值整段物理黑块遮盖(最安全, 防肉眼/再OCR 读出)
      - 文本: 用温和脱敏(保留前6后4等, 便于核对同一人/地区)
    """
    # 隐私标签关键词: 行内含这些词时, 标签之后整段在图片上全盖(防 OCR 把值识别成乱码漏盖)
    LINE_LABELS = [
        "身份证", "身份号", "证号", "姓名", "名字", "户名", "持卡人",
        "电话", "手机", "联系", "住址", "地址", "住所地", "户籍", "居住",
        "现住", "通讯", "家庭", "出生", "生日", "银行卡", "账号", "卡号",
    ]
    draw = ImageDraw.Draw(img)
    n = len(data.get("text", []))
    # 按行分组: (block, par, line)
    lines = {}
    for i in range(n):
        txt = (data["text"][i] or "").strip()
        if not txt:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append(i)

    masked_words = []
    line_texts = []
    for key in sorted(lines.keys()):
        idxs = sorted(lines[key], key=lambda i: data["left"][i])
        line_chars = []
        offsets = []
        for i in idxs:
            start = len(line_chars)
            line_chars.extend(list(data["text"][i]))
            offsets.append((start, len(line_chars)))
        line_text = "".join(line_chars)
        masked_line = desensitize_text(line_text)  # 文本版(温和)
        # 图片遮盖: 正则命中字符 + 标签之后整段兜底(图片全盖)
        covered = [
            j
            for j in range(len(line_text))
            if j < len(masked_line) and masked_line[j] == "*" and line_text[j] != "*"
        ]
        for kw in LINE_LABELS:
            p = line_text.find(kw)
            if p != -1:
                start_cover = p + len(kw)
                for j in range(start_cover, len(line_text)):
                    covered.append(j)
                break
        covered = sorted(set(covered))
        for wi, (s, e) in enumerate(offsets):
            if any(s <= j < e for j in covered):
                masked_words.append(idxs[wi])
        # 文本版保留温和脱敏结果(不叠加图片全盖)
        line_texts.append((line_text, masked_line))

    for i in masked_words:
        x, y, w, h = (
            data["left"][i],
            data["top"][i],
            data["width"][i],
            data["height"][i],
        )
        draw.rectangle([x, y, x + w, y + h], fill=BLACK)
    return masked_words, line_texts


def run(src, out=None):
    """处理图片: OCR -> 物理打码 -> 另存副本 + 文本脱敏版。返回图片输出路径。"""
    if not os.path.exists(src):
        raise FileNotFoundError(f"文件不存在: {src}")
    require_engine()
    img, data = ocr_image(src)
    base, ext = os.path.splitext(src)
    out_img = out if out else base + "_脱敏版" + ext
    out_txt = base + "_脱敏版.txt"
    masked_words, line_texts = mask_image(img, data)
    img.save(out_img)
    with open(out_txt, "w", encoding="utf-8") as f:
        for _orig, masked in line_texts:
            f.write(masked + "\n")
    return out_img


def main():
    if len(sys.argv) < 2:
        print(
            "用法: python desensitize_image.py <图片.png/.jpg/.jpeg/.bmp/.tif/.tiff> [-o 输出图片]"
        )
        sys.exit(1)
    src = sys.argv[1]
    try:
        out_img = run(src)
    except Exception as e:
        print(f"[错误] {e}")
        sys.exit(1)
    base, _ = os.path.splitext(src)
    print(f"脱敏图片已保存: {out_img}")
    print(f"脱敏文本已保存: {base}_脱敏版.txt")


if __name__ == "__main__":
    main()
