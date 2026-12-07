"""500 trilingual (RU/EN/JA) theme stages ordered by escalating visual richness."""

from __future__ import annotations

from bisect import bisect_right
import colorsys
from dataclasses import dataclass

from .effects import resolve_border_style, resolve_effect_kind


@dataclass(frozen=True)
class ThemePalette:
    """Color tokens defining a window theme."""

    window_bg: str
    window_bg_alt: str
    card_bg: str
    card_bg_alt: str
    card_border: str
    text_primary: str
    text_secondary: str
    accent: str
    accent_hover: str
    accent_text: str
    badge_bg: str
    badge_text: str
    progress_bg: str
    progress_fill: str
    button_bg: str
    button_hover: str
    button_border: str


@dataclass(frozen=True)
class ThemeStage:
    """A visual theme unlocked at a click threshold."""

    id: str
    name_ru: str
    name_en: str
    name_ja: str
    desc_ru: str
    desc_en: str
    desc_ja: str
    default_threshold: int
    is_dark: bool
    palette: ThemePalette
    effect_id: str = "ripples"
    effect_ru: str = "Водная рябь"
    effect_en: str = "Ripples"
    effect_ja: str = "波紋"
    border_id: str = "solid_clean"
    border_ru: str = "Тонкая классика"
    border_en: str = "Clean Thin"
    border_ja: str = "クリーン"

    @property
    def name(self) -> str:
        return self.name_ru

    @property
    def description(self) -> str:
        return self.desc_ru

    def localized_name(self, lang: str) -> str:
        if lang == "en":
            return self.name_en
        if lang == "ja":
            return self.name_ja
        return self.name_ru

    def localized_description(self, lang: str) -> str:
        if lang == "en":
            return self.desc_en
        if lang == "ja":
            return self.desc_ja
        return self.desc_ru

    def localized_effect(self, lang: str) -> str:
        if lang == "en":
            return self.effect_en
        if lang == "ja":
            return self.effect_ja
        return self.effect_ru

    def localized_border(self, lang: str) -> str:
        if lang == "en":
            return self.border_en
        if lang == "ja":
            return self.border_ja
        return self.border_ru


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    """Convert #RRGGBB hex string to an (r, g, b) tuple."""
    cleaned = color.lstrip("#")
    return (
        int(cleaned[0:2], 16),
        int(cleaned[2:4], 16),
        int(cleaned[4:6], 16),
    )


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    """Convert (r, g, b) tuple to #RRGGBB string."""
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def hsl_to_hex(hue_deg: float, sat: float, light: float) -> str:
    """Convert HSL (hue in 0..360, sat/light in 0..1) to #RRGGBB."""
    h = (hue_deg % 360.0) / 360.0
    s = max(0.0, min(1.0, sat))
    l = max(0.0, min(1.0, light))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return rgb_to_hex((r * 255.0, g * 255.0, b * 255.0))


def interpolate_hex(start_hex: str, end_hex: str, progress: float) -> str:
    """Linearly interpolate between two #RRGGBB colors."""
    t = max(0.0, min(1.0, float(progress)))
    r1, g1, b1 = hex_to_rgb(start_hex)
    r2, g2, b2 = hex_to_rgb(end_hex)
    return rgb_to_hex((
        r1 + (r2 - r1) * t,
        g1 + (g2 - g1) * t,
        b1 + (b2 - b1) * t,
    ))


