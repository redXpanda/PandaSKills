---
name: agnes-image-gen
description: 调用 Agnes Image 2.1 Flash 生图 API 进行文生图（text-to-image）和图生图（image-to-image）。适用于：根据文本提示词生成图片、对已有图片做风格转换/重打光/背景替换、生成高信息密度复杂场景图。当用户要"用 Agnes 生图""调用 agnes 画图""文生图/图生图"时触发。
---

# Agnes 生图 API (Agnes Image 2.1 Flash)

调用 Agnes Image 2.1 Flash 模型生成图片。支持**文生图**与**图生图**两种工作流，针对高信息密度、复杂构图的图像做了优化。

> 官方文档：https://agnes-ai.com/doc/agnes-image-21-flash

---

## 快速开始

### 1. 准备 API Key

API Key 通过环境变量 `AGNES_API_KEY` 读取，**切勿硬编码到代码或提交到仓库**。

```bash
# PowerShell（当前会话临时）
$env:AGNES_API_KEY = "你的密钥"
# bash
export AGNES_API_KEY="你的密钥"
```

### 2. 调用脚本

```bash
# 文生图
python "scripts/agnes_image.py" --prompt "A luminous floating city above a misty canyon at sunrise, cinematic realism" --size 1024x768

# 图生图（保留原构图，做风格转换）
python "scripts/agnes_image.py" \
  --prompt "Transform the scene into a rain-soaked cyberpunk night with neon reflections while preserving the composition" \
  --size 1024x768 \
  --image "https://example.com/input-image.png"
```

脚本会打印返回的图片 URL；加 `--download out.png` 可直接下载到本地。

---

## API 规格

### Endpoint

| 项 | 值 |
|----|----|
| API Endpoint | `https://apihub.agnes-ai.com/v1/images/generations` |
| Request Method | `POST` |
| Content-Type | `application/json` |
| Authentication | Bearer Token |
| Auth Header | `Authorization: Bearer YOUR_API_KEY` |

### 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model` | string | ✅ | 固定为 `agnes-image-2.1-flash` |
| `prompt` | string | ✅ | 生图或修图的文本指令 |
| `size` | string | ❌ | 输出尺寸，如 `1024x768` |
| `extra_body` | object | ❌ | 高级工作流的附加参数 |
| `extra_body.image` | array | ❌ | 输入图片 URL 数组，用于**图生图** |
| `extra_body.response_format` | string | ❌ | 响应格式，如 `url`（返回图片 URL） |

> **注意**
> - 文生图：`model` + `prompt` 必填。
> - 图生图：在 `extra_body.image` 中提供输入图片 URL。
> - 需要 URL 形式结果时，设置 `extra_body.response_format: "url"`。

### 定价

| 类型 | 价格 |
|------|------|
| 生成图片 | 约 `$0.003 / 张` |

---

## 调用示例（cURL）

### 文生图

```bash
curl https://apihub.agnes-ai.com/v1/images/generations \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "agnes-image-2.1-flash",
    "prompt": "A luminous floating city above a misty canyon at sunrise, cinematic realism",
    "size": "1024x768"
  }'
```

### 图生图

```bash
curl https://apihub.agnes-ai.com/v1/images/generations \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "agnes-image-2.1-flash",
    "prompt": "Transform the scene into a rain-soaked cyberpunk night with neon reflections while preserving the composition",
    "size": "1024x768",
    "extra_body": {
      "image": ["https://example.com/input-image.png"],
      "response_format": "url"
    }
  }'
```

---

## 提示词（Prompt）编写指南

### 推荐结构

```
[主体] + [场景/环境] + [风格] + [光照] + [构图] + [质量要求]
[Subject] + [Scene/Environment] + [Style] + [Lighting] + [Composition] + [Quality]
```

**示例：**
```
A luminous floating city above a misty canyon at sunrise, cinematic realism,
wide-angle composition, rich architectural details, soft golden light, high visual density
```

### 文生图最佳实践

