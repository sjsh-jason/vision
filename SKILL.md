---
name: vision
description: "使用视觉模型识别图片内容 - 支持 OCR文字提取、代码错误检测、UI设计分析、需求文档解析、PRD文档生成"
allowed-tools:
  - Bash
  - Read
---

<objective>
使用视觉模型识别图片内容，支持多种分析模式：OCR文字提取、代码错误检测、UI设计分析、产品需求解析、PRD文档生成。
**支持多模型切换**：豆包、智谱、OpenAI、通义千问等。
</objective>

<critical_instruction>
## ⚠️ 重要：图片处理方式

**本技能通过命令行调用外部视觉模型处理图片，不需要将图片传递给当前对话模型。**

### 处理流程
1. 从用户输入中提取图片路径（支持 `[Image #N]` 格式）
2. 使用 Bash 工具执行 `python3 vision.py <图片路径> <模式>`
3. vision.py 内部调用配置的视觉模型 API
4. 返回纯文本分析结果

### ⛔ 禁止事项
- **不要**将图片作为多模态消息传递给当前模型
- **不要**使用 `image_url` 或 `image` 类型的 content
- **不要**让当前模型尝试读取或分析图片

### ✅ 正确做法
- 提取图片路径后，直接调用 Bash 执行 vision.py
- vision.py 会调用专门的视觉模型（豆包/智谱/OpenAI等）
- 只将纯文本结果返回给用户
</critical_instruction>

<usage>
/vision <图片路径> [模式] [--model <模型名>]

## 模式说明
- `ocr` - 提取图片中的文字内容（**默认模式**）
- `code` - 分析代码截图中的错误和问题
- `ui` - 分析UI设计样式、布局、配色
- `doc` - 解析产品需求文档、原型图
- `prd` - 根据UI界面生成完整的产品需求文档（PRD），文档开头会显示原始界面图片

## 模型切换
默认使用豆包模型，可通过以下方式切换：

### 方式一：命令行参数
```
/vision /path/to/image.png ocr --model zhipu
/vision /path/to/image.png ui --model openai
```

### 方式二：环境变量
```bash
export VISION_MODEL=zhipu
/vision /path/to/image.png ocr
```

### 方式三：修改配置文件
编辑 `~/.claude/skills/vision/vision_config.yaml`，修改 `default_model` 字段。

## 可用模型
| 模型名 | 描述 | 特点 |
|--------|------|------|
| `doubao` | 豆包 doubao-seed-2-0 | 代码理解能力强（默认） |
| `zhipu` | 智谱 GLM-4.6V-FlashX | 免费额度大 |
| `openai` | OpenAI GPT-4o | 综合能力强 |
| `qwen` | 通义千问 qwen-vl-max | 阿里云模型 |

## 示例
```
/vision /path/to/screenshot.png                       # OCR 提取文字（默认豆包模型）
/vision /path/to/text.png ocr                         # 提取文字
/vision /path/to/error.png code                       # 分析代码错误
/vision /path/to/design.png ui                        # 分析UI设计
/vision /path/to/prototype.png doc                    # 解析需求文档
/vision /path/to/app-screen.png prd                   # 生成PRD文档（含原始界面图片）
/vision /path/to/image.png "自定义提示词内容"          # 自定义分析
/vision /path/to/image.png ocr --model zhipu          # 使用智谱模型
/vision /path/to/image.png ui --model openai          # 使用 OpenAI 模型
```

## 路径解析规则