def relative_luminance(color_hex: str) -> float:
    """Approximate sRGB perceived brightness in [0.0, 1.0]."""
    r, g, b = hex_to_rgb(color_hex)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def build_theme_palette(
    *,
    window_bg: str,
    window_bg_alt: str,
    card_bg: str,
    card_bg_alt: str,
    card_border: str,
    text_primary: str,
    text_secondary: str,
    accent: str,
    is_dark: bool,
) -> ThemePalette:
    """Derive a complete, contrast-balanced ThemePalette from core color tokens."""
    accent_text = "#0B1117" if relative_luminance(accent) > 0.48 else "#FFFFFF"
    accent_hover = (
        interpolate_hex(accent, "#FFFFFF", 0.16)
        if is_dark
        else interpolate_hex(accent, "#000000", 0.16)
    )
    badge_bg = interpolate_hex(card_bg, accent, 0.25 if is_dark else 0.16)
    badge_text = (
        interpolate_hex(accent, "#FFFFFF", 0.40)
        if is_dark
        else interpolate_hex(accent, "#0F172A", 0.24)
    )
    progress_bg = interpolate_hex(card_bg, text_primary, 0.14 if is_dark else 0.12)
    button_bg = interpolate_hex(card_bg, text_primary, 0.05 if is_dark else 0.03)
    button_hover = interpolate_hex(card_bg, text_primary, 0.13 if is_dark else 0.09)

    return ThemePalette(
        window_bg=window_bg,
        window_bg_alt=window_bg_alt,
        card_bg=card_bg,
        card_bg_alt=card_bg_alt,
        card_border=card_border,
        text_primary=text_primary,
        text_secondary=text_secondary,
        accent=accent,
        accent_hover=accent_hover,
        accent_text=accent_text,
        badge_bg=badge_bg,
        badge_text=badge_text,
        progress_bg=progress_bg,
        progress_fill=accent,
        button_bg=button_bg,
        button_hover=button_hover,
        button_border=card_border,
    )


@dataclass(frozen=True)
class _HueSpec:
    id: str
    en: str
    ru: str
    ja: str
    hue: float
    accent_sat: float
    tint_scale: float


@dataclass(frozen=True)
class _MoodSpec:
    id: str
    en_prefix: str
    ru_prefix: str
    ja_prefix: str
    en_desc: str
    ru_desc: str
    ja_desc: str
    is_dark: bool
    win_s: float
    win_l: float
    card_s: float
    card_l: float
    border_s: float
    border_l: float
    accent_sat_mult: float
    accent_l: float
    hue_shift: float
    alt_l_delta: float


_HUES: tuple[_HueSpec, ...] = (
    _HueSpec("azure", "Azure", "Лазурь", "アジュール", 216.0, 0.85, 0.90),
    _HueSpec("sky", "Sky", "Небо", "スカイ", 202.0, 0.84, 0.90),
    _HueSpec("cobalt", "Cobalt", "Кобальт", "コバルト", 226.0, 0.82, 0.85),
    _HueSpec("emerald", "Emerald", "Изумруд", "エメラルド", 154.0, 0.78, 0.85),
    _HueSpec("amber", "Amber", "Янтарь", "アンバー", 36.0, 0.88, 0.95),
    _HueSpec("violet", "Violet", "Фиолет", "バイオレット", 258.0, 0.80, 0.85),
    _HueSpec("teal", "Teal", "Бирюза", "ティール", 178.0, 0.80, 0.85),
    _HueSpec("crimson", "Crimson", "Алый", "クリムゾン", 350.0, 0.82, 0.85),
    _HueSpec("cyan", "Cyan", "Циан", "シアン", 190.0, 0.85, 0.90),
    _HueSpec("indigo", "Indigo", "Индиго", "インディゴ", 240.0, 0.78, 0.82),
    _HueSpec("jade", "Jade", "Нефрит", "ジェイド", 166.0, 0.76, 0.82),
    _HueSpec("tangerine", "Tangerine", "Мандарин", "タンジェリン", 24.0, 0.88, 0.90),
    _HueSpec("rose", "Rose", "Роза", "ローズ", 334.0, 0.80, 0.85),
    _HueSpec("gold", "Gold", "Золото", "ゴールド", 46.0, 0.88, 0.95),
    _HueSpec("meadow", "Meadow", "Луг", "メドウ", 132.0, 0.72, 0.80),
    _HueSpec("plum", "Plum", "Слива", "プラム", 292.0, 0.74, 0.80),
    _HueSpec("scarlet", "Scarlet", "Кармин", "スカーレット", 4.0, 0.84, 0.85),
    _HueSpec("terracotta", "Terracotta", "Терракота", "テラコッタ", 14.0, 0.78, 0.85),
    _HueSpec("olive", "Olive", "Олива", "オリーブ", 76.0, 0.65, 0.75),
    _HueSpec("lime", "Lime", "Лайм", "ライム", 96.0, 0.74, 0.80),
    _HueSpec("amethyst", "Amethyst", "Аметист", "アメジスト", 274.0, 0.78, 0.85),
    _HueSpec("magenta", "Magenta", "Пурпур", "マゼンタ", 314.0, 0.78, 0.85),
    _HueSpec("slate", "Slate", "Сланец", "スレート", 210.0, 0.34, 0.25),
    _HueSpec("sand", "Sand", "Песок", "サンド", 38.0, 0.42, 0.32),
    _HueSpec("graphite", "Graphite", "Графит", "グラファイト", 220.0, 0.22, 0.14),
)

# 20 moods with rich two-tone color gradients ordered from airy daylight -> vibrant pastels/twilight -> luminous darks (20 * 25 = 500)
_MOODS: tuple[_MoodSpec, ...] = (
    _MoodSpec("paper", "Paper", "Бумага", "ペーパー", "Clean daylight gradient", "Светлый дневной градиент", "やわらかな昼のグラデ", False, 0.42, 0.90, 0.36, 0.93, 0.38, 0.80, 0.95, 0.44, 28.0, -0.09),
    _MoodSpec("cloud", "Cloud", "Облако", "クラウド", "Airy sky gradient", "Воздушный облачный градиент", "澄んだ空色グラデ", False, 0.50, 0.87, 0.46, 0.90, 0.42, 0.76, 0.92, 0.42, 36.0, -0.10),
    _MoodSpec("mist", "Mist", "Дымка", "ミスト", "Soft watercolor tint", "Акварельная дымка", "みずみずしい霧色", False, 0.58, 0.85, 0.56, 0.88, 0.48, 0.73, 0.94, 0.42, 44.0, -0.11),
    _MoodSpec("cream", "Cream", "Крем", "クリーム", "Warm sunlit cream", "Тёплый солнечный градиент", "あたたかなクリーム色", False, 0.62, 0.87, 0.60, 0.90, 0.50, 0.76, 0.90, 0.43, -32.0, -0.11),
    _MoodSpec("pastel", "Pastel", "Пастель", "パステル", "Vivid candy pastel", "Яркий пастельный перелив", "あざやかなパステル調", False, 0.78, 0.84, 0.76, 0.87, 0.58, 0.72, 0.92, 0.44, 52.0, -0.12),
    _MoodSpec("stone", "Stone", "Камень", "ストーン", "Rich mineral two-tone", "Минеральный двутонный фон", "深みある鉱物カラー", False, 0.48, 0.79, 0.50, 0.82, 0.44, 0.67, 0.88, 0.40, 28.0, -0.11),
    _MoodSpec("frost", "Frost", "Иней", "フロスト", "Crisp glacial duotone", "Морозный двуцветный лёд", "きらめく氷霜グラデ", False, 0.70, 0.82, 0.70, 0.85, 0.56, 0.69, 0.96, 0.40, -40.0, -0.12),
    _MoodSpec("silk", "Silk", "Шёлк", "シルク", "Iridescent silk prism", "Радужный шёлковый перелив", "虹色に光るシルク調", False, 0.76, 0.84, 0.76, 0.87, 0.58, 0.71, 0.98, 0.43, 66.0, -0.13),
    _MoodSpec("matte", "Matte", "Матовый", "マット", "Saturated color surface", "Насыщенный цветной тон", "こっくりカラー背景", False, 0.66, 0.74, 0.68, 0.77, 0.54, 0.60, 0.96, 0.36, 38.0, -0.13),
    _MoodSpec("dusk", "Dusk", "Сумерки", "ダスク", "Dramatic twilight sunset", "Сумеречный закатный градиент", "ドラマチックな夕暮れ", True, 0.74, 0.42, 0.76, 0.52, 0.64, 0.64, 1.00, 0.68, 52.0, -0.18),
    _MoodSpec("graphite_dark", "Dusk Slate", "Тёмный сланец", "ダークスレート", "Deep slate gradient", "Глубокий сланцевый перелив", "重厚なダークスレート", True, 0.44, 0.14, 0.46, 0.22, 0.42, 0.32, 0.94, 0.62, 36.0, -0.08),
    _MoodSpec("shadow", "Shadow", "Тень", "シャドウ", "Moody jewel shadow", "Атмосферная цветная тень", "しっとりと深い影色", True, 0.52, 0.13, 0.54, 0.20, 0.46, 0.30, 0.88, 0.60, 46.0, -0.08),
    _MoodSpec("carbon", "Carbon", "Карбон", "カーボン", "Metallic carbon duotone", "Металлический карбон", "メタリックなカーボン", True, 0.40, 0.11, 0.42, 0.18, 0.38, 0.28, 0.96, 0.60, 34.0, -0.08),
    _MoodSpec("velvet", "Velvet", "Бархат", "ベルベット", "Royal velvet gradient", "Королевский бархат", "上質なロイヤルベルベット", True, 0.68, 0.15, 0.70, 0.24, 0.56, 0.34, 0.94, 0.64, 44.0, -0.10),
    _MoodSpec("midnight", "Midnight", "Полночь", "ミッドナイト", "Deep cosmic night", "Глубокий космический градиент", "星降るミッドナイト", True, 0.78, 0.12, 0.80, 0.21, 0.64, 0.32, 1.00, 0.62, 54.0, -0.10),
    _MoodSpec("deep", "Deep", "Глубина", "ディープ", "Rich jewel saturation", "Насыщенный самоцвет", "濃密な宝石グラデ", True, 0.84, 0.14, 0.86, 0.24, 0.68, 0.35, 1.00, 0.60, 58.0, -0.11),
    _MoodSpec("terminal", "Terminal", "Терминал", "ターミナル", "Cyber phosphor matrix", "Кибер-матричный градиент", "電脳マトリックス風", True, 0.74, 0.09, 0.76, 0.16, 0.62, 0.26, 1.00, 0.56, 30.0, -0.08),
    _MoodSpec("neon", "Neon", "Неон", "ネオン", "Electric neon duotone", "Электрический неоновый перелив", "まばゆいネオン発光", True, 0.86, 0.11, 0.88, 0.20, 0.74, 0.32, 1.00, 0.62, 76.0, -0.10),
    _MoodSpec("obsidian", "Obsidian", "Обсидиан", "オブシディアン", "Volcanic obsidian glow", "Вулканический обсидиан", "炎を秘めた黒曜石", True, 0.76, 0.08, 0.78, 0.16, 0.64, 0.26, 1.00, 0.62, 48.0, -0.09),
    _MoodSpec("eclipse", "Eclipse", "Затмение", "エクリプス", "Celestial aurora finale", "Небесное затмение", "荘厳なオーロラ終幕", True, 0.90, 0.10, 0.92, 0.20, 0.78, 0.32, 1.00, 0.66, 88.0, -0.11),
)


def _default_threshold_for_index(index: int) -> int:
    """Smoothly escalating click thresholds for 500 stages."""
    if index == 0:
        return 0
    if index <= 20:
        return index * 10
    if index <= 100:
        return 200 + (index - 20) * 25
    if index <= 250:
        return 2200 + (index - 100) * 50
    return 9700 + (index - 250) * 100


def _build_all_stages() -> tuple[ThemeStage, ...]:
    stages: list[ThemeStage] = []
    idx = 0
    for mood in _MOODS:
        for hue in _HUES:
            sat_scale = max(0.28, hue.tint_scale)
            alt_hue = hue.hue + mood.hue_shift
            win_bg = hsl_to_hex(hue.hue, mood.win_s * sat_scale, mood.win_l)
            win_bg_alt = hsl_to_hex(
                alt_hue,
                min(1.0, mood.win_s * sat_scale * 1.1),
                max(0.04, min(0.96, mood.win_l + mood.alt_l_delta)),
            )
            card_bg = hsl_to_hex(hue.hue, mood.card_s * sat_scale, mood.card_l)
            card_bg_alt = hsl_to_hex(
                alt_hue,
                min(1.0, mood.card_s * sat_scale * 1.15),
                max(0.05, min(0.97, mood.card_l + mood.alt_l_delta)),
            )
            card_border = hsl_to_hex(hue.hue, mood.border_s * sat_scale, mood.border_l)

            avg_lum = 0.5 * (relative_luminance(card_bg) + relative_luminance(card_bg_alt))
            effective_dark = mood.is_dark or (avg_lum < 0.45)

            if effective_dark:
                text_primary = hsl_to_hex(hue.hue, 0.16 * sat_scale, 0.96)
                text_secondary = hsl_to_hex(hue.hue, 0.18 * sat_scale, 0.78)
            else:
                text_primary = hsl_to_hex(hue.hue, 0.30 * sat_scale, 0.12)
                text_secondary = hsl_to_hex(hue.hue, 0.22 * sat_scale, 0.36)

            accent = hsl_to_hex(
                hue.hue,
                min(1.0, hue.accent_sat * mood.accent_sat_mult),
                mood.accent_l,
            )

            palette = build_theme_palette(
                window_bg=win_bg,
                window_bg_alt=win_bg_alt,
                card_bg=card_bg,
                card_bg_alt=card_bg_alt,
                card_border=card_border,
                text_primary=text_primary,
                text_secondary=text_secondary,
                accent=accent,
                is_dark=effective_dark,
            )

            effect_id, effect_ru, effect_en, effect_ja = resolve_effect_kind(mood.id, hue.id)
            border_id, border_ru, border_en, border_ja = resolve_border_style(
                mood.id, hue.id, effect_id
            )

            stages.append(
                ThemeStage(
                    id=f"{mood.id}_{hue.id}",
                    name_ru=f"{mood.ru_prefix}: {hue.ru}",
                    name_en=f"{mood.en_prefix} {hue.en}",
                    name_ja=f"{mood.ja_prefix}・{hue.ja}",
                    desc_ru=f"{mood.ru_desc} • {hue.ru}",
                    desc_en=f"{mood.en_desc} • {hue.en}",
                    desc_ja=f"{mood.ja_desc} • {hue.ja}",
                    default_threshold=_default_threshold_for_index(idx),
                    is_dark=effective_dark,
                    palette=palette,
                    effect_id=effect_id,
                    effect_ru=effect_ru,
                    effect_en=effect_en,
                    effect_ja=effect_ja,
                    border_id=border_id,
                    border_ru=border_ru,
                    border_en=border_en,
                    border_ja=border_ja,
                )
            )
            idx += 1
    return tuple(stages)


