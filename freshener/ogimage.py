"""Open Graph preview images, so a shared permalink unfurls nicely in Slack/Teams."""

from __future__ import annotations

import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import Config
from .models import ReleaseItem

log = logging.getLogger(__name__)

WIDTH, HEIGHT = 1200, 630
BG = (13, 17, 23)
CARD = (22, 27, 34)
FG = (230, 237, 243)
MUTED = (139, 148, 158)

RISK_COLORS = {
    "high": (248, 81, 73),
    "medium": (210, 153, 34),
    "low": (63, 185, 80),
}

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans{bold}.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans{bold_lib}.ttf",
    "/Library/Fonts/Arial{bold_mac}.ttf",
    "/System/Library/Fonts/Supplemental/Arial{bold_mac}.ttf",
)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for template in FONT_CANDIDATES:
        path = Path(
            template.format(
                bold="-Bold" if bold else "",
                bold_lib="-Bold" if bold else "-Regular",
                bold_mac=" Bold" if bold else "",
            )
        )
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:  # pragma: no cover - unreadable font file
                continue
    # Pillow >= 10.1 can scale its built-in font, so we always get something legible.
    return ImageFont.load_default(size=size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int, max_lines: int) -> list[str]:
    words = (text or "").split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    if lines and len(lines) == max_lines:
        while lines[-1] and draw.textlength(lines[-1] + "\u2026", font=font) > max_width:
            lines[-1] = lines[-1][:-1]
        if len(" ".join(lines)) < len(text or ""):
            lines[-1] = lines[-1].rstrip() + "\u2026"
    return lines


def _pill(draw, xy, text, font, color) -> int:
    x, y = xy
    pad_x, pad_y = 16, 8
    width = int(draw.textlength(text, font=font)) + pad_x * 2
    height = font.size + pad_y * 2
    draw.rounded_rectangle([x, y, x + width, y + height], radius=height // 2, fill=color)
    draw.text((x + pad_x, y + pad_y - 1), text, font=font, fill=(13, 17, 23))
    return x + width + 12


def render(item: ReleaseItem, cfg: Config, path: Path) -> None:
    category = cfg.category(item.category)
    accent = _hex_to_rgb(category.get("color", "#8b5cf6"))

    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([40, 40, WIDTH - 40, HEIGHT - 40], radius=28, fill=CARD)
    draw.rounded_rectangle([40, 40, 52, HEIGHT - 40], radius=6, fill=accent)

    f_small = _font(26)
    f_small_bold = _font(24, bold=True)
    f_version = _font(44, bold=True)
    f_title = _font(52, bold=True)
    f_foot = _font(24)

    draw.text((92, 86), item.vendor.upper(), font=f_small_bold, fill=accent)
    draw.text((92, 128), item.source_name, font=f_version, fill=FG)

    y = 200
    if item.version:
        draw.text((92, y), item.version, font=f_version, fill=FG)
        y += 64

    title_lines = _wrap(draw, item.title, f_title, WIDTH - 200, 3 if not item.version else 2)
    for line in title_lines:
        draw.text((92, y), line, font=f_title, fill=FG)
        y += f_title.size + 12

    x = 92
    x = _pill(draw, (x, HEIGHT - 150), f"risk: {item.risk}", f_small, RISK_COLORS[item.risk])
    badges = (("breaking", "breaking"), ("security", "security"), ("deprecation", "deprecated"))
    for flag, label in badges:
        if item.flags.get(flag):
            x = _pill(draw, (x, HEIGHT - 150), label, f_small, (139, 148, 158))

    footer = f"{item.published_at[:10]}   \u00b7   {cfg.site.get('title', 'Release Radar')}"
    draw.text((92, HEIGHT - 92), footer, font=f_foot, fill=MUTED)

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG", optimize=True)


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    if len(value) != 6:
        return (139, 92, 246)
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def ensure_images(cfg: Config, items: list[ReleaseItem], force: bool = False) -> int:
    """Generate any missing preview image. Existing files are left alone."""
    generated = 0
    for item in items:
        path = cfg.paths.og / f"{item.id}.png"
        if path.exists() and not force:
            continue
        try:
            render(item, cfg, path)
            generated += 1
        except Exception as exc:  # noqa: BLE001 - a preview image is never worth a failed build
            log.warning("og image for %s failed: %s", item.id, exc)
    return generated


def prune_images(cfg: Config, items: list[ReleaseItem]) -> int:
    """Drop images for releases that have aged out of the store."""
    if not cfg.paths.og.exists():
        return 0
    keep = {f"{item.id}.png" for item in items}
    removed = 0
    for path in cfg.paths.og.glob("*.png"):
        if path.name not in keep:
            path.unlink()
            removed += 1
    return removed
