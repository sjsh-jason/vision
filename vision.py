#!/usr/bin/env python3
"""
Vision API 调用脚本 - 支持多模型切换
通过配置文件 vision_config.yaml 定义不同视觉模型
支持多种分析模式：OCR、代码错误、UI设计、需求文档、PRD文档生成
"""

import sys
import os
import base64
import json
import mimetypes
import urllib.request
import urllib.error
import ssl
import time
import re
from io import BytesIO
from pathlib import Path

# 尝试导入 YAML 解析器
try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

# 尝试导入 PIL 用于图片压缩
try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# 配置文件路径
CONFIG_FILE = Path(__file__).parent / "vision_config.yaml"

# 模式提示词模板
PROMPT_TEMPLATES = {
    "ocr": """请仔细识别图片中的所有文字内容，按原文格式输出。
- 如果有表格，请用 Markdown 表格格式呈现
- 如果有列表，请保持原有层级结构
- 如果文字模糊或有遮挡，标注[模糊]或[遮挡]
- 输出纯文字内容，不要添加额外描述""",
    "code": """这是一张代码截图或错误信息截图。请分析：
1. **错误定位**：指出具体的错误位置和类型
2. **原因分析**：解释错误产生的原因
3. **修复方案**：提供具体的代码修复建议
4. **预防措施**：如何避免类似错误

如果是运行时错误，请分析错误堆栈和调用链。
如果是编译错误，请指出语法问题和修正方法。
如果是逻辑错误，请分析代码逻辑缺陷。""",
    "ui": """请从以下维度分析这个UI设计：

## 1. 布局结构
- 页面整体布局方式
- 组件层级和嵌套关系
- 信息架构和视觉层级

## 2. 配色方案
- 主色调和辅助色
- 配色比例和分布
- 色彩心理学分析

## 3. 字体排版
- 字号层级体系
- 字重和行高设置
- 文字对齐和间距

## 4. 交互元素
- 按钮样式和状态
- 表单输入设计
- 导航和反馈机制

## 5. 设计风格
- 整体风格定位
- 设计语言特征
- 与竞品的差异点

## 6. 改进建议
- 可优化的设计点
- 用户体验提升建议""",
    "doc": """请解析这个产品需求文档或原型图：

## 1. 功能需求
- 核心功能点列表
- 功能优先级排序
- 功能依赖关系

## 2. 用户流程
- 用户操作路径
- 关键决策节点
- 流程分支情况

## 3. 交互逻辑
- 界面跳转规则
- 状态变化触发条件
- 操作反馈机制

## 4. 数据字段
- 输入数据要求
- 输出数据格式
- 数据校验规则

## 5. 边界条件
- 异常情况处理
- 错误提示设计
- 空状态处理

## 6. 实现建议
- 技术选型建议
- 架构设计思路
- 潜在技术风险""",
    "prd": """请根据图片中的UI界面，生成一份完整的产品需求文档（PRD）。

**注意**：文档的第一个模块必须显示原始图片，使用以下格式：
- 如果图片路径已知，使用 Markdown 图片语法：`![原始界面](图片路径)`
- 如果图片路径未知，标注：`【原始界面图片 - 请在生成后手动插入】`

参考以下模板结构：

## 0. 原始界面展示

![原始界面]({image_path})

---

## 1. 页面整体说明

- **页面定位**：描述页面的核心功能和定位，与其他页面的关系
- **设计风格**：描述整体视觉风格、配色方案、设计语言
- **适配要求**：屏幕尺寸适配、最小字号、点击热区尺寸等
- **切换逻辑**：与其他页面/模式的切换方式

## 2. 顶部导航与信息区

### 2.1 导航栏（固定顶部）
用表格形式描述：
| 元素 | 说明 | 交互逻辑 | 样式细节 |

### 2.2 核心信息区
- 标题样式：字号、字重、颜色、对齐方式、边距
- 辅助信息：副标题、描述文字的样式
- 互动按钮：位置、样式、交互状态

## 3. 核心内容展示区

### 3.1 基础样式
- 容器布局：边距、滚动方式、overflow处理
- 内容间距：行高、元素间距

### 3.2 内容状态区分
用表格形式描述不同状态：
| 状态 | 字体样式 | 颜色 | 位置逻辑 |

### 3.3 交互细节
- 同步机制：数据同步、状态同步逻辑
- 手动操作：点击、滑动等交互响应
- 辅助功能：开关、提示、辅助模式

## 4. 底部功能控制区

### 4.1 功能按钮组
用表格形式描述：
| 按钮标识 | 图标说明 | 状态切换 | 交互逻辑 | 样式细节 |

### 4.2 主控制按钮
- 布局方式：排列方式、间距、对齐
- 按钮详情：尺寸、样式、交互动画

### 4.3 底部边距
- 安全区适配、底部预留边距

## 5. 关键交互与动画要求

列出核心动画效果：
1. 滚动动画：方式、时长、触发条件
2. 状态切换动画：效果、时长
3. 页面切换动画：方式、同步逻辑
4. 提示动画：弹出/消失方式、时长
5. 高亮动画：效果、时长

## 6. 数据与接口依赖

用表格形式描述：
| 模块 | 所需数据 | 接口字段 | 数据格式示例 |

## 7. 开发注意事项

1. **性能优化**：渲染策略、缓存机制
2. **精度控制**：同步精度、误差范围
3. **样式兼容**：降级方案、无障碍标准、深色模式
4. **功能联动**：共享状态、同步逻辑
5. **异常处理**：无数据、网络异常、加载失败的处理
6. **埋点需求**：核心交互埋点字段

请严格按照上述模板结构输出，表格使用Markdown格式，样式细节包含具体的尺寸、颜色（十六进制）、字体参数等。""",
    "default": "请详细描述这张图片的内容，包括主要元素、布局、颜色、文字信息等。"
}


