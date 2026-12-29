#!/usr/bin/env python3
"""학생회 자동화 앱 아이콘(192·512 PNG, SVG) 생성."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
ICONS = ROOT / "icons"
ICONS.mkdir(exist_ok=True)

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="112" fill="#2563EB"/>
  <rect x="128" y="104" width="256" height="304" rx="24" fill="#FFFFFF"/>
  <rect x="208" y="70" width="96" height="52" rx="16" fill="#1D4ED8"/>
  <rect x="172" y="188" width="168" height="16" rx="8" fill="#93C5FD"/>
  <rect x="172" y="232" width="168" height="16" rx="8" fill="#CBD5E1"/>
  <rect x="172" y="276" width="112" height="16" rx="8" fill="#CBD5E1"/>
  <circle cx="352" cy="360" r="64" fill="#16A34A"/>
  <path d="M322 360 l20 20 l40 -44" fill="none" stroke="#FFFFFF" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def draw_icon(size: int) -> Image.Image:
    s = 4  # supersample
    S = size * s
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = S / 512.0

    def r(v): return int(round(v * k))

    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=r(112), fill="#2563EB")
    d.rounded_rectangle([r(128), r(104), r(384), r(408)], radius=r(24), fill="#FFFFFF")
    d.rounded_rectangle([r(208), r(70), r(304), r(122)], radius=r(16), fill="#1D4ED8")
    for y, w, col in [(188, 168, "#93C5FD"), (232, 168, "#CBD5E1"), (276, 112, "#CBD5E1")]:
        d.rounded_rectangle([r(172), r(y), r(172 + w), r(y + 16)], radius=r(8), fill=col)
    d.ellipse([r(352 - 64), r(360 - 64), r(352 + 64), r(360 + 64)], fill="#16A34A")
    d.line([(r(322), r(360)), (r(342), r(380)), (r(382), r(336))], fill="#FFFFFF", width=r(18), joint="curve")
    return img.resize((size, size), Image.LANCZOS)


def main():
    for size in (192, 512):
        img = draw_icon(size)
        img.save(ICONS / f"icon-{size}.png")
        print("saved", ICONS / f"icon-{size}.png")
    (ICONS / "icon.svg").write_text(SVG, encoding="utf-8")
    print("saved", ICONS / "icon.svg")


if __name__ == "__main__":
    main()
