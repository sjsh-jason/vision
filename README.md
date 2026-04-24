# Vision 视觉识别技能

多模型视觉 API 调用工具，支持 OCR 文字提取、代码错误检测、UI 设计分析、需求文档解析、PRD 文档生成。

## 功能特性

- **多模型支持**：豆包、智谱 GLM、OpenAI、通义千问等
- **多种分析模式**：OCR、代码错误、UI 设计、需求文档、PRD 生成
- **智能压缩**：自动压缩大图片，优化 API 调用
- **灵活配置**：YAML 配置文件，支持环境变量

## 快速开始

### 基本用法

```bash
python3 vision.py <图片路径> [模式] [--model <模型名>]
```

### 模式说明

| 模式 | 说明 |
|------|------|
| `ocr` | 提取图片中的文字内容（默认） |
| `code` | 分析代码截图中的错误和问题 |
| `ui` | 分析 UI 设计样式、布局、配色 |
| `doc` | 解析产品需求文档、原型图 |
| `prd` | 根据 UI 界面生成完整的产品需求文档 |

### 示例

```bash
# OCR 文字提取（默认豆包模型）
python3 vision.py /path/to/screenshot.png

# 分析代码错误
python3 vision.py /path/to/error.png code

# 使用智谱模型
python3 vision.py /path/to/image.png ocr --model zhipu

# 使用 OpenAI 模型分析 UI
python3 vision.py /path/to/design.png ui --model openai

# 自定义提示词
python3 vision.py /path/to/image.png "分析这张图片的配色方案"
```

## 模型配置

配置文件：`vision_config.yaml`

### 可用模型

| 模型名 | 描述 | 特点 |
|--------|------|------|
| `doubao` | 豆包 doubao-seed-2-0 | 代码理解能力强（默认） |
| `zhipu` | 智谱 GLM-4V-Flash | 免费额度大 |
| `zhipu_ocr` | 智谱 GLM-OCR | 专用 OCR 模型 |
| `openai` | OpenAI GPT-4o | 综合能力强 |
| `qwen` | 通义千问 qwen-vl-max | 阿里云模型 |

### 切换模型

三种方式：

1. **命令行参数**
   ```bash
   python3 vision.py image.png ocr --model zhipu
   ```

2. **环境变量**
   ```bash
   export VISION_MODEL=zhipu
   python3 vision.py image.png ocr
   ```

3. **修改配置文件**
   编辑 `vision_config.yaml`，修改 `default_model` 字段

### 添加新模型

在 `vision_config.yaml` 的 `models` 部分添加：

```yaml
new_model:
  name: "模型显示名称"
  provider: "提供商"
  api_url: "API 端点 URL"
  api_key: "API Key 或 ${环境变量名}"
  model_id: "模型 ID"
  max_tokens: 4096
  api_format: "openai"  # openai|zhipu|zhipu_ocr|doubao|anthropic|dashscope
  image_format: "base64_url"  # base64_url|base64_source|multipart
```

## API 格式说明

| 格式 | 适用模型 | 特点 |
|------|---------|------|
| `openai` | OpenAI、豆包等 | 标准兼容格式 |
| `zhipu` | 智谱 GLM | 不支持 max_tokens |
| `zhipu_ocr` | 智谱 OCR | multipart/form-data 上传 |
| `doubao` | 豆包 | content 数组中的 base64 |
| `anthropic` | Anthropic | source 对象格式 |
| `dashscope` | 通义千问 | 阿里云特殊格式 |

## 依赖

可选依赖（未安装时自动降级）：

- `pyyaml` - YAML 配置解析
- `Pillow` - 图片压缩处理

安装：
```bash
pip install pyyaml Pillow
```

## 作为 Claude Code 技能使用

在 Claude Code 中调用：

```
/vision <图片路径> [模式] [--model <模型名>]
```

示例：
```
/vision /path/to/screenshot.png ocr
/vision /path/to/error.png code --model zhipu
```

## 许可证

MIT License