class ModelAdapter:
    """模型适配器基类"""

    def __init__(self, config):
        self.config = config
        self.api_url = config.get('api_url')
        self.api_key = self._resolve_api_key(config.get('api_key'))
        self.model_id = config.get('model_id')
        self.max_tokens = config.get('max_tokens', 4096)
        self.timeout = config.get('timeout_seconds', 180)
        self.max_retries = config.get('max_retries', 2)

    def _resolve_api_key(self, api_key):
        """解析 API Key，支持环境变量引用"""
        if api_key and api_key.startswith('${') and api_key.endswith('}'):
            env_var = api_key[2:-1]
            return os.environ.get(env_var, '')
        return api_key or ''

    def build_request(self, image_data, mime_type, prompt):
        """构建请求体，子类需要实现"""
        raise NotImplementedError

    def call_api(self, request_body, retry_count=0):
        """调用 API"""
        headers = self._get_headers()

        req = urllib.request.Request(
            self.api_url,
            data=json.dumps(request_body).encode('utf-8'),
            headers=headers
        )

        try:
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE

            start_time = time.time()
            with urllib.request.urlopen(req, timeout=self.timeout, context=ssl_context) as response:
                elapsed = time.time() - start_time
                print(f"[API响应] 耗时: {elapsed:.1f}s", file=sys.stderr)
                result = json.loads(response.read().decode('utf-8'))
                return self._parse_response(result)

        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            if retry_count < self.max_retries:
                print(f"[重试 {retry_count+1}/{self.max_retries}] HTTP错误 {e.code}", file=sys.stderr)
                time.sleep(2)
                return self.call_api(request_body, retry_count + 1)
            return f"API 错误 ({e.code}): {error_body}"

        except Exception as e:
            if retry_count < self.max_retries:
                print(f"[重试 {retry_count+1}/{self.max_retries}] {e}", file=sys.stderr)
                time.sleep(2)
                return self.call_api(request_body, retry_count + 1)
            return f"请求失败: {e}"

    def _get_headers(self):
        """获取请求头，子类可以覆盖"""
        return {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }

    def _parse_response(self, result):
        """解析响应，子类可以覆盖"""
        if 'choices' in result and len(result['choices']) > 0:
            return result['choices'][0]['message']['content']
        elif 'content' in result and len(result['content']) > 0:
            return result['content'][0]['text']
        else:
            return f"API 响应异常: {json.dumps(result, ensure_ascii=False, indent=2)}"


class ZhipuAdapter(ModelAdapter):
    """智谱 API 适配器 - 不支持 max_tokens 参数"""

    def build_request(self, image_data, mime_type, prompt):
        return {
            "model": self.model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}"
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }


