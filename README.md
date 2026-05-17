# My Skills

个人 Claude Skills 集合，用于增强 Claude 在特定任务上的表现。

## Skills

### patent-analysis

专利分析 skill，支持从 PDF 提取专利文本和附图，生成结构化分析数据，输出中文 Word 分析报告。

使用方式：在 Claude 中提及「patent-analysis skill」即可加载。

## 目录结构

```
skills-repo/
├── patent-analysis/       # 专利分析 skill
│   ├── SKILL.md           # 主指令文件
│   ├── scripts/           # Python 工具脚本
│   └── references/        # 参考文档
├── .gitignore
└── README.md
```
