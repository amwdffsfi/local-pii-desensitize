---
name: local-pii-desensitize
description: 本地敏感信息脱敏工具。当用户要求处理含身份证号/手机号/姓名/住址/银行卡等隐私的 Word(docx)/Excel(xlsx,csv)/PPT(pptx)/PDF/文本/图片(扫描件,截图,png,jpg等)、要求"脱敏"或"先脱敏"时触发。纯本地、不联网、可跨工作空间复用。
---

# 文档/图片敏感信息脱敏（Word / Excel / PPT / PDF / 文本 / 图片）

## 适用场景
- 用户拿到含隐私的 Word / Excel / PPT / PDF / 文本 / 图片(扫描件,截图)，需要脱敏后再分析或外发
- 用户说"先脱敏""脱敏一下""去掉敏感信息""打码"

## 脱敏规则
- 身份证号（18 位）：保留前 6 后 4，中间 8 位打码 → `360902********1234`
- 手机号（11 位）：保留前 3 后 4 → `138****5678`
- 姓名（标签后 2-4 字）：留姓遮名 → `张**`
- 住址（标签含：住址/地址/住所地/户籍地/户籍/居住地址/现住址/通讯地址/家庭住址/联系地址）：保留前 6 个字符（大致到市/区），其余全打星 → `浙江省杭州市*****************`
- 银行卡（16-19 位）：保留前 4 后 4
- 独立出生日期（明文，如 `1990-01-01` / `1990年1月1日`）：数字全打码、保留格式 → `****-**-**`

**图片与文本的差异（重要）**：
- 文本/文档：按上述"温和规则"保留部分（如前 6 后 4），便于核对同一人/地区。
- 图片（扫描件/截图）：隐私字段值在图上**整段物理黑块遮盖**（最安全，防肉眼与再 OCR 读出）；同时额外输出 `<原名>_脱敏版.txt` 提取文本脱敏版（温和保留，便于核对）。

## 使用方法
### 统一入口（推荐）
脚本 `desensitize_any.py` 按扩展名自动路由，不用关心格式：
```
python desensitize_any.py "D:\文档\身份信息.docx"
```
支持 `.txt .pdf .docx .xlsx .xlsm .csv .pptx .png .jpg .jpeg .bmp .tif .tiff`。
输出到同目录 `<原名>_脱敏版.<原扩展名>`（图片类另生成 `<原名>_脱敏版.txt`），原文件不动。

### 文本 / PDF
脚本 `desensitize.py`（纯标准库，无需联网）：
```
python desensitize.py input.txt  -o output.txt
python desensitize.py input.pdf  -o output.txt   # 需 pip install pdfplumber
```
PDF 解析优先本地；如必须云端 OCR，先与用户确认后再处理。

### Word(docx)
脚本 `desensitize_docx.py`（依赖 `python-docx`）：
```
python desensitize_docx.py "D:\文档\身份信息.docx"
```
逐段落、表格单元格、页眉页脚打码，保留原文档结构。

### Excel(xlsx/csv)
脚本 `desensitize_xlsx.py`（xlsx 依赖 `openpyxl`；CSV 用标准库）：
```
python desensitize_xlsx.py "D:\文档\名单.xlsx"
```
遍历每个单元格 / 字段文本打码；带表头列（姓名/身份证号/手机号/住址/银行卡）整列套规则。**注意**：Excel 中身份证、银行卡等长号码请设为「文本」格式，否则会被存为数字而跳过脱敏。

### PPT(pptx)
脚本 `desensitize_pptx.py`（依赖 `python-pptx`）：
```
python desensitize_pptx.py "D:\文档\汇报.pptx"
```
遍历文本框 run、表格单元格 run、幻灯片备注打码，保留原格式。

### 图片（扫描件 / 截图）—— 本地 OCR + 物理打码
脚本 `desensitize_image.py`（依赖 `Pillow` + `pytesseract` + 本地 `tesseract` 引擎）：
```
python desensitize_image.py "D:\文档\证件截图.png"
```
流程：本地 OCR（chi_sim+eng，不联网）→ 对每个命中敏感规则的词在图上画黑块 → 另存副本；同时输出提取文本脱敏版 `.txt`。

**OCR 引擎与中文包（已装好，换新机只需重装一次）**：
- 引擎：本地 `tesseract`（UB-Mannheim 版）。安装：`winget install --id UB-Mannheim.TesseractOCR -e`，或官网下载。
- 中文包：`chi_sim.traineddata` 已随本 Skill 放在 `tessdata/` 目录（含 eng、osd），脚本通过 `TESSDATA_PREFIX` 自动指向，**不依赖系统目录、不联网**。
- 若引擎缺失，脚本仅提示安装，**绝不回退到云端 OCR**（隐私红线）。

## 处理原则
- 本地处理，绝不主动外发原始文件
- 基于脱敏版做分析；联网查法规只用脱敏内容
- 图片 OCR 优先本地；如本地引擎不可用，宁可提示安装也不默认云端
- 不构成法定保密义务，正式案子的核心材料仍应走执业律师
