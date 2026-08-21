# 本地隐私脱敏工具（local-pii-desensitize）

一个**纯本地、不联网**的敏感信息脱敏工具，支持 Word / Excel / PPT / PDF / 文本 / 图片（扫描件、截图）。
把含身份证号、手机号、姓名、住址、银行卡、出生日期的文件丢进去，自动打码生成脱敏副本，**原文件不动**。

> 🔔 **声明（请先读）**
> 本项目是**个人维护的轻量级开源工具**，与腾讯公司及其官方产品**无任何隶属关系**。
> 如果您使用 **OpenClaw（小龙虾）/ ClawHub / SkillHub** 等框架，并希望获得更全面的官方能力
> （如人脸 / 车牌识别、近 7 万种实体识别、脱敏后还原等），**推荐优先尝试腾讯官方的
> `has-anonymizer` skill**：`skillhub install has-anonymizer`。
> 本工具定位是「轻量、自主可控、中文 OCR 本地化、全格式一把抓」，适合日常自用与二次修改。

---

## ✨ 特性

- **纯本地运行，隐私不出本机**：脚本不联网、不主动上传任何文件。
- **全格式一把抓**：`.txt .pdf .docx .xlsx .xlsm .csv .pptx .png .jpg .jpeg .bmp .tif .tiff`，一个入口自动识别。
- **中文 OCR 本地化**：自带 `chi_sim` 中文语言包（放在 `tessdata/`），图片脱敏不依赖云端。
- **图片物理打码**：识别出的敏感文字直接在图上画黑块遮盖，防肉眼看、也防他人拿图再 OCR 偷读。
- **Excel 表头智能识别**：按「姓名列 / 身份证列 / 手机号列 / 住址列 / 银行卡列」整列脱敏。
- **规则透明可改**：脱敏就是几个正则，想加邮箱 / 车牌 / 微信号等随时改。

---

## 🛡️ 隐私承诺

- 所有处理在**你自己的电脑本地**完成，不联网、不主动外发原始文件。
- OCR 使用**本地** tesseract 引擎；若引擎缺失，脚本**仅提示安装，绝不回退到云端 OCR**。
- 脱敏副本默认生成在**源文件同目录**的「原名_脱敏版.xxx」，原始文件保持原样。

---

## 📦 安装

