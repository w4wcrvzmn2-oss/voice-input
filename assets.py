from PIL import Image, ImageDraw, ImageFont


def _make_icon(size: int, bg: str) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = max(2, size // 32)
    draw.ellipse([pad, pad, size - pad, size - pad], fill=bg)

    # microphone capsule
    mw = size * 28 // 64
    mh = size * 34 // 64
    mx = (size - mw) // 2
    my = size * 10 // 64
    draw.rounded_rectangle([mx, my, mx + mw, my + mh], radius=mw // 2, fill="white")

    # stand arc
    r = size * 20 // 64
    ax = (size - r * 2) // 2
    ay = my + mh - size * 4 // 64
    draw.arc([ax, ay, ax + r * 2, ay + r * 2], start=0, end=180, fill="white", width=max(2, size // 20))

    # stem
    stem_top = ay + r * 2
    stem_bot = stem_top + size * 8 // 64
    draw.line([size // 2, stem_top, size // 2, stem_bot], fill="white", width=max(2, size // 20))

    # base
    bw = size * 18 // 64
    bx = (size - bw) // 2
    draw.line([bx, stem_bot, bx + bw, stem_bot], fill="white", width=max(2, size // 20))

    return img


def tray_icon(color: str = "#1a73e8") -> Image.Image:
    return _make_icon(64, color)


def save_ico(path: str):
    sizes = [16, 32, 48, 64, 128, 256]
    imgs = [_make_icon(s, "#1a73e8") for s in sizes]
    imgs[0].save(path, format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs[1:])


if __name__ == "__main__":
    save_ico("icon.ico")
    print("icon.ico сохранён")
