#!/bin/bash
# Vision API 调用脚本 - 使用智谱 GLM-4.6V-FlashX 模型

API_KEY="78a08db469d345a8af13c3e29d89ff50.TBoSmMZRAY9hBkzx"
API_URL="https://open.bigmodel.cn/api/anthropic/v1/messages"
MODEL="glm-4.6v-flashx"

# 检查参数
if [ $# -lt 1 ]; then
    echo "用法: vision.sh <图片路径> [提示词]"
    echo "示例: vision.sh /path/to/image.png '描述这张图片'"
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
