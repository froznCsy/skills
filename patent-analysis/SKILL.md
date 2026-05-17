---
name: patent-analysis
description: >-
  Analyze patent documents from PDF files. Trigger when the user mentions patent analysis, patent reading,
  patent PDF, patent background analysis, claim analysis, patent technology research, prior art search,
  infringement analysis, or any reference to a patent file (especially .pdf). Also trigger when the user
  provides a patent number or patent document and asks for technical analysis, summary, or report generation.
  Supports both text-based and scanned PDFs with OCR fallback. Can search for similar patents online and
  generate a comprehensive Word (.docx) analysis report including technical background, core protection points,
  key technologies, patent figures, and similar patent comparison. The report is generated in Chinese with
  embedded patent drawings.
---

# 专利分析 Skill

## 工作流程总览

```
用户提供专利PDF
  → 提取文本 + 提取附图（含OCR回退）
  → 阅读附图，理解技术方案
  → 联网搜索相似专利
  → LLM 结构化分析专利内容
  → 生成中文 Word 报告（含附图）
```

## 第一步：提取专利文本和附图

使用 `extract_patent_text.py` 脚本从专利 PDF 中提取文本和附图：

```bash
# 仅提取文本
python scripts/extract_patent_text.py <input.pdf> <output.json>

# 提取文本 + 提取所有页面为图片（推荐，用于报告附图）
python scripts/extract_patent_text.py <input.pdf> <output.json> --images-dir <images_dir>
```

**脚本功能：**
- 先用 `pypdf` 提取文本
- 如果文本太少（<100字符），自动启动 OCR（`pdf2image` + `tesseract`）处理扫描件
- `--images-dir` 参数将每一页 PDF 转换为 JPEG 图片，用于报告附图
- 输出结构化 JSON，包含全部文本、页级统计和页面图片路径

**输出 JSON 结构：**
```json
{
  "metadata": { "filename": "xxx.pdf", "page_count": 15, ... },
  "full_text": "专利全文文本...",
  "used_ocr": false,
  "total_characters": 35000,
  "pages": [{"page": 1, "text": "...", "char_count": 2500}, ...],
  "images": [{"page": 1, "filename": "page_001.jpg", "filepath": "..."}, ...]
}
```

**注意：** 从 `full_text` 字段读取文本源。`images` 字段包含各页图片路径。记录 `used_ocr` 以了解是否启用了 OCR。

## 第二步：阅读附图

在分析之前，先读取 `--images-dir` 中保存的附图图片。专利附图通常包含在专利的后面几页（如 Sheet 1 of 2，Sheet 2 of 2 等）。

使用 Read 工具查看附图中的关键信息：
- 流程图（method flow）
- 系统结构图（apparatus configuration）
- 数据图表（experimental results）

将这些附图信息融入到后续的分析中。

## 第三步：联网搜索相似专利

使用 `websearch` 工具搜索相似专利。搜索策略：

1. **提取核心技术关键词**：从专利文本中提取 3-5 个最核心的技术关键词
2. **搜索策略**：
   - 搜索 `site:patents.google.com <核心技术关键词> patent`
   - 搜索 `site:patentscope.wipo.int <核心技术关键词>`
   - 搜索 `<核心技术关键词> 专利 相似技术`
3. **筛选结果**：
   - 识别**同族专利**：相同发明内容、不同专利号（如 US 族、WO 族、EP 族、CN 族等）
   - 识别**高度相似专利**：相同技术领域、解决相同问题、技术方案相近
4. **构建相似专利信息**：专利号、标题、摘要、技术要点、与本专利的异同

## 第四步：专利内容分析

基于提取的文本、附图和搜索到的相似专利信息，按以下框架进行结构化分析。**所有分析内容必须使用中文。**

### 1. 专利基本信息

从专利文本中提取：
- 专利号、标题、专利权人、发明人
- 申请日、公开/授权日
- IPC/CPC 分类号
- 引用文献

### 2. 技术背景

- 专利所属技术领域
- 现有技术方案的特点
- 现有技术的局限性
- 本专利要解决的技术问题

### 3. 核心技术问题

- 现有技术无法解决的关键问题
- 本专利试图克服的技术障碍

### 4. 权利要求分析

逐条分析权利要求（重点关注独立权利要求）：

