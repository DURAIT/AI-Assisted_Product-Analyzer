#!/usr/bin/env python3
"""Generate ReviewLens Android/iOS/PWA icons and splash screens."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ANDROID_RES = ROOT / "android" / "app" / "src" / "main" / "res"
IOS_ASSETS = ROOT / "ios" / "App" / "App" / "Assets.xcassets"
PUBLIC_ICONS = ROOT / "public" / "icons"

INDIGO = (79, 70, 229, 255)
VIOLET = (124, 58, 237, 255)
CYAN = (6, 182, 212, 255)
EMERALD = (16, 185, 129, 255)
WHITE = (255, 255, 255, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def gradient(size, c1=INDIGO, c2=VIOLET, c3=CYAN):
    img = Image.new("RGBA", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * (size - 1) or 1)
            color = lerp(c1, c2, min(1, t * 1.35)) if t < 0.62 else lerp(c2, c3, (t - 0.62) / 0.38)
            px[x, y] = color
    return img


def rounded_mask(size, radius):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def draw_lens(draw: ImageDraw.ImageDraw, cx, cy, scale, ring=WHITE, glass=EMERALD):
    r = 0.28 * scale
    stroke = max(2, int(0.055 * scale))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ring, width=stroke)
    inner = r * 0.38
    draw.ellipse((cx - inner, cy - inner, cx + inner, cy + inner), fill=glass)
    hx1 = cx + r * 0.62
    hy1 = cy + r * 0.62
    hx2 = cx + r * 1.28
    hy2 = cy + r * 1.28
    draw.line((hx1, hy1, hx2, hy2), fill=ring, width=stroke + max(1, stroke // 4))
    cap = stroke * 0.55
    draw.ellipse((hx2 - cap, hy2 - cap, hx2 + cap, hy2 + cap), fill=ring)


def make_icon(size, rounded=True, circle=False, transparent=False, pad_ratio=0.0):
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0) if transparent else INDIGO)
    if not transparent:
        bg = gradient(size)
        if circle:
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
            canvas.paste(bg, (0, 0), mask)
        elif rounded:
            canvas.paste(bg, (0, 0), rounded_mask(size, int(size * 0.22)))
        else:
            canvas.paste(bg, (0, 0))
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    usable = size * (1 - 2 * pad_ratio)
    draw_lens(draw, size / 2 - usable * 0.04, size / 2 - usable * 0.04, usable)
    canvas = Image.alpha_composite(canvas, overlay)
    return canvas


def load_font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def make_splash(width, height):
    img = Image.new("RGBA", (width, height), INDIGO)
    px = img.load()
    for y in range(height):
        for x in range(width):
            t = (x / max(1, width - 1) * 0.45) + (y / max(1, height - 1) * 0.55)
            px[x, y] = lerp(INDIGO, VIOLET, min(1, t))[:3] + (255,)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    mark = int(min(width, height) * 0.28)
    cx, cy = width / 2, height / 2 - min(width, height) * 0.04
    draw_lens(draw, cx - mark * 0.04, cy - mark * 0.04, mark)
    img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img)
    font = load_font(max(18, int(min(width, height) * 0.055)))
    text = "ReviewLens"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((width - tw) / 2, cy + mark * 0.62), text, font=font, fill=WHITE)
    return img.convert("RGB")


def save(img: Image.Image, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG")


def main():
    PUBLIC_ICONS.mkdir(parents=True, exist_ok=True)
    save(make_icon(192), PUBLIC_ICONS / "icon-192.png")
    save(make_icon(512), PUBLIC_ICONS / "icon-512.png")
    save(make_icon(180, rounded=False), PUBLIC_ICONS / "apple-touch-icon.png")
    save(make_icon(1024, rounded=False), PUBLIC_ICONS / "icon-1024.png")

    densities = {
        "mdpi": (48, 108),
        "hdpi": (72, 162),
        "xhdpi": (96, 216),
        "xxhdpi": (144, 324),
        "xxxhdpi": (192, 432),
    }
    for density, (launcher, foreground) in densities.items():
        folder = ANDROID_RES / f"mipmap-{density}"
        save(make_icon(launcher, rounded=True), folder / "ic_launcher.png")
        save(make_icon(launcher, circle=True), folder / "ic_launcher_round.png")
        save(make_icon(foreground, transparent=True, pad_ratio=0.18), folder / "ic_launcher_foreground.png")

    (ANDROID_RES / "values" / "ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#4F46E5</color>\n</resources>\n'
    )
    (ANDROID_RES / "drawable" / "ic_launcher_background.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportHeight="108"
    android:viewportWidth="108">
    <path android:fillColor="#4F46E5" android:pathData="M0,0h108v108h-108z" />
</vector>
"""
    )

    splash_sizes = {
        ANDROID_RES / "drawable" / "splash.png": (480, 320),
        ANDROID_RES / "drawable-port-mdpi" / "splash.png": (320, 480),
        ANDROID_RES / "drawable-port-hdpi" / "splash.png": (480, 800),
        ANDROID_RES / "drawable-port-xhdpi" / "splash.png": (720, 1280),
        ANDROID_RES / "drawable-port-xxhdpi" / "splash.png": (960, 1600),
        ANDROID_RES / "drawable-port-xxxhdpi" / "splash.png": (1280, 1920),
        ANDROID_RES / "drawable-land-mdpi" / "splash.png": (480, 320),
        ANDROID_RES / "drawable-land-hdpi" / "splash.png": (800, 480),
        ANDROID_RES / "drawable-land-xhdpi" / "splash.png": (1280, 720),
        ANDROID_RES / "drawable-land-xxhdpi" / "splash.png": (1600, 960),
        ANDROID_RES / "drawable-land-xxxhdpi" / "splash.png": (1920, 1280),
    }
    for path, size in splash_sizes.items():
        save(make_splash(*size), path)

    icon_dir = IOS_ASSETS / "AppIcon.appiconset"
    save(make_icon(1024, rounded=False), icon_dir / "AppIcon-512@2x.png")

    splash_dir = IOS_ASSETS / "Splash.imageset"
    splash = make_splash(2732, 2732)
    for name in ("splash-2732x2732.png", "splash-2732x2732-1.png", "splash-2732x2732-2.png"):
        save(splash, splash_dir / name)

    print("Generated ReviewLens native and PWA assets.")


if __name__ == "__main__":
    main()
