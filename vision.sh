#!/bin/bash
# Vision API 调用脚本 - 从 vision_config.yaml 读取配置
# 注意：推荐使用 vision.py，此脚本为备用方案

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_FILE="$SCRIPT_DIR/vision_config.yaml"

# 从 YAML 配置文件读取智谱模型配置
parse_yaml_value() {
    local key="$1"
    grep -E "^\s*$key:" "$CONFIG_FILE" | sed 's/.*:\s*"\?\([^"]*\)"\?\s*$/\1/' | head -1
}

# 读取 zhipu 模型配置
API_KEY=$(grep -A 10 "zhipu:" "$CONFIG_FILE" | grep "api_key:" | sed 's/.*api_key:\s*"\([^"]*\)".*/\1/' | head -1)
API_URL=$(grep -A 10 "zhipu:" "$CONFIG_FILE" | grep "api_url:" | sed 's/.*api_url:\s*"\([^"]*\)".*/\1/' | head -1)
MODEL=$(grep -A 10 "zhipu:" "$CONFIG_FILE" | grep "model_id:" | sed 's/.*model_id:\s*"\([^"]*\)".*/\1/' | head -1)

# 检查配置是否读取成功
if [ -z "$API_KEY" ] || [ -z "$API_URL" ] || [ -z "$MODEL" ]; then
    echo "错误: 无法从 $CONFIG_FILE 读取配置"
    echo "请确保配置文件存在且包含 zhipu 模型配置"
    exit 1
fi

# 检查参数
if [ $# -lt 1 ]; then
    echo "用法: vision.sh <图片路径> [提示词]"
    echo "示例: vision.sh /path/to/image.png '描述这张图片'"
    echo ""
    echo "当前配置: 模型=$MODEL"
    exit 1
fi

IMAGE_PATH="$1"
PROMPT="${2:-请详细描述这张图片的内容}"

# 检查文件是否存在
if [ ! -f "$IMAGE_PATH" ]; then
    echo "错误: 图片文件不存在: $IMAGE_PATH"
    exit 1
fi

# 获取图片 MIME 类型
MIME_TYPE=$(file -b --mime-type "$IMAGE_PATH")

# 转换图片为 base64
IMAGE_BASE64=$(base64 -w 0 "$IMAGE_PATH" 2>/dev/null || base64 "$IMAGE_PATH")

# 构建请求体
REQUEST_BODY=$(cat <<EOF
{
    "model": "$MODEL",
    "max_tokens": 4096,
    "messages": [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "$MIME_TYPE",
                        "data": "$IMAGE_BASE64"
                    }
                },
                {
                    "type": "text",
                    "text": "$PROMPT"
                }
            ]
        }
    ]
}
EOF
)

# 发送请求
RESPONSE=$(curl -s -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    -H "x-api-key: $API_KEY" \
    -H "anthropic-version: 2023-06-01" \
    -d "$REQUEST_BODY")

# 解析响应
if echo "$RESPONSE" | grep -q '"content"'; then
    echo "$RESPONSE" | jq -r '.content[0].text' 2>/dev/null || echo "$RESPONSE"
else
    echo "API 错误: $RESPONSE"
fi