每条权利要求分析包括：
- **类型**：独立权利要求 / 从属权利要求
- **内容**：权利要求的完整文本
- **分析**：技术特征拆解、保护范围解读
- **figure_pages**（可选）：与该权利要求相关的附图页号列表

### 5. 关键技术方案

- 技术架构和原理
- 方法步骤或装置结构
- 实施方式细节
- 附图中的技术特征
- `figure_pages` 字段标注与各技术点相关的附图页号

### 6. 技术效果与创新点

- 相比现有技术的改进
- 技术效果（效率、性能、成本等）
- 核心创新点总结

### 7. 相似专利对比

将搜索到的相似专利与本专利进行对比：
- 技术方案对比
- 相同点和不同点
- 相互关系和差异

### 8. 总结与评价

对本专利的技术价值、创新性的综合评价。

## 第五步：生成中文 Word 报告（含附图）

将分析结果整理为 `analysis_data.json`。**所有文本内容必须使用中文。** 以下是完整的 JSON 格式：

```json
{
  "patent_info": {
    "patent_number": "US12288670B2",
    "title": "脉冲直流电源用于薄膜沉积",
    "assignee": "应用材料公司",
    "inventors": "Abhijeet Laxman Sangle 等",
    "filing_date": "2022年3月2日",
    "publication_date": "2025年4月29日",
    "ipc_classification": "C23C 14/34, C23C 14/08",
    "cpc_classification": "H01J 37/32064, C23C 14/3485",
    "citations": "US 5,015,493, US 6,455,326"
  },
  "technical_background": "（中文：技术背景分析）",
  "core_problem": "（中文：核心技术问题）",
  "claims_analysis": [
    {
      "type": "独立权利要求",
      "text": "（中文：权利要求原文）",
      "analysis": "（中文：技术特征分析）",
      "figure_pages": [3, 4]
    }
  ],
  "key_technology": [
    {
      "title": "（中文：技术点标题）",
      "description": "（中文：技术点详细说明）",
      "figure_pages": [1, 2]
    }
  ],
  "figure_pages": [3, 4],
  "innovations": "（中文：技术效果与创新点）",
  "similar_patents": [
    {
      "patent_number": "USxxxxxxxxxx",
      "title": "（中文：标题）",
      "analysis": "（中文：技术对比分析）",
      "similarity": "同族专利 / 高度相似"
    }
  ],
  "summary": "（中文：总结与评价）"
}
```

**重要：** 分析数据中的所有文本字段必须使用中文撰写，包括 `technical_background`、`core_problem`、`claims_analysis[].text`、`claims_analysis[].analysis`、`key_technology[].description`、`innovations`、`summary` 等。

生成 Word 报告（需传入图片目录以包含附图）：

```bash
# 带附图
python scripts/generate_report.py analysis_data.json report.docx --images-dir <images_dir>

# 不带附图
python scripts/generate_report.py analysis_data.json report.docx
```

输出文件为**中文标准学术格式**的 `.docx` 文件，包含封面、目录和九个分析章节：
1. 专利基本信息
2. 技术背景
3. 核心技术问题
4. 权利要求分析
5. 关键技术方案
6. 附图说明
7. 技术效果与创新点
8. 相似专利对比
9. 总结与评价

## 完整示例流程

```bash
# 1. 提取专利文本和附图
python scripts/extract_patent_text.py patent.pdf patent_text.json --images-dir patent_figures

# 2. LLM分析：读取 patent_text.json 的内容和 patent_figures/ 中的附图，
#    完成结构化分析，所有内容使用中文
# 3. 联网搜索相似专利（使用 websearch 工具）
# 4. 保存 analysis_data.json
# 5. 生成中文带附图的报告
python scripts/generate_report.py analysis_data.json report.docx --images-dir patent_figures
```

## 依赖安装

如果需要首次安装依赖：

```bash
# 系统依赖（OCR所需）
sudo apt-get install -y tesseract-ocr poppler-utils

# Python依赖
pip install -r scripts/requirements.txt
```

## 注意事项

- 报告中的所有文本必须使用**中文**
- 附图为 PDF 各页的 JPEG 渲染图，专利的正式附图通常在最后几页（带有 "Sheet X of Y" 标记）
- 在 `analysis_data.json` 中使用 `figure_pages` 字段控制报告中嵌入的附图
- 如果图片页包含流程图配合权利要求分析效果更好
