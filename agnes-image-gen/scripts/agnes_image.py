#!/usr/bin/env python3
"""Agnes Image 2.1 Flash 生图 API 命令行调用脚本。

仅依赖 Python 标准库（urllib），无需安装第三方包。
支持文生图与图生图，API Key 从环境变量 AGNES_API_KEY 读取。

文档：https://agnes-ai.com/doc/agnes-image-21-flash
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

API_ENDPOINT = "https://apihub.agnes-ai.com/v1/images/generations"
MODEL = "agnes-image-2.1-flash"


def build_payload(prompt: str, size: str | None, images: list[str], response_format: str) -> dict:
    """根据参数组装请求体；提供 images 时自动切换为图生图工作流。"""
    payload: dict = {"model": MODEL, "prompt": prompt}
    if size:
        payload["size"] = size

    extra_body: dict = {}
    if images:
        extra_body["image"] = images
    if response_format:
        extra_body["response_format"] = response_format
    if extra_body:
        payload["extra_body"] = extra_body
    return payload


def generate(payload: dict, api_key: str, timeout: int) -> dict:
    """发送 POST 请求并返回解析后的 JSON 响应。"""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API_ENDPOINT,
        data=data,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        sys.exit(f"[HTTP {e.code}] 请求失败：{body}")
    except urllib.error.URLError as e:
        sys.exit(f"[网络错误] {e.reason}")


def extract_urls(result: dict) -> list[str]:
    """从响应中提取图片 URL（兼容 OpenAI 风格的 data[].url 结构）。"""
    urls = []
    for item in result.get("data", []) or []:
        if isinstance(item, dict) and item.get("url"):
            urls.append(item["url"])
    return urls


def main() -> None:
    parser = argparse.ArgumentParser(
        description="调用 Agnes Image 2.1 Flash 生成图片（文生图 / 图生图）。"
    )
    parser.add_argument("--prompt", required=True, help="生图/修图的文本指令")
    parser.add_argument("--size", default="1024x768", help="输出尺寸，如 1024x768（默认 1024x768）")
    parser.add_argument(
        "--image",
        action="append",
        default=[],
        help="输入图片 URL（图生图）。可重复传入多张，提供后自动切换为图生图",
    )
    parser.add_argument(
        "--response-format", default="url", help="响应格式，默认 url"
    )
    parser.add_argument(
        "--download", metavar="PATH", help="将首张结果图片下载到指定本地路径"
    )
    parser.add_argument(
        "--timeout", type=int, default=120, help="请求超时秒数（默认 120）"
    )
    parser.add_argument("--raw", action="store_true", help="打印完整原始 JSON 响应")
    args = parser.parse_args()

    api_key = os.environ.get("AGNES_API_KEY")
    if not api_key:
        sys.exit("错误：未设置环境变量 AGNES_API_KEY，请先配置 API Key。")

    payload = build_payload(args.prompt, args.size, args.image, args.response_format)
    result = generate(payload, api_key, args.timeout)

    if args.raw:
        print(json.dumps(result, ensure_ascii=False, indent=2))

    urls = extract_urls(result)
    if not urls:
        print("未在响应中找到图片 URL，完整响应如下：", file=sys.stderr)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    for i, url in enumerate(urls):
        print(f"[{i}] {url}")

    if args.download:
        urllib.request.urlretrieve(urls[0], args.download)
        print(f"已下载首张图片到：{args.download}")


if __name__ == "__main__":
    main()
