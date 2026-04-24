# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

这是一个 Vision 视觉识别技能模块，用于调用多种视觉模型 API 进行图片分析。支持 OCR 文字提取、代码错误检测、UI 设计分析、需求文档解析、PRD 文档生成等模式。

## 核心架构

### 文件结构
- `vision.py` - 主程序，包含模型适配器和 API 调用逻辑
- `vision_config.yaml` - 多模型配置文件（豆包、智谱、OpenAI、通义千问等）
- `SKILL.md` - Claude Code 技能定义文件
- `vision.sh` - Shell 脚本调用示例（备用）

### 模型适配器系统
`vision.py` 使用适配器模式支持多种 API 格式：

| 适配器类 | API 格式 | 适用模型 |
|---------|---------|---------|
| `DoubaoAdapter` | 豆包特殊格式 | doubao-seed-2-0 |
| `ZhipuAdapter` | 智谱格式 | glm-4v-flash |
| `ZhipuOcrAdapter` | 智谱 OCR 专用 | glm-ocr (multipart/form-data) |
| `OpenAIAdapter` | OpenAI 兼容 | gpt-4o |
| `AnthropicAdapter` | Anthropic 格式 | 智谱 Anthropic 兼容接口 |
| `DashscopeAdapter` | 阿里云格式 | qwen-vl-max |

适配器选择逻辑：`get_adapter()` 根据 `api_format` 字段返回对应适配器实例。

### 配置层级
模型选择优先级：
1. 命令行参数 `--model <模型名>`
2. 环境变量 `VISION_MODEL`
3. 配置文件 `default_model` 字段

## 常用命令

### 调用视觉 API
```bash
python3 ~/.claude/skills/vision/vision.py "<图片路径>" "<模式>" [--model <模型名>]
```

模式选项：`ocr`（默认）、`code`、`ui`、`doc`、`prd` 或自定义提示词

### 模型切换示例
```bash
# 使用智谱模型
python3 vision.py /path/to/image.png ocr --model zhipu

# 使用 OpenAI 模型
python3 vision.py /path/to/image.png ui --model openai
```

### 添加新模型
编辑 `vision_config.yaml`，在 `models` 部分添加：
```yaml
new_model:
  name: "模型显示名称"
  api_url: "API 端点"
  api_key: "API Key 或 ${环境变量名}"
  model_id: "模型 ID"
  api_format: "openai|zhipu|zhipu_ocr|doubao|anthropic|dashscope"
  image_format: "base64_url|base64_source|multipart"
```

## 图片处理逻辑

1. 超过 `compress_threshold`（默认 200KB）自动压缩
2. 使用 PIL 转为 JPEG，质量 85，最大尺寸 1920px
3. 若 PIL 未安装，使用原图 base64

## 依赖

可选依赖（未安装时自动降级）：
- `pyyaml` - YAML 配置解析
- `Pillow` - 图片压缩处理

## MCP 服务器

项目启用了 `zai-vision` MCP 服务器，提供专用视觉分析工具（`mcp__zai-vision__*`）。