### 方式 A：作为 WorkBuddy Skill 安装（推荐 WorkBuddy 用户）
1. 把整个 `local-pii-desensitize/` 文件夹复制到 `C:\Users\你的用户名\.workbuddy\skills\`
2. 重启 WorkBuddy，技能自动加载
3. 在对话中把文件丢给小柒（或任何助手）并说「**先脱敏**」即可自动处理

### 方式 B：纯命令行使用（不需要任何 AI 工具）
1. 安装 Python 3.10+
2. 安装依赖（图片 / Word / Excel / PPT 才需要，纯文本 / PDF 用标准库即可）：
   ```bash
   pip install python-docx openpyxl python-pptx pytesseract Pillow pdfplumber
   ```
3. 想脱敏**图片 / 扫描件**，额外装一次本地 OCR 引擎（不联网识别，隐私最稳）：
   ```bash
   winget install --id UB-Mannheim.TesseractOCR -e
   ```
   中文包 `chi_sim.traineddata` 已随本仓库放在 `tessdata/`，脚本通过 `TESSDATA_PREFIX` 自动指向，**无需手动下载**。

---

## 🚀 用法

### WorkBuddy 中
把文件发给助手，说一句「**先脱敏**」，自动按类型处理。

### 命令行（统一入口，推荐）
```bash
python desensitize_any.py "D:\文档\身份信息.docx"
python desensitize_any.py "D:\文档\名单.xlsx"
python desensitize_any.py "D:\文档\证件截图.png"
```
输出：同目录 `<原名>_脱敏版.<原扩展名>`（图片类另生成 `<原名>_脱敏版.txt` 提取文本）。

### 命令行（分格式脚本）
```bash
python desensitize.py     input.txt  -o output.txt          # 文本 / PDF（PDF 需 pdfplumber）
python desensitize_docx.py   "D:\文档\身份信息.docx"         # Word
python desensitize_xlsx.py   "D:\文档\名单.xlsx"             # Excel / CSV
python desensitize_pptx.py   "D:\文档\汇报.pptx"             # PPT
python desensitize_image.py  "D:\文档\证件截图.png"          # 图片（本地 OCR + 黑块遮盖）
```

---

## 📐 脱敏规则

| 字段 | 规则 | 示例 |
|---|---|---|
| 身份证号（18 位） | 保留前 6 后 4，中间 8 位打码 | `360902********1234` |
| 手机号（11 位） | 保留前 3 后 4 | `138****5678` |
| 姓名（标签后 2-4 字） | 留姓遮名 | `张**` |
| 住址（带标签） | 保留前 6 字符（约到市/区），其余打星 | `浙江省杭州市*****************` |
| 银行卡（16-19 位） | 保留前 4 后 4 | `6222***********0123` |
| 独立出生日期 | 数字全打码、保留格式 | `****-**-**` |

**图片与文本的差异**：
- 文本 / 文档：按上表「温和规则」保留部分，便于核对同一人 / 地区。
- 图片：隐私字段值在图上**整段物理黑块遮盖**（最安全）；同时额外输出提取文本脱敏版 `.txt`（温和保留，便于核对）。

---

## ⚠️ 限制与已知短板（请务必了解）

1. **图片只能盖「文字」，盖不了人脸、车牌等非文字敏感对象**。如需这类能力，请用官方 `has-anonymizer`。
2. **没有「还原」功能**：脱敏是不可逆打码，无法从脱敏版还原原文（官方 HaS / legal-doc-redactor 有 mapping 还原）。
3. **Excel 录入注意**：身份证号、银行卡等长数字请设为「**文本**」格式再录入，否则 Excel 会存成数字（还可能丢精度），脱敏脚本读不到会跳过。
4. **OCR 准确率有限**：扫描件清晰度低时，个别字符可能误识别导致漏盖；已加「标签兜底」（带隐私标签的行整段遮盖）降低风险，但请对关键文件人工复核。
5. **不构成法定保密义务**：本工具是技术辅助，正式法律案件的核心材料仍应走执业律师。

---

## 📁 目录结构

```
local-pii-desensitize/
├── SKILL.md                 # WorkBuddy / OpenClaw 技能定义（加载器读取）
├── desensitize.py           # 文本 / PDF 脱敏（纯标准库）
├── desensitize_docx.py      # Word 脱敏（python-docx）
├── desensitize_xlsx.py      # Excel / CSV 脱敏（openpyxl + 表头识别）
├── desensitize_pptx.py      # PPT 脱敏（python-pptx）
├── desensitize_image.py     # 图片脱敏（本地 OCR + 物理黑块）
├── desensitize_any.py       # 统一入口，按扩展名自动路由
├── tessdata/                # 自带 OCR 语言包（eng / osd / chi_sim），不依赖系统目录
│   ├── eng.traineddata
│   ├── osd.traineddata
│   └── chi_sim.traineddata
├── LICENSE                  # MIT
└── README.md                # 本文件
```

---

## 🆚 与官方腾讯 HaS Anonymizer 的简要对比

| 维度 | 本工具（local-pii-desensitize） | 官方 has-anonymizer |
|---|---|---|
| 定位 | 个人轻量、自主可控 | 腾讯官方、功能全面 |
| 格式 | docx/xlsx/pptx/pdf/图片/文本 | 文本 + 图片 |
| 图片能力 | 盖文字（黑块） | 识别 21 类（含人脸/车牌）+ 近 7 万实体 |
| 还原 | 无 | 有（mapping 还原） |
| 安装 | 复制文件夹 / 命令行 | `skillhub install has-anonymizer` |
| 适合 | 日常自用、想改规则 | 要全面官方能力、OpenClaw 用户 |

---

## 📄 许可证

[MIT License](./LICENSE) — 可自由使用、修改、分发。

> 发布前提醒：LICENSE 中的版权人「amwdffsfi」请替换为你自己的 GitHub 用户名或姓名。

## ❌ 免责声明

本工具按「现状」提供，不作任何明示或暗示担保。使用者应自行评估风险，
因使用本工具导致的任何信息泄露或损失，作者不承担责任。
本工具不能替代执业律师的法定保密义务。
