"""Anime character sprite extraction, caching, and theme-pack loader."""

from __future__ import annotations

from collections import deque
import colorsys
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPixmap, qAlpha, qBlue, qGreen, qRed, qRgba

EFFECT_TO_PACK: dict[str, str] = {
    "fire": "fire",
    "explosion": "fire",
    "lava": "fire",
    "embers": "fire",
    "sunset": "fire",
    "petals_gold": "fire",
    "fireworks": "fire",
    "rain": "water",
    "waterfall": "water",
    "snow": "water",
    "frost_crystals": "water",
    "bubbles": "water",
    "waves": "water",
    "ripples": "water",
    "sakura": "nature",
    "foliage": "nature",
    "dandelion": "nature",
    "bokeh": "nature",
    "confetti": "nature",
    "prism_rays": "nature",
    "sandstorm": "nature",
    "matrix": "cyber",
    "laser": "cyber",
    "scanlines": "cyber",
    "lightning": "cyber",
    "sonar": "cyber",
    "honeycomb": "cyber",
    "plasma": "cyber",
    "starfield": "cosmos",
    "nebula": "cosmos",
    "aurora": "cosmos",
    "meteor": "cosmos",
    "fireflies": "cosmos",
    "glitter": "cosmos",
    "ash": "cosmos",
    "smoke": "cosmos",
}


def _is_near_white(pixel: int) -> bool:
    r, g, b, a = qRed(pixel), qGreen(pixel), qBlue(pixel), qAlpha(pixel)
    if a < 20:
        return True
    return r >= 230 and g >= 230 and b >= 230 and (max(r, g, b) - min(r, g, b)) <= 24


def remove_exterior_white_bg(image: QImage) -> QImage:
    """Flood-fill exterior near-white background to transparent while preserving interior whites."""
    argb = image.convertToFormat(QImage.Format.Format_ARGB32)
    w, h = argb.width(), argb.height()
    if w <= 0 or h <= 0:
        return argb

    visited = bytearray(w * h)
    queue: deque[tuple[int, int]] = deque()

    def try_push(x: int, y: int) -> None:
        idx = y * w + x
        if visited[idx]:
            return
        if _is_near_white(argb.pixel(x, y)):
            visited[idx] = 1
            queue.append((x, y))

    for x in range(w):
        try_push(x, 0)
        try_push(x, h - 1)
    for y in range(h):
        try_push(0, y)
        try_push(w - 1, y)

    while queue:
        cx, cy = queue.popleft()
        argb.setPixel(cx, cy, qRgba(0, 0, 0, 0))
        if cx > 0:
            try_push(cx - 1, cy)
        if cx + 1 < w:
            try_push(cx + 1, cy)
        if cy > 0:
            try_push(cx, cy - 1)
        if cy + 1 < h:
            try_push(cx, cy + 1)

    # Soften 1px bright fringe touching transparent pixels to avoid white halos
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if visited[y * w + x]:
                continue
            pix = argb.pixel(x, y)
            r, g, b, a = qRed(pix), qGreen(pix), qBlue(pix), qAlpha(pix)
            if a == 0:
                continue
            touches_bg = (
                visited[y * w + (x - 1)]
                or visited[y * w + (x + 1)]
                or visited[(y - 1) * w + x]
                or visited[(y + 1) * w + x]
            )
            if touches_bg and r > 200 and g > 200 and b > 200:
                lum = (r + g + b) // 3
                new_a = max(0, min(a, int((255 - lum) * 3.2)))
                argb.setPixel(x, y, qRgba(r, g, b, new_a))

    return argb