### 规则优先级（按顺序判断）
0. **[Image #]格式路径**
   ### 说明
   [Image #]格式路径
   Claude Code 的图片引用格式实际包含路径信息：
   `[Image: source: /path/to/image.png]`

   从该信息中提取出图片本地路径
   ## 示例
   ```
   /vision [Image #1]
   ```
   变为：`/vision   /Volumes/F/截图/截屏2026-04-24 00.58.39.png`

1. **完整绝对路径**（以 `/` 开头）
   - 直接使用原路径
   - 例：`/Volumes/F/截图/test.png` → 直接使用

2. **仅图片名称**（无路径分隔符 `/`）
   - 自动添加默认截图目录前缀：`/Volumes/F/截图/`
   - 例：`截屏2026-04-23.png` → `/Volumes/F/截图/截屏2026-04-23.png`

3. **相对路径**（有路径分隔符但无开头 `/`）
   - 提取第一个目录名进行判断：
     - 若为 `Users` 或 `Volumes` → 前面加 `/` 转为绝对路径
       - 例：`Volumes/F/test.png` → `/Volumes/F/test.png`
     - 否则 → 在项目中搜索该目录名：
       - **找到唯一匹配** → 使用该路径
         - 例：项目中有 `src/assets/`，输入 `assets/img/logo.png` → `{项目根目录}/src/assets/img/logo.png`
       - **找到多个匹配** → 询问用户具体是哪个父目录
       - **未找到** → 询问用户提供完整的父目录路径
</usage>

<process>
1. 解析图片路径和模式参数
2. 根据模式选择对应的提示词模板
3. 加载配置文件，获取模型配置
4. 调用 vision.py 发送请求到视觉 API
5. 返回分析结果供后续处理
</process>

<prompts>
## OCR模式 提示词
请仔细识别图片中的所有文字内容，按原文格式输出。如果有表格，请用 Markdown 表格格式呈现。
 ### 输出格式：
先一句话描述这是个什么图。
你的分析输出内容

## code模式 代码错误分析提示词
这是一张代码截图或错误信息截图。请分析：
1. 代码中存在的错误或潜在问题
2. 错误的原因分析
3. 具体的修复建议
4. 如果是运行时错误，分析错误堆栈
 ### 输出格式：
先一句话描述这是个什么图。
你的分析输出内容

## UI模式 设计分析提示词
请从以下维度分析这个UI设计：
1. **布局结构**：页面布局、组件层级、信息架构
2. **配色方案**：主色、辅色、配色比例、色彩心理学
3. **字体排版**：字号层级、字重、行高、对齐方式
4. **交互元素**：按钮、表单、导航、反馈机制
5. **设计风格**：整体风格定位（扁平/拟物/极简等）
6. **改进建议**：可优化的设计点
 ### 输出格式：
先一句话描述这是个什么图。
你的分析输出内容

## doc模式  解析产品需求文档、原型图输出提示词
请解析这个产品需求文档或原型图：
1. **功能需求**：提取核心功能点
2. **用户流程**：分析用户操作路径
3. **交互逻辑**：界面跳转、状态变化
4. **数据字段**：涉及的输入输出数据
5. **边界条件**：异常情况处理
6. **实现建议**：技术实现思路
 ### 输出格式：
先一句话描述这是个什么图。
你的分析输出内容

## PRD模式 需求文档生成模式提示词
根据UI界面生成完整的产品需求文档（PRD），文档开头会显示原始界面图片，包含：
0. **原始界面展示**：显示原始UI截图
1. **页面整体说明**：定位、风格、适配要求、切换逻辑
2. **顶部导航与信息区**：导航栏、核心信息的表格化描述
3. **核心内容展示区**：基础样式、状态区分、交互细节
4. **底部功能控制区**：功能按钮组、主控制按钮、底部边距
5. **关键交互与动画要求**：滚动、切换、高亮等动画效果
6. **数据与接口依赖**：模块、数据、接口字段的表格化描述
7. **开发注意事项**：性能、精度、兼容性、异常处理、埋点
 ### 输出格式：
先一句话描述这是个什么图。
你的分析输出内容

</prompts>

<execution>
执行以下命令调用视觉 API:

```bash
python3 ~/.claude/skills/vision/vision.py "<图片路径>" "<模式>" [--model <模型名>]
```

参数说明：
- 第一个参数：图片路径（必填）
- 第二个参数：模式（ocr/code/ui/doc/prd 或自定义提示词）
- `--model`：指定模型（可选，不指定则使用默认模型）
</execution>

<configuration>
## 配置文件位置
`~/.claude/skills/vision/vision_config.yaml`

## 添加新模型
在配置文件的 `models` 部分添加新模型：

```yaml
models:
  new_model:
    name: "模型显示名称"
    provider: "提供商名称"
    api_url: "API 端点 URL"
    api_key: "API Key 或 ${环境变量名}"
    model_id: "模型 ID"
    max_tokens: 4096
    # API 格式: openai | anthropic | dashscope
    api_format: "openai"
    # 图片格式: base64_url | base64_source
    image_format: "base64_url"
    description: "模型描述"
```

## API 格式说明
- `openai`：OpenAI 兼容格式（豆包、OpenAI 等）
- `anthropic`：Anthropic 格式（智谱 Anthropic 兼容接口）
- `dashscope`：阿里云 Dashscope 格式

## 图片格式说明
- `base64_url`：`data:image/xxx;base64,...` 格式
- `base64_source`：Anthropic 格式的 source 对象
</configuration>
