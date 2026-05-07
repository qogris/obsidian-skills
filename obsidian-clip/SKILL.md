---
name: obsidian-clip
description: "将剪贴板内容（文本、富文本/HTML网页、图片、文件）快速智能导入到 Obsidian 库中，并利用 Gemini 2.5 Flash 生成标题、标签及 100 字摘要。笔记存入 Inbox，其他文件存入 raw 文件夹。"
---

# Obsidian Clip

此技能允许您将系统剪贴板（Clipboard）中的内容（包括网页片段、长文本、图片和系统文件）智能分类并快速保存到 Obsidian 库中。

## 核心功能

- **智能分类**：读取系统剪贴板，自动识别内容类型（文件、图片、文本）并分别处理。
- **AI 自动命名与打标**：根据剪贴板的具体内容（语义或视觉特征）进行智能分析，自动生成准确且概括的文件名及相关的标签。
- **AI 自动摘要**：利用 Gemini 2.5 Flash，为长文本或图片自动生成 100 字以内的概括性摘要，并作为引用块插入 Markdown 笔记顶部。
- **元数据填充**：按照库的规范自动添加 YAML Frontmatter（创建日期、来源、标签等）。
- **自动解析网页片段**：复制网页内容时能够自动识别 HTML，剥离干扰代码并下载图片，最终转换为干净的 Markdown 保存。
- **文件归档**：若剪贴板内容为常规文件（非单独提取的文本或图片），则保持原文件名称直接放入 `raw/` 文件夹。
- **去重处理**：如果文件名已存在，将自动添加时间戳后缀。

## 使用场景

- 看到一段有价值的文字，复制后直接命令：“导入剪贴板到 Inbox”
- 快速记录一个想法：“将剪贴板存入收件箱”
- 网页上看到一张不错的配图，右键复制图片后命令：“将剪贴板的图片存入笔记”
- 在 Finder 中复制了一个 PDF 文档，命令：“把刚复制的文件归档到 Obsidian”

## 工作流程

1. 确认剪贴板中有复制好的文本、图片或文件。
2. 通过 `uv` 运行脚本：`uv run scripts/import_clipboard.py`（自动准备所需的 Python >=3.11 环境和依赖）。
3. 脚本自动判断剪贴板数据类型，并调用新的 `google-genai` SDK 分析内容，生成元数据与摘要。
4. 检查 `Inbox/` 目录下生成的新笔记，或 `raw/` 目录下归档的文件。

## 快捷指令 (Apple Shortcuts) 集成

为了实现真正的无缝抓取，建议在 macOS 中配置“快捷指令”并绑定全局快捷键：
1. 打开“快捷指令” App，新建并命名为“Clip to Obsidian”。
2. 添加操作：**“运行 Shell 脚本”**。
3. 在脚本框中填入以下代码，确保路径正确：
   ```bash
   export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
   # 若脚本未读取 .env，请在此处导出环境变量
   # export GEMINI_API_KEY="your_api_key_here"
   
   cd "/Users/haifeng/Library/CloudStorage/GoogleDrive-qogris@gmail.com/我的云端硬盘/GoogleDrive/HiSync/wiki"
   uv run scripts/import_clipboard.py
   ```
4. 在快捷指令详情页中，为它设置一个全局快捷键（如 `⌥ + ⌘ + V`），即可实现一键导入剪贴板到 Obsidian。

## 注意事项

- 必须在环境变量中配置 `GEMINI_API_KEY` 才能启用 AI 命名与摘要功能。
- 文本和包含图片的 Markdown 笔记保存在 `Inbox/` 下，直接复制的文件保存在 `raw/` 下。
- 剪贴板读取需依赖 macOS 系统级 API（推荐使用 Python 的 `AppKit` 或通过 `osascript`）而非简单的 `pbpaste`，以完美支持文件和图片对象。