def find_sprite_bboxes(image: QImage) -> list[QRect]:
    """Detect bounding boxes of individual characters on a transparent sprite sheet."""
    w, h = image.width(), image.height()
    if w < 16 or h < 16:
        return []

    cell = max(4, min(w, h) // 160)
    gw = (w + cell - 1) // cell
    gh = (h + cell - 1) // cell
    grid = bytearray(gw * gh)

    for gy in range(gh):
        y0 = gy * cell
        y1 = min(h, y0 + cell)
        for gx in range(gw):
            x0 = gx * cell
            x1 = min(w, x0 + cell)
            has_opaque = False
            for y in range(y0, y1, max(1, cell // 2)):
                for x in range(x0, x1, max(1, cell // 2)):
                    if qAlpha(image.pixel(x, y)) > 24:
                        has_opaque = True
                        break
                if has_opaque:
                    break
            if has_opaque:
                grid[gy * gw + gx] = 1

    # Dilate by 1 cell so small floating accessories stay attached to the character
    dilated = bytearray(gw * gh)
    for gy in range(gh):
        for gx in range(gw):
            if not grid[gy * gw + gx]:
                continue
            for dy in (-1, 0, 1):
                ny = gy + dy
                if 0 <= ny < gh:
                    for dx in (-1, 0, 1):
                        nx = gx + dx
                        if 0 <= nx < gw:
                            dilated[ny * gw + nx] = 1

    seen = bytearray(gw * gh)
    boxes: list[QRect] = []
    min_w = max(24, w // 20)
    min_h = max(24, h // 16)

    for gy in range(gh):
        for gx in range(gw):
            start = gy * gw + gx
            if not dilated[start] or seen[start]:
                continue
            seen[start] = 1
            q: deque[tuple[int, int]] = deque([(gx, gy)])
            min_gx = max_gx = gx
            min_gy = max_gy = gy
            while q:
                cx, cy = q.popleft()
                if cx < min_gx:
                    min_gx = cx
                if cx > max_gx:
                    max_gx = cx
                if cy < min_gy:
                    min_gy = cy
                if cy > max_gy:
                    max_gy = cy
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < gw and 0 <= ny < gh:
                        nidx = ny * gw + nx
                        if dilated[nidx] and not seen[nidx]:
                            seen[nidx] = 1
                            q.append((nx, ny))

            rx = max(0, min_gx * cell)
            ry = max(0, min_gy * cell)
            rr = min(w, (max_gx + 1) * cell)
            rb = min(h, (max_gy + 1) * cell)
            if (rr - rx) >= min_w and (rb - ry) >= min_h:
                boxes.append(QRect(rx, ry, rr - rx, rb - ry))

    # Sort top-to-bottom in rows, left-to-right
    row_band = max(32, h // 8)
    boxes.sort(key=lambda r: (r.top() // row_band, r.left()))
    return boxes


def _trim_transparent_rect(image: QImage, region: QRect) -> QRect | None:
    """Return tightly cropped opaque bounding box inside region."""
    min_x, min_y = region.right(), region.bottom()
    max_x, max_y = region.left(), region.top()
    found = False
    for y in range(region.top(), region.bottom() + 1):
        for x in range(region.left(), region.right() + 1):
            if qAlpha(image.pixel(x, y)) > 20:
                found = True
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y
    if not found:
        return None
    return QRect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)


def extract_sprites_from_sheet(
    sheet_path: Path,
    output_dir: Path,
    prefix: str,
    max_height: int = 160,
    grid: tuple[int, int] | None = (4, 3),
) -> list[Path]:
    """Extract transparent cropped character PNGs from a white-background sheet."""
    src = QImage(str(sheet_path))
    if src.isNull():
        return []

    cleaned = remove_exterior_white_bg(src)
    if grid is not None:
        cols, rows = grid
        cw = cleaned.width() // cols
        ch = cleaned.height() // rows
        boxes: list[QRect] = []
        for r in range(rows):
            for c in range(cols):
                x0 = c * cw
                y0 = r * ch
                x1 = cleaned.width() - 1 if c == cols - 1 else (c + 1) * cw - 1
                y1 = cleaned.height() - 1 if r == rows - 1 else (r + 1) * ch - 1
                trimmed = _trim_transparent_rect(cleaned, QRect(x0, y0, x1 - x0 + 1, y1 - y0 + 1))
                if trimmed is not None and trimmed.width() >= 20 and trimmed.height() >= 20:
                    boxes.append(trimmed)
    else:
        boxes = find_sprite_bboxes(cleaned)

    output_dir.mkdir(parents=True, exist_ok=True)

    saved: list[Path] = []
    for idx, rect in enumerate(boxes, start=1):
        cropped = cleaned.copy(rect)
        if cropped.height() > max_height:
            cropped = cropped.scaledToHeight(
                max_height, Qt.TransformationMode.SmoothTransformation
            )
        out_path = output_dir / f"{prefix}_{idx:02d}.png"
        if cropped.save(str(out_path), "PNG"):
            saved.append(out_path)
    return saved


def create_hue_shifted_variant(
    src_path: Path,
    out_path: Path,
    hue_shift_deg: float,
    sat_mult: float = 1.0,
) -> bool:
    """Create a skin-safe palette-shifted character variant PNG."""
    img = QImage(str(src_path)).convertToFormat(QImage.Format.Format_ARGB32)
    if img.isNull():
        return False

    w, h = img.width(), img.height()
    shift = (hue_shift_deg % 360.0) / 360.0
    for y in range(h):
        for x in range(w):
            pix = img.pixel(x, y)
            a = qAlpha(pix)
            if a < 10:
                continue
            r, g, b = qRed(pix) / 255.0, qGreen(pix) / 255.0, qBlue(pix) / 255.0
            hsv_h, hsv_s, hsv_v = colorsys.rgb_to_hsv(r, g, b)
            hue, light, sat = colorsys.rgb_to_hls(r, g, b)
            hue_deg = hsv_h * 360.0
            # Preserve neutral outlines/whites and natural warm skin + cheek blush tones
            is_skin = (hue_deg <= 54.0 or hue_deg >= 324.0) and (hsv_s <= 0.56) and (hsv_v >= 0.55)
            if hsv_s < 0.10 or is_skin:
                continue
            new_h = (hue + shift) % 1.0
            new_s = max(0.0, min(1.0, sat * sat_mult))
            nr, ng, nb = colorsys.hls_to_rgb(new_h, light, new_s)
            img.setPixel(
                x,
                y,
                qRgba(
                    int(round(nr * 255.0)),
                    int(round(ng * 255.0)),
                    int(round(nb * 255.0)),
                    a,
                ),
            )
    return img.save(str(out_path), "PNG")


class AnimeSpriteBank:
    """Loads and caches transparent anime character sprites grouped by theme pack."""

    def __init__(self, sprites_dir: Path | None = None) -> None:
        self.packs: dict[str, list[QPixmap]] = {
            "fire": [],
            "water": [],
            "nature": [],
            "cyber": [],
            "cosmos": [],
            "custom": [],
        }
        self.all_sprites: list[QPixmap] = []
        if sprites_dir is not None and sprites_dir.exists():
            self.load_from_dir(sprites_dir)

    def load_from_dir(self, sprites_dir: Path) -> None:
        self.all_sprites.clear()
        real_by_pack: dict[str, list[QPixmap]] = {k: [] for k in self.packs}
        chibi_by_pack: dict[str, list[QPixmap]] = {k: [] for k in self.packs}

        for file_path in sorted(sprites_dir.iterdir()):
            if file_path.suffix.lower() not in (".png", ".webp", ".jpg", ".jpeg"):
                continue
            pix = QPixmap(str(file_path))
            if pix.isNull():
                continue
            stem = file_path.stem.lower()
            matched_pack = "custom"
            for pack_name in ("fire", "water", "nature", "cyber", "cosmos"):
                if stem.startswith(pack_name):
                    matched_pack = pack_name
                    break
            if "_real_" in stem or matched_pack == "custom":
                real_by_pack[matched_pack].append(pix)
            else:
                chibi_by_pack[matched_pack].append(pix)

        for key in self.packs:
            reals = real_by_pack[key]
            chibis = chibi_by_pack[key]
            merged: list[QPixmap] = []
            max_len = max(len(reals), len(chibis))
            for i in range(max_len):
                if i < len(reals):
                    merged.append(reals[i])
                if i < len(chibis):
                    merged.append(chibis[i])
            self.packs[key] = merged
            self.all_sprites.extend(merged)

    def sprites_for_effect(
        self, effect_id: str, pack_filter: str = "all"
    ) -> list[QPixmap]:
        """Return filtered character sprites according to pack_filter or active effect."""
        if pack_filter == "custom_only":
            return list(self.packs.get("custom", []))
        if pack_filter in ("fire", "water", "nature", "cyber", "cosmos"):
            selected = list(self.packs.get(pack_filter, []))
            if selected:
                return selected
        pack_key = EFFECT_TO_PACK.get(effect_id, "cosmos")
        primary = self.packs.get(pack_key, [])
        custom = self.packs.get("custom", [])
        combined = primary + custom
        if combined:
            return combined
        return self.all_sprites

    @property
    def total_count(self) -> int:
        return len(self.all_sprites)


def import_custom_circle_icon(
    src_path: Path,
    sprites_dir: Path,
    size: int = 128,
) -> Path | None:
    """Convert any image file into a clean 128x128 circular portrait badge saved as custom_*.png."""
    img = QImage(str(src_path))
    if img.isNull() or img.width() < 8 or img.height() < 8:
        return None

    side = min(img.width(), img.height())
    x0 = (img.width() - side) // 2
    y0 = (img.height() - side) // 2
    cropped = img.copy(x0, y0, side, side).scaled(
        size,
        size,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )

    out_img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    out_img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(out_img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    pad = 3.0
    circle_rect = QRect(int(pad), int(pad), size - int(pad * 2), size - int(pad * 2))
    clip = QPainterPath()
    clip.addEllipse(circle_rect.toRectF())

    painter.save()
    painter.setClipPath(clip)
    painter.drawImage(circle_rect, cropped)
    painter.restore()

    pen = QPen(QColor(255, 255, 255, 210), 2.5)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(circle_rect.toRectF())
    painter.end()

    sprites_dir.mkdir(parents=True, exist_ok=True)
    safe_stem = "".join(ch if ch.isalnum() else "_" for ch in src_path.stem.lower()).strip("_")
    safe_stem = (safe_stem[:28] or "icon")
    idx = 1
    while True:
        candidate = sprites_dir / f"custom_{safe_stem}_{idx:02d}.png"
        if not candidate.exists():
            break
        idx += 1

    if out_img.save(str(candidate), "PNG"):
        return candidate
    return None


def list_custom_icons(sprites_dir: Path) -> list[Path]:
    """Return paths of user-imported custom icon badges inside sprites_dir."""
    if not sprites_dir.exists():
        return []
    return sorted(
        p
        for p in sprites_dir.iterdir()
        if p.is_file()
        and p.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg")
        and p.stem.lower().startswith("custom")
    )


def delete_custom_icon(icon_path: Path, sprites_dir: Path) -> bool:
    """Safely remove a user custom icon inside sprites_dir."""
    try:
        resolved = icon_path.resolve()
        root = sprites_dir.resolve()
        if resolved.parent != root or not resolved.stem.lower().startswith("custom"):
            return False
        if resolved.exists():
            resolved.unlink()
            return True
    except OSError:
        return False
    return False