复杂图像应使用详细提示词，覆盖：主体、环境、风格、光照、镜头角度、细节程度。

```
A futuristic city marketplace filled with flying vehicles, holographic signs,
dense crowds, neon lighting, cinematic realism, ultra-detailed, high-information-density composition
```

### 图生图最佳实践

修改已有图片时，**同时说明要改变什么、要保留什么**。

```
Convert the image into a fantasy winter landscape, add snow, warm window lights,
and a magical atmosphere, while preserving the original building structure and camera angle.
```

### 高信息密度图像

Agnes Image 2.1 Flash 针对复杂、细节丰富的画面做了优化。为获得最佳效果，清晰描述视觉层次，推荐包含：

- 主体（Main subject）
- 背景环境（Background environment）
- 重要的次要细节（Important secondary details）
- 风格与光照（Style and lighting）
- 构图约束（Composition constraints）
- 图生图时：哪些内容应保持不变（What should remain unchanged）

---

## 生成透明 UI 素材（游戏可直接用）⭐

> **核心约束**：Agnes（及同类扩散生图模型）**无法原生输出 alpha 透明通道**。
> 若 prompt 写 "transparent background"，模型会把它**画成棋盘格图案**（伪透明），
> 实际仍是不透明 RGB 图，直接拖进引擎会显示灰白格子。

正确流程是 **「纯色背景生图 → 抠图转 alpha」** 两步：

### 第 1 步：生成纯色背景素材

让模型输出**与素材色相差异大的纯色背景**（不是棋盘格、不是 transparent），便于第二步抠图。

- 素材为蓝/白/冷色 UI → 用**纯绿幕** `solid pure green background (#00FF00)`
- 素材为绿/暖色 → 改用**纯品红/洋红** `solid magenta background (#FF00FF)`

Prompt 模板：
```
<素材描述>, blue and white theme, game UI asset, centered single object,
solid pure green background, flat #00FF00 chroma key background,
no shadow on background, no gradient, clean edges
```

> 关键词：`solid pure green background` / `flat chroma key` / `no gradient` / `no shadow`，
> **不要**写 transparent / PNG with alpha（会触发棋盘格）。

### 第 2 步：绿幕抠图 → 真 alpha PNG

```bash
python "scripts/chroma_key.py" 输入.png 输出_alpha.png
# 默认从四角自动取背景色；也可显式指定绿幕色：
python "scripts/chroma_key.py" 输入.png 输出_alpha.png --bg 0,255,0
```

`chroma_key.py` 特性：
- 自动四角取色推断背景，或 `--bg R,G,B` 指定
- 按颜色距离抠图（`--near` 全透明阈值 / `--far` 全不透明阈值），中间区域羽化
- **边缘去溢色**（decontaminate）：抑制半透明边缘残留的绿边
- 输出真正的 RGBA PNG，可直接用于 Unity / Cocos / Godot

### 验证 alpha 通道

抠图后务必确认是真透明而非伪透明：
```bash
python -c "from PIL import Image; im=Image.open('输出_alpha.png'); print(im.mode)"
# 应输出 RGBA；若为 RGB 则没有透明通道
```

> 依赖：`pip install Pillow numpy`

---

## 适用场景

| 场景 | 示例用途 |
|------|----------|
| 创意设计 | 概念图、视觉探索、海报草稿 |
| 营销内容 | 活动图、产品视觉、社媒素材 |
| 高密度视觉生成 | 细节场景、丰富构图、复杂环境 |
| 图像转换 | 风格迁移、重打光、背景替换 |
| 内容生产 | App 素材、缩略图、Banner、叙事插图 |

---

## 安全与注意事项

- ⚠️ **绝不在代码、文档或提交中暴露真实 API Key**；公开示例一律用 `YOUR_API_KEY` 占位，实际密钥放入环境变量 `AGNES_API_KEY`。
- 网络请求会将 prompt 发送到外部服务，敏感内容请谨慎处理。
- 模型名固定为 `agnes-image-2.1-flash`，请勿拼错。
