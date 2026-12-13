"""Определение цвета заливки ячеек Excel и проверка, красная ли она."""
import colorsys
import re

from openpyxl.styles.colors import COLOR_INDEX

# Порядок цветов темы в Excel (индекс cell.fill.start_color.theme)
_THEME_ORDER = ["lt1", "dk1", "lt2", "dk2", "accent1", "accent2", "accent3",
                "accent4", "accent5", "accent6", "hlink", "folHlink"]


def load_theme_colors(wb) -> list:
    """Цвета темы книги в виде ['FFFFFF', '000000', ...] (None, если не нашли)."""
    xml = getattr(wb, "loaded_theme", None)
    if not xml:
        return []
    if isinstance(xml, bytes):
        xml = xml.decode("utf-8", "ignore")
    result = []
    for name in _THEME_ORDER:
        block = re.search(rf"<a:{name}>(.*?)</a:{name}>", xml, re.S)
        value = re.search(r'(?:srgbClr val|lastClr)="([0-9A-Fa-f]{6})"', block.group(1)) if block else None
        result.append(value.group(1).upper() if value else None)
    return result


def _apply_tint(rgb: str, tint: float) -> str:
    if not tint:
        return rgb
    r, g, b = (int(rgb[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = l * (1 + tint) if tint < 0 else l * (1 - tint) + tint
    r, g, b = colorsys.hls_to_rgb(h, min(max(l, 0), 1), s)
    return "%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def fill_rgb(cell, theme_colors=()):
    """Цвет сплошной заливки ячейки как 'RRGGBB' или None, если заливки нет."""
    fill = getattr(cell, "fill", None)
    if fill is None or fill.fill_type != "solid":
        return None
    color = fill.start_color
    if color is None:
        return None
    try:
        if color.type == "rgb":
            return color.rgb[-6:].upper() if isinstance(color.rgb, str) else None
        if color.type == "indexed":
            return COLOR_INDEX[color.indexed][-6:].upper()
        if color.type == "theme" and color.theme < len(theme_colors) and theme_colors[color.theme]:
            return _apply_tint(theme_colors[color.theme], color.tint or 0)
    except (TypeError, ValueError, IndexError):
        return None
    return None


def is_red_rgb(rgb) -> bool:
    """
    Красный по тону, а не по точному коду: FF0000, E06666, CC0000 — красные;
    бледно-розовый (F4CCCC), оранжевый, жёлтый, серый — нет.
    """
    if not rgb or len(rgb) != 6:
        return False
    r, g, b = (int(rgb[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    hue = h * 360
    return (hue <= 15 or hue >= 345) and s >= 0.4 and 0.3 <= l <= 0.75


def is_red_cell(cell, theme_colors=()) -> bool:
    return is_red_rgb(fill_rgb(cell, theme_colors))