DEFAULT_STAGES: tuple[ThemeStage, ...] = _build_all_stages()


def default_thresholds() -> list[int]:
    """Return the default click thresholds for all stages."""
    return [stage.default_threshold for stage in DEFAULT_STAGES]


def build_uniform_thresholds(step: int) -> list[int]:
    """Generate evenly spaced thresholds (0, step, 2*step, ...) for all stages."""
    safe_step = max(1, int(step))
    return [idx * safe_step for idx in range(len(DEFAULT_STAGES))]


def normalize_thresholds(thresholds: list[int] | None) -> list[int]:
    """Ensure thresholds have the right length, start at 0, and strictly increase."""
    defaults = default_thresholds()
    if not thresholds or len(thresholds) != len(defaults):
        return defaults

    result = [0]
    for idx in range(1, len(defaults)):
        raw = thresholds[idx]
        value = int(raw) if isinstance(raw, (int, float)) else defaults[idx]
        min_allowed = result[-1] + 1
        result.append(max(min_allowed, value))
    return result


def resolve_stage(clicks: int, thresholds: list[int]) -> tuple[int, ThemeStage, int | None]:
    """Return (stage_index, stage, next_threshold) for the given click count."""
    normalized = normalize_thresholds(thresholds)
    safe_clicks = max(0, int(clicks))

    active_idx = max(0, bisect_right(normalized, safe_clicks) - 1)
    next_threshold = (
        normalized[active_idx + 1] if active_idx + 1 < len(normalized) else None
    )
    return active_idx, DEFAULT_STAGES[active_idx], next_threshold


def interpolate_palette(
    start: ThemePalette, end: ThemePalette, progress: float
) -> ThemePalette:
    """Interpolate every token between two ThemePalette instances."""
    t = max(0.0, min(1.0, float(progress)))
    if t <= 0.0:
        return start
    if t >= 1.0:
        return end

    fields = start.__dataclass_fields__.keys()
    interpolated = {
        field: interpolate_hex(getattr(start, field), getattr(end, field), t)
        for field in fields
    }
    return ThemePalette(**interpolated)