class ZhipuOcrAdapter(ModelAdapter):
    """智谱 OCR 专用适配器 - 使用 multipart/form-data 上传文件"""

    def __init__(self, config):
        super().__init__(config)
        self.tool_type = config.get('tool_type', 'hand_write')
        self.language_type = config.get('language_type', 'CHN_ENG')
        self.probability = config.get('probability', True)

    def build_request(self, image_data, mime_type, prompt):
        #glm-ocr 使用 multipart/form-data，这里返回配置参数
        # 实际的 multipart 构建在 call_api 中处理
        return {
            "image_data": image_data,
            "mime_type": mime_type,
            "tool_type": self.tool_type,
            "language_type": self.language_type,
            "probability": self.probability
        }

    def call_api(self, request_body, retry_count=0):
        """使用 multipart/form-data 发送请求"""
        import base64
        from io import BytesIO

        # 解码 base64 图片数据
        image_bytes = base64.b64decode(request_body["image_data"])

        # 构建 multipart/form-data
        boundary = '----Boundary123456789'
        body = BytesIO()

        # 添加文件
        body.write(f'--{boundary}\r\n'.encode())
        body.write(b'Content-Disposition: form-data; name="file"; filename="image.png"\r\n')
        body.write(f'Content-Type: {request_body["mime_type"]}\r\n\r\n'.encode())
        body.write(image_bytes)
        body.write(b'\r\n')

        # 添加 tool_type
        body.write(f'--{boundary}\r\n'.encode())
        body.write(b'Content-Disposition: form-data; name="tool_type"\r\n\r\n')
        body.write(f'{request_body["tool_type"]}\r\n'.encode())

        # 添加 language_type
        body.write(f'--{boundary}\r\n'.encode())
        body.write(b'Content-Disposition: form-data; name="language_type"\r\n\r\n')
        body.write(f'{request_body["language_type"]}\r\n'.encode())

        # 添加 probability
        body.write(f'--{boundary}\r\n'.encode())
        body.write(b'Content-Disposition: form-data; name="probability"\r\n\r\n')
        body.write(f'{str(request_body["probability"]).lower()}\r\n'.encode())

        body.write(f'--{boundary}--\r\n'.encode())

        headers = {
            'Content-Type': f'multipart/form-data; boundary={boundary}',
            'Authorization': f'Bearer {self.api_key}'
        }

        req = urllib.request.Request(
            self.api_url,
            data=body.getvalue(),
            headers=headers
        )

        try:
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE

            start_time = time.time()
            with urllib.request.urlopen(req, timeout=self.timeout, context=ssl_context) as response:
                elapsed = time.time() - start_time
                print(f"[API响应] 耗时: {elapsed:.1f}s", file=sys.stderr)
                result = json.loads(response.read().decode('utf-8'))
                return self._parse_response(result)

        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            if retry_count < self.max_retries:
                print(f"[重试 {retry_count+1}/{self.max_retries}] HTTP错误 {e.code}", file=sys.stderr)
                time.sleep(2)
                return self.call_api(request_body, retry_count + 1)
            return f"API 错误 ({e.code}): {error_body}"

        except Exception as e:
            if retry_count < self.max_retries:
                print(f"[重试 {retry_count+1}/{self.max_retries}] {e}", file=sys.stderr)
                time.sleep(2)
                return self.call_api(request_body, retry_count + 1)
            return f"请求失败: {e}"

    def _parse_response(self, result):
        """解析glm-ocr API 响应"""
        if 'words_result' in result:
            # 提取所有识别的文字
            words = []
            for item in result['words_result']:
                words.append(item.get('words', ''))
            return '\n'.join(words)
        elif 'error' in result:
            return f"API 错误: {result['error'].get('message', json.dumps(result, ensure_ascii=False))}"
        else:
            return f"API 响应异常: {json.dumps(result, ensure_ascii=False, indent=2)}"


class DoubaoAdapter(ModelAdapter):
    """豆包特殊格式适配器 - 使用 content 数组中的 base64 图片"""

    def build_request(self, image_data, mime_type, prompt):
        return {
            "model": self.model_id,
            "max_tokens": self.max_tokens,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "data": image_data,
                            "mime_type": mime_type
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }


class OpenAIAdapter(ModelAdapter):
    """OpenAI 兼容格式适配器（OpenAI 等）"""

    def build_request(self, image_data, mime_type, prompt):
        return {
            "model": self.model_id,
            "max_tokens": self.max_tokens,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}"
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }


class AnthropicAdapter(ModelAdapter):
    """Anthropic 格式适配器（智谱 Anthropic 兼容接口）"""

    def _get_headers(self):
        return {
            'Content-Type': 'application/json',
            'x-api-key': self.api_key,
            'anthropic-version': '2023-06-01'
        }

    def build_request(self, image_data, mime_type, prompt):
        return {
            "model": self.model_id,
            "max_tokens": self.max_tokens,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": mime_type,
                                "data": image_data
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }


class DashscopeAdapter(ModelAdapter):
    """阿里云 Dashscope 格式适配器"""

    def _get_headers(self):
        return {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }

    def build_request(self, image_data, mime_type, prompt):
        return {
            "model": self.model_id,
            "input": {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"image": f"data:{mime_type};base64,{image_data}"},
                            {"text": prompt}
                        ]
                    }
                ]
            }
        }

    def _parse_response(self, result):
        if 'output' in result and 'choices' in result['output']:
            return result['output']['choices'][0]['message']['content']
        return f"API 响应异常: {json.dumps(result, ensure_ascii=False, indent=2)}"


def get_adapter(config):
    """根据配置获取对应的适配器"""
    api_format = config.get('api_format', 'openai')

    adapters = {
        'doubao': DoubaoAdapter,
        'zhipu': ZhipuAdapter,
        'zhipu_ocr': ZhipuOcrAdapter,
        'openai': OpenAIAdapter,
        'anthropic': AnthropicAdapter,
        'dashscope': DashscopeAdapter
    }

    adapter_class = adapters.get(api_format, OpenAIAdapter)
    return adapter_class(config)


def load_config():
    """加载配置文件"""
    if not HAS_YAML:
        print("[警告] yaml 模块未安装，使用默认配置", file=sys.stderr)
        return get_default_config()

    if not CONFIG_FILE.exists():
        print(f"[警告] 配置文件不存在: {CONFIG_FILE}", file=sys.stderr)
        return get_default_config()

    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            return config
    except Exception as e:
        print(f"[错误] 加载配置文件失败: {e}", file=sys.stderr)
        return get_default_config()


def get_default_config():
    """获取默认配置（豆包模型）"""
    return {
        'default_model': 'doubao',
        'models': {
            'doubao': {
                'name': '豆包 doubao-seed-2-0-code-preview-latest',
                'provider': 'volcengine',
                'api_url': 'https://ark.cn-beijing.volces.com/api/coding/v1/chat/completions',
                'api_key': '4b15d698-1b01-4d8e-b17c-a7d6945ad1af',
                'model_id': 'doubao-seed-2-0-code-preview-latest',
                'max_tokens': 4096,
                'api_format': 'openai',
                'image_format': 'base64_url',
                'timeout_seconds': 180,
                'max_retries': 2
            }
        },
        'common': {
            'compress_threshold': 204800,
            'compress_quality': 85,
            'max_image_dimension': 1920
        }
    }


def get_model_config(config, model_name=None):
    """获取指定模型的配置"""
    # 优先使用环境变量
    if not model_name:
        model_name = os.environ.get('VISION_MODEL')

    # 其次使用配置文件中的默认模型
    if not model_name:
        model_name = config.get('default_model', 'doubao')

    models = config.get('models', {})
    model_config = models.get(model_name)

    if not model_config:
        print(f"[错误] 未找到模型配置: {model_name}", file=sys.stderr)
        print(f"[可用模型] {', '.join(models.keys())}", file=sys.stderr)
        sys.exit(1)

    # 合并通用配置
    common = config.get('common', {})
    merged_config = {**common, **model_config}

    return merged_config, model_name


def get_prompt(mode_or_custom):
    """根据模式或自定义内容获取提示词"""
    if mode_or_custom in PROMPT_TEMPLATES:
        return PROMPT_TEMPLATES[mode_or_custom]
    return mode_or_custom if mode_or_custom else PROMPT_TEMPLATES["default"]


