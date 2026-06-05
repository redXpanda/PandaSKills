#!/usr/bin/env python3
"""纯色背景抠图（绿幕/蓝幕）：把生图模型输出的纯色背景转为真正的 alpha 透明 PNG。

配合"纯色背景生图"使用：生图时要求模型输出与素材色相差异大的纯色背景
（UI 素材多为蓝白冷色 → 用纯绿幕 #00FF00），本脚本按色相距离抠除背景。

策略：
  1. 自动取色：默认从四角采样推断背景色（也可 --bg R,G,B 指定）
  2. 颜色距离阈值：与背景色接近的像素 → 透明；阈值区间内 → 半透明羽化
  3. 去边缘溢色(decontaminate)：抑制残留的绿/蓝边
依赖：Pillow、numpy
"""
import argparse
import numpy as np
from PIL import Image, ImageFilter


def sample_bg(arr: np.ndarray, patch: int = 8) -> np.ndarray:
    """从四角各取 patch×patch 区域，用中位数估计背景色。"""
    h, w, _ = arr.shape
    corners = np.concatenate([
        arr[:patch, :patch].reshape(-1, 3),
        arr[:patch, w - patch:].reshape(-1, 3),
        arr[h - patch:, :patch].reshape(-1, 3),
        arr[h - patch:, w - patch:].reshape(-1, 3),
    ])
    return np.median(corners, axis=0)


def make_transparent(src: str, dst: str, bg: np.ndarray | None = None,
                     near: float = 60.0, far: float = 120.0,
                     decontaminate: bool = True, feather: float = 0.8) -> None:
    im = Image.open(src).convert("RGB")
    arr = np.array(im, dtype=np.float32)
    h, w, _ = arr.shape

    if bg is None:
        bg = sample_bg(arr.astype(np.int16))
    bg = np.asarray(bg, dtype=np.float32)

    # 到背景色的欧氏距离
    dist = np.sqrt(((arr - bg) ** 2).sum(axis=2))
    # dist<=near → 全透明(0)；dist>=far → 全不透明(255)；中间线性过渡
    alpha = np.clip((dist - near) / max(far - near, 1e-6), 0.0, 1.0) * 255.0
    alpha = alpha.astype(np.uint8)

    rgb = arr.copy()
    if decontaminate:
        # 半透明边缘像素：减去背景色分量，抑制绿/蓝溢色
        edge = (alpha > 0) & (alpha < 255)
        a = (alpha[edge].astype(np.float32) / 255.0)[:, None]
        # 反推前景色 = (观测 - (1-a)*bg) / a
        fixed = (rgb[edge] - (1 - a) * bg) / np.clip(a, 0.2, 1.0)
        rgb[edge] = np.clip(fixed, 0, 255)

    alpha_img = Image.fromarray(alpha)
    if feather > 0:
        alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(feather))

    out = Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(alpha_img)
    out.save(dst)

    a = np.array(alpha_img)
    total = h * w
    print(f"{dst}  背景色=RGB{tuple(int(x) for x in bg)}  "
          f"透明={int((a == 0).sum())}({int((a==0).sum())/total*100:.1f}%)  "
          f"半透明={int(((a > 0) & (a < 255)).sum())}")


def main() -> None:
    p = argparse.ArgumentParser(description="纯色背景抠图 → alpha 透明 PNG")
    p.add_argument("src", help="输入图片")
    p.add_argument("dst", help="输出 PNG")
    p.add_argument("--bg", help="背景色 R,G,B（默认从四角自动取色）")
    p.add_argument("--near", type=float, default=60.0, help="全透明的颜色距离阈值")
    p.add_argument("--far", type=float, default=120.0, help="全不透明的颜色距离阈值")
    p.add_argument("--no-decontaminate", action="store_true", help="关闭边缘去溢色")
    p.add_argument("--feather", type=float, default=0.8, help="alpha 羽化半径")
    args = p.parse_args()

    bg = None
    if args.bg:
        bg = np.array([float(x) for x in args.bg.split(",")], dtype=np.float32)

    make_transparent(args.src, args.dst, bg=bg, near=args.near, far=args.far,
                     decontaminate=not args.no_decontaminate, feather=args.feather)


if __name__ == "__main__":
    main()