def compress_image(image_path, config):
    """压缩图片"""
    if not HAS_PIL:
        with open(image_path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8'), 'image/png'

    try:
        img = Image.open(image_path)
        max_dimension = config.get('max_image_dimension', 1920)
        quality = config.get('compress_quality', 85)

        # 转换为 RGB 模式
        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        # 缩小尺寸
        if max(img.size) > max_dimension:
            ratio = max_dimension / max(img.size)
            new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
            img = img.resize(new_size, Image.LANCZOS)

        # 压缩为 JPEG
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=quality, optimize=True)
        compressed_data = buffer.getvalue()

        print(f"[压缩] 原图: {os.path.getsize(image_path)//1024}KB → 压缩后: {len(compressed_data)//1024}KB", file=sys.stderr)
        return base64.b64encode(compressed_data).decode('utf-8'), 'image/jpeg'

    except Exception as e:
        print(f"[压缩失败] {e}，使用原图", file=sys.stderr)
        with open(image_path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8'), 'image/png'


def print_usage():
    """打印使用说明"""
    config = load_config()
    models = config.get('models', {})
    default_model = config.get('default_model', 'doubao')

    print("用法: vision.py <图片路径> [模式] [自定义提示词] [--model <模型名>]")
    print("\n模式选项:")
    print("  ocr   - 提取图片中的文字内容（默认）")
    print("  code  - 分析代码截图中的错误和问题")
    print("  ui    - 分析UI设计样式、布局、配色")
    print("  doc   - 解析产品需求文档、原型图")
    print("  prd   - 根据UI界面生成完整的产品需求文档（PRD）")
    print("\n可用模型:")
    for name, model in models.items():
        marker = " (默认)" if name == default_model else ""
        print(f"  {name} - {model.get('name', name)}{marker}")
    print("\n切换模型:")
    print("  --model zhipu    # 使用智谱模型")
    print("  --model openai   # 使用 OpenAI 模型")
    print("  或设置环境变量: VISION_MODEL=zhipu")
    print("\n示例:")
    print("  vision.py /path/to/text.png ocr")
    print("  vision.py /path/to/error.png code --model zhipu")
    print("  vision.py /path/to/design.png ui --model openai")
    print("  vision.py /path/to/image.png '自定义提示词'")


def main():
    # 解析参数
    args = sys.argv[1:]
    if len(args) < 1:
        print_usage()
        sys.exit(1)

    # 解析 --model 参数
    model_name = None
    filtered_args = []
    i = 0
    while i < len(args):
        if args[i] == '--model' and i + 1 < len(args):
            model_name = args[i + 1]
            i += 2
        else:
            filtered_args.append(args[i])
            i += 1

    image_path = filtered_args[0]

    # 确定提示词
    if len(filtered_args) >= 3:
        base_prompt = get_prompt(filtered_args[1] if len(filtered_args) > 1 else "ocr")
        custom_addition = filtered_args[2]
        prompt = f"{base_prompt}\n\n额外要求：{custom_addition}"
    elif len(filtered_args) == 2:
        prompt = get_prompt(filtered_args[1])
    else:
        prompt = PROMPT_TEMPLATES["ocr"]

    # PRD 模式特殊处理
    if len(filtered_args) >= 2 and filtered_args[1] == "prd":
        prompt = prompt.replace("{image_path}", image_path)

    # 检查文件
    if not os.path.exists(image_path):
        print(f"错误: 图片文件不存在: {image_path}")
        sys.exit(1)

    # 加载配置
    config = load_config()
    model_config, actual_model_name = get_model_config(config, model_name)

    print(f"[处理] 图片: {image_path}", file=sys.stderr)
    print(f"[处理] 模型: {model_config.get('name', actual_model_name)}", file=sys.stderr)
    file_size = os.path.getsize(image_path)
    print(f"[处理] 文件大小: {file_size//1024}KB", file=sys.stderr)

    # 压缩处理
    compress_threshold = model_config.get('compress_threshold', 204800)
    if file_size > compress_threshold:
        print(f"[处理] 文件超过{compress_threshold//1024}KB，启用压缩...", file=sys.stderr)
        image_data, mime_type = compress_image(image_path, model_config)
    else:
        with open(image_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')
        mime_type, _ = mimetypes.guess_type(image_path)
        if not mime_type or not mime_type.startswith('image/'):
            mime_type = 'image/png'

    # 获取适配器并调用
    adapter = get_adapter(model_config)
    request_body = adapter.build_request(image_data, mime_type, prompt)

    print(f"[处理] 发送API请求...", file=sys.stderr)
    result = adapter.call_api(request_body)
    print(result)


if __name__ == "__main__":
    main()