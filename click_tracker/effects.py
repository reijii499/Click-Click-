"""36 theme-matched animated effects and 12 varied border styles."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QConicalGradient,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QFrame, QWidget

if TYPE_CHECKING:
    from .anime_sprites import AnimeSpriteBank
    from .themes import ThemePalette

EFFECT_NAMES: dict[str, tuple[str, str, str]] = {
    "fire": ("Огонь", "Fire", "ほのお・炎"),
    "explosion": ("Взрывы", "Explosions", "ばくはつ火花"),
    "rain": ("Дождь", "Rain", "あめふり"),
    "waterfall": ("Водопад", "Waterfall", "たきしぶき"),
    "sakura": ("Сакура", "Sakura", "さくら吹雪"),
    "foliage": ("Листва", "Foliage", "もみじ舞う"),
    "sunset": ("Закат", "Sunset", "ゆうやけ空"),
    "snow": ("Снегопад", "Snowfall", "ゆきふり"),
    "aurora": ("Сияние", "Aurora", "オーロラ"),
    "matrix": ("Матрица", "Matrix", "マトリックス"),
    "starfield": ("Звёзды", "Starfield", "きらめく星空"),
    "bubbles": ("Пузырьки", "Bubbles", "シャボン玉"),
    "lightning": ("Молнии", "Lightning", "いなずま"),
    "sandstorm": ("Песчаный ветер", "Sand Wind", "すなあらし"),
    "embers": ("Угли", "Embers", "のこり火"),
    "ripples": ("Водная рябь", "Ripples", "みずの波紋"),
    "bokeh": ("Боке", "Bokeh", "ボケきらめき"),
    "confetti": ("Искры света", "Prisms", "プリズム光"),
    "frost_crystals": ("Морозные узоры", "Frost Crystals", "こおりの結晶"),
    "meteor": ("Метеорный дождь", "Meteor Shower", "ながれ星"),
    "fireflies": ("Светлячки", "Fireflies", "ほたるの光"),
    "plasma": ("Плазма", "Plasma", "プラズマ波"),
    "fireworks": ("Салют", "Fireworks", "うちあげ花火"),
    "waves": ("Морские волны", "Ocean Waves", "うみの波"),
    "laser": ("Лазерные лучи", "Laser Beams", "レーザー光"),
    "dandelion": ("Одуванчики", "Dandelion", "たんぽぽ綿毛"),
    "ash": ("Пепел", "Drifting Ash", "ただよう灰"),
    "honeycomb": ("Соты", "Honeycomb", "ハニカム模様"),
    "scanlines": ("Сканлайны", "CRT Scanlines", "スキャンライン"),
    "petals_gold": ("Золотой листопад", "Golden Leaves", "こがねの落ち葉"),
    "nebula": ("Туманность", "Nebula", "星雲ミスト"),
    "glitter": ("Мерцание", "Glitter", "キラキラ星"),
    "sonar": ("Сонар", "Sonar Sweep", "ソナー波"),
    "smoke": ("Лёгкий дым", "Soft Smoke", "やわらか霧"),
    "lava": ("Лава", "Magma Lava", "マグマの炎"),
    "prism_rays": ("Лучи призмы", "Prism Rays", "ひかりの筋"),
}

BORDER_NAMES: dict[str, tuple[str, str, str]] = {
    "solid_clean": ("Тонкая классика", "Clean Thin", "シンプル枠"),
    "glow_neon": ("Неоновое свечение", "Neon Glow", "ネオン発光"),
    "gradient_sunset": ("Градиентная рамка", "Gradient Frame", "グラデ枠"),
    "dashed_tech": ("Техно-пунктир", "Tech Dashed", "テック破線"),
    "dotted_soft": ("Нежный пунктир", "Soft Dotted", "ドット点線"),
    "double_frame": ("Двойная рамка", "Double Frame", "ダブル枠"),
    "animated_flow": ("Бегущий перелив", "Flowing Outline", "ながれる枠"),
    "frost_edge": ("Ледяная кромка", "Frosted Edge", "こおりの縁"),
    "ember_edge": ("Огненный пульс", "Ember Pulse", "ほのおパルス"),
    "corner_brackets": ("Тех-уголки", "Corner Brackets", "コーナー枠"),
    "floral_tint": ("Мягкая окантовка", "Floral Tint", "やさしい縁"),
    "chiseled_stone": ("Рельефная кромка", "Chiseled Edge", "シャープ縁"),
}


def resolve_effect_kind(mood_id: str, hue_id: str) -> tuple[str, str, str, str]:
    """Map a (mood, hue) theme pair to one of 36 fitting effects."""
    if mood_id == "terminal":
        if hue_id in ("amber", "gold", "crimson", "scarlet", "tangerine"):
            kind = "scanlines"
        elif hue_id in ("cyan", "cobalt", "violet", "magenta"):
            kind = "laser"
        else:
            kind = "matrix"
    elif mood_id in ("neon", "eclipse") and hue_id in ("gold", "magenta", "rose"):
        kind = "fireworks"
    elif mood_id in ("neon", "eclipse") and hue_id in ("crimson", "scarlet", "tangerine"):
        kind = "explosion"
    elif mood_id in ("obsidian", "eclipse") and hue_id in ("terracotta", "crimson", "scarlet"):
        kind = "lava"
    elif mood_id in ("obsidian", "neon") and hue_id in ("amber", "tangerine", "gold"):
        kind = "fire"
    elif mood_id in ("neon", "eclipse") and hue_id in ("cyan", "lime", "azure", "cobalt"):
        kind = "laser"
    elif mood_id in ("carbon", "graphite_dark") and hue_id in ("cyan", "azure", "cobalt", "violet", "indigo"):
        kind = "lightning"
    elif mood_id in ("midnight", "obsidian", "eclipse") and hue_id in ("sky", "azure", "cobalt", "gold"):
        kind = "meteor"
    elif mood_id in ("midnight", "deep", "eclipse") and hue_id in ("amethyst", "plum", "magenta", "indigo"):
        kind = "nebula"
    elif mood_id in ("midnight", "deep", "velvet", "shadow") and hue_id in ("meadow", "olive", "lime", "emerald"):
        kind = "fireflies"
    elif mood_id in ("deep", "velvet", "neon") and hue_id in ("violet", "amethyst", "plum", "magenta"):
        kind = "plasma"
    elif mood_id in ("graphite_dark", "carbon", "deep") and hue_id in ("emerald", "teal", "cyan", "jade"):
        kind = "sonar"
    elif mood_id == "frost" and hue_id in ("azure", "cobalt", "indigo", "slate"):
        kind = "frost_crystals"
    elif hue_id in ("cyan", "teal", "jade") and mood_id in ("frost", "silk", "mist"):
        kind = "waterfall"
    elif mood_id in ("cloud", "mist", "deep") and hue_id in ("azure", "sky", "cobalt", "teal"):
        kind = "waves" if mood_id in ("cloud", "deep") else "rain"
    elif mood_id in ("mist", "dusk", "shadow") and hue_id in ("azure", "sky", "cobalt", "indigo", "slate", "graphite"):
        kind = "rain"
    elif hue_id in ("rose", "magenta", "plum", "amethyst") and mood_id in ("paper", "pastel", "cream", "silk", "velvet", "mist"):
        kind = "sakura"
    elif mood_id in ("dusk", "cream", "silk", "velvet") and hue_id in ("gold", "amber", "tangerine"):
        kind = "petals_gold" if mood_id in ("cream", "velvet") else "sunset"
    elif hue_id in ("meadow", "emerald", "olive", "lime", "jade") and mood_id in ("paper", "pastel", "cream", "silk", "stone", "dusk", "matte", "mist"):
        kind = "foliage"
    elif mood_id in ("dusk", "pastel") and hue_id in ("terracotta", "rose", "plum", "tangerine"):
        kind = "sunset"
    elif mood_id in ("frost", "cloud", "paper") and hue_id in ("sky", "slate", "graphite"):
        kind = "snow"
    elif mood_id in ("midnight", "deep", "velvet") and hue_id in ("teal", "jade", "cyan"):
        kind = "aurora"
    elif mood_id in ("midnight", "obsidian", "eclipse", "carbon") and hue_id in ("slate", "graphite", "indigo"):
        kind = "starfield"
    elif hue_id in ("teal", "cyan", "jade", "sky") and mood_id in ("pastel", "velvet"):
        kind = "bubbles"
    elif mood_id in ("cream", "silk", "pastel", "paper") and hue_id in ("sand", "gold", "amber"):
        kind = "dandelion"
    elif hue_id in ("amber", "gold", "sand") and mood_id in ("carbon", "graphite_dark", "matte", "stone"):
        kind = "honeycomb"
    elif hue_id in ("sand", "terracotta", "olive") and mood_id in ("stone", "matte", "dusk", "cream"):
        kind = "sandstorm"
    elif mood_id in ("shadow", "carbon", "obsidian", "stone") and hue_id in ("graphite", "slate", "terracotta"):
        kind = "ash"
    elif mood_id in ("shadow", "cloud", "mist") and hue_id in ("plum", "indigo", "slate", "graphite"):
        kind = "smoke"
    elif mood_id in ("shadow", "carbon", "graphite_dark", "velvet", "obsidian") and hue_id in ("crimson", "scarlet", "tangerine", "terracotta", "amber", "gold", "rose"):
        kind = "embers"
    elif mood_id in ("silk", "pastel", "frost", "cream") and hue_id in ("rose", "gold", "sky", "violet", "lime"):
        kind = "glitter"
    elif mood_id in ("paper", "silk", "cloud") and hue_id in ("azure", "gold", "rose", "cyan"):
        kind = "prism_rays"
    elif mood_id in ("paper", "stone", "matte", "graphite_dark") and hue_id in ("teal", "cyan", "azure", "slate", "jade", "graphite"):
        kind = "ripples"
    elif mood_id in ("pastel", "cream", "silk", "velvet", "cloud", "shadow"):
        kind = "bokeh"
    else:
        kind = "confetti"

    ru, en, ja = EFFECT_NAMES[kind]
    return kind, ru, en, ja


def resolve_border_style(
    mood_id: str, hue_id: str, effect_id: str
) -> tuple[str, str, str, str]:
    """Select one of 12 varied border/outline styles matching the theme."""
    if effect_id in ("matrix", "scanlines", "laser"):
        b = "dashed_tech"
    elif effect_id in ("explosion", "fireworks", "lightning"):
        b = "glow_neon"
    elif effect_id in ("fire", "lava", "embers"):
        b = "ember_edge"
    elif effect_id in ("aurora", "waves", "waterfall", "plasma"):
        b = "animated_flow"
    elif effect_id in ("sunset", "prism_rays"):
        b = "gradient_sunset"
    elif effect_id in ("snow", "frost_crystals"):
        b = "frost_edge"
    elif effect_id in ("sakura", "foliage", "petals_gold", "bubbles"):
        b = "floral_tint"
    elif effect_id in ("bokeh", "dandelion", "glitter", "fireflies"):
        b = "dotted_soft"
    elif effect_id in ("starfield", "nebula", "meteor"):
        b = "double_frame"
    elif effect_id in ("sonar", "honeycomb") or mood_id in ("carbon", "graphite_dark"):
        b = "corner_brackets"
    elif effect_id in ("sandstorm", "ash", "rain", "smoke") or mood_id == "stone":
        b = "chiseled_stone"
    else:
        b = "solid_clean"

    ru, en, ja = BORDER_NAMES[b]
    return b, ru, en, ja


@dataclass
class _ChibiActor:
    sprite_idx: int
    x: float
    y: float
    vx: float
    scale_h: float
    alpha: float
    phase: float
    flip_x: bool
    hop: float = 0.0
    vhop: float = 0.0


@dataclass
class _Particle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    alpha: float
    phase: float
    rot: float
    vrot: float
    life: float = 1.0
    max_life: float = 1.0
    glyph: str = "1"
    burst: bool = False


class EffectCanvas(QWidget):
    """Lightweight animated effect and custom border renderer clipped to card bounds."""

    def __init__(self, corner_radius: int = 9, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._corner_radius = corner_radius
        self._effect_kind = "ripples"
        self._border_kind = "solid_clean"
        self._accent = QColor("#2563EB")
        self._secondary = QColor("#64748B")
        self._border_color = QColor("#CBD5E1")
        self._card_bg = QColor("#FFFFFF")
        self._is_dark = False
        self._paused = False
        self._visual_suspended = False
        self._rng = random.Random()
        self._particles: list[_Particle] = []
        self._time = 0.0
        self._click_flash = 0.0
        self._arc_points: list[list[QPointF]] = []
        self._sprite_bank: AnimeSpriteBank | None = None
        self._show_anime = True
        self._anime_pack_filter = "all"
        self._anime_scale = 1.0
        self._anime_density = 1.0
        self._anime_speed = 1.0
        self._chibis: list[_ChibiActor] = []
        self._stage_progress = 0.0
        self._combo_heat = 0.0
        self._combo_fever = False
        self._wave_progress = 1.0
        self._wave_from = QColor("#2563EB")
        self._wave_to = QColor("#38BDF8")

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._step)

    def set_sprite_bank(self, bank: AnimeSpriteBank | None) -> None:
        self._sprite_bank = bank
        self._seed_chibis()
        self.update()

    def set_show_anime(self, show: bool) -> None:
        if self._show_anime != show:
            self._show_anime = show
            if show and not self._chibis:
                self._seed_chibis()
            self.update()

    def set_anime_settings(
        self,
        pack_filter: str = "all",
        scale_pct: int = 100,
        density_pct: int = 100,
        speed_pct: int = 100,
    ) -> None:
        """Apply character pack filter, size, count, and movement speed multipliers."""
        new_scale = max(0.6, min(1.6, scale_pct / 100.0))
        new_density = max(0.4, min(2.0, density_pct / 100.0))
        new_speed = max(0.3, min(2.5, speed_pct / 100.0))
        needs_reseed = (
            pack_filter != self._anime_pack_filter
            or abs(new_scale - self._anime_scale) >= 0.01
            or abs(new_density - self._anime_density) >= 0.01
        )
        speed_changed = abs(new_speed - self._anime_speed) >= 0.01
        self._anime_pack_filter = pack_filter
        self._anime_scale = new_scale
        self._anime_density = new_density
        self._anime_speed = new_speed
        if needs_reseed:
            self._seed_chibis()
            self.update()
        elif speed_changed:
            self.update()

    def set_effect(
        self,
        effect_kind: str,
        palette: ThemePalette,
        is_dark: bool,
        border_kind: str = "solid_clean",
        stage_progress: float = 0.0,
    ) -> None:
        new_prog = max(0.0, min(1.0, float(stage_progress)))
        changed = (effect_kind != self._effect_kind) or (
            abs(new_prog - self._stage_progress) >= 0.08
        )
        self._effect_kind = effect_kind if effect_kind in EFFECT_NAMES else "ripples"
        self._border_kind = border_kind if border_kind in BORDER_NAMES else "solid_clean"
        self._stage_progress = new_prog
        self._accent = QColor(palette.accent)
        self._secondary = QColor(palette.badge_text)
        self._border_color = QColor(palette.card_border)
        self._card_bg = QColor(palette.card_bg)
        self._is_dark = is_dark
        if changed or not self._particles:
            self._seed_particles()
            self._seed_chibis()
        self._sync_timer()
        self.update()

    def trigger_stage_up_celebration(
        self,
        from_accent: str | None = None,
        to_accent: str | None = None,
    ) -> None:
        """Spawn a celebratory burst, joyful anime hop, and chromatic wave on theme change."""
        if from_accent and to_accent:
            self._wave_from = QColor(from_accent)
            self._wave_to = QColor(to_accent)
            self._wave_progress = 0.0
        if self._paused or not self.isVisible():
            return
        w = max(40.0, float(self.width()))
        h = max(20.0, float(self.height()))
        self._click_flash = 1.0
        cx, cy = w * 0.5, h * 0.5
        for _ in range(18):
            ang = self._rng.uniform(0.0, math.tau)
            spd = self._rng.uniform(42.0, 125.0)
            self._particles.append(
                _Particle(
                    x=cx,
                    y=cy,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    size=self._rng.uniform(2.0, 4.4),
                    alpha=1.0,
                    phase=self._rng.uniform(0.0, math.tau),
                    rot=self._rng.uniform(0.0, math.tau),
                    vrot=self._rng.uniform(-5.0, 5.0),
                    life=0.75,
                    max_life=0.75,
                    burst=True,
                )
            )
        for actor in self._chibis:
            actor.vhop = self._rng.uniform(45.0, 80.0)

    def set_paused(self, paused: bool) -> None:
        self._paused = paused
        self._sync_timer()
        self.update()

    def set_visual_suspended(self, suspended: bool) -> None:
        """Pause background particle animation during fullscreen/game DND mode."""
        want = bool(suspended)
        if self._visual_suspended != want:
            self._visual_suspended = want
            self._sync_timer()

    def set_combo_heat(self, heat: float, fever: bool = False) -> None:
        """Scale glow intensity, particle energy, and Fever aura from click combo."""
        clamped = max(0.0, min(1.0, float(heat)))
        want_fever = bool(fever)
        if abs(clamped - self._combo_heat) >= 0.015 or want_fever != self._combo_fever:
            self._combo_heat = clamped
            self._combo_fever = want_fever
            self.update()

    def trigger_click_pulse(self) -> None:
        """Spawn a click-reactive burst matching the active effect."""
        if self._paused or not self.isVisible():
            return
        w = max(40.0, float(self.width()))
        h = max(20.0, float(self.height()))
        self._click_flash = 1.0

        kind = self._effect_kind
        extra = 3 if self._combo_fever else (1 if self._combo_heat >= 0.4 else 0)
        if kind in ("explosion", "fireworks", "fire", "lava", "embers", "confetti"):
            cx = self._rng.uniform(w * 0.16, w * 0.84)
            cy = h * 0.85 if kind in ("fire", "lava") else self._rng.uniform(h * 0.25, h * 0.75)
            count = (12 if kind in ("explosion", "fireworks") else 5) + extra * 3
            for _ in range(count):
                ang = self._rng.uniform(0.0, math.tau)
                spd = self._rng.uniform(28.0, 100.0)
                self._particles.append(
                    _Particle(
                        x=cx,
                        y=cy,
                        vx=math.cos(ang) * spd,
                        vy=math.sin(ang) * spd - (24.0 if kind in ("fire", "lava") else 0.0),
                        size=self._rng.uniform(1.8, 4.0),
                        alpha=0.95,
                        phase=self._rng.uniform(0.0, math.tau),
                        rot=self._rng.uniform(0.0, math.tau),
                        vrot=self._rng.uniform(-4.0, 4.0),
                        life=0.58,
                        max_life=0.58,
                        burst=True,
                    )
                )
        elif kind in ("ripples", "rain", "waterfall", "sonar", "waves"):
            self._particles.append(
                _Particle(
                    x=self._rng.uniform(w * 0.15, w * 0.85),
                    y=h * 0.75 if kind in ("rain", "waterfall", "waves") else self._rng.uniform(h * 0.25, h * 0.75),
                    vx=0.0,
                    vy=0.0,
                    size=2.0,
                    alpha=0.90,
                    phase=0.0,
                    rot=0.0,
                    vrot=0.0,
                    life=0.75,
                    max_life=0.75,
                    burst=True,
                )
            )
        elif kind in ("lightning", "laser"):
            self._spawn_lightning_arc()
        elif kind in ("sakura", "foliage", "petals_gold", "snow", "bubbles", "dandelion"):
            self._particles.append(
                self._make_ambient_particle(w, h, spawn_at_edge=True)
            )

        if len(self._particles) > 60:
            self._particles = self._particles[-60:]

        for actor in self._chibis:
            if actor.hop <= 0.5:
                actor.vhop = self._rng.uniform(28.0, 58.0)

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        if not self._particles:
            self._seed_particles()
        if not self._chibis:
            self._seed_chibis()
        self._sync_timer()

    def hideEvent(self, event) -> None:  # type: ignore[override]
        super().hideEvent(event)
        self._timer.stop()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if not self._particles:
            self._seed_particles()
        if not self._chibis:
            self._seed_chibis()

    def _sync_timer(self) -> None:
        if self.isVisible() and not self._paused and not self._visual_suspended:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()

    def _target_count(self) -> int:
        area = max(1, self.width() * self.height())
        base = 16 if area < 15000 else 24
        if self._effect_kind in ("rain", "waterfall", "snow", "starfield", "matrix", "ash"):
            base += 8
        elif self._effect_kind in ("sunset", "aurora", "ripples", "waves", "plasma", "sonar", "scanlines"):
            base = max(8, base - 7)
        density_mult = (0.65 + 0.90 * self._stage_progress) * (1.0 + 0.45 * self._combo_heat)
        return max(6, int(round(base * density_mult)))

    def _active_sprites(self):
        if self._sprite_bank is None:
            return []
        themed = self._sprite_bank.sprites_for_effect(
            self._effect_kind, self._anime_pack_filter
        )
        all_s = self._sprite_bank.all_sprites
        # Blend extra portraits only when automatic ("all") filter is active
        if self._anime_pack_filter == "all" and len(all_s) > len(themed) and len(themed) > 0:
            return themed + [s for s in all_s if s not in themed][:20]
        return themed

    def _seed_chibis(self) -> None:
        sprites = self._active_sprites()
        if not sprites:
            self._chibis.clear()
            return
        w = max(80.0, float(self.width()))
        h = max(32.0, float(self.height()))
        is_compact = h < 70.0
        base_count = (
            3 + round(self._stage_progress * 9)
            if is_compact
            else 6 + round(self._stage_progress * 20)
        )
        count = max(1, min(40, int(round(base_count * self._anime_density))))
        actors: list[_ChibiActor] = []
        for idx in range(count):
            speed = self._rng.uniform(7.0, 19.0) * (1.0 if idx % 2 == 0 else -1.0)
            raw_scale = (
                self._rng.uniform(h * 0.62, h * 0.88)
                if is_compact
                else self._rng.uniform(42.0, 74.0)
            ) * self._anime_scale
            scale_h = max(12.0, min(h * (1.02 if is_compact else 0.92), raw_scale))
            base_y = (
                max(0.0, h - scale_h - self._rng.uniform(0.0, 3.0))
                if is_compact
                else self._rng.uniform(h * 0.10, max(h * 0.14, h - scale_h - 4.0))
            )
            actors.append(
                _ChibiActor(
                    sprite_idx=idx % len(sprites),
                    x=self._rng.uniform(0.0, w),
                    y=base_y,
                    vx=speed,
                    scale_h=scale_h,
                    alpha=self._rng.uniform(0.38, 0.56) if is_compact else self._rng.uniform(0.42, 0.68),
                    phase=self._rng.uniform(0.0, math.tau),
                    flip_x=(speed < 0.0),
                )
            )
        self._chibis = actors

    def _step_chibis(self, dt: float, w: float) -> None:
        if not self._show_anime or not self._chibis:
            return
        for c in self._chibis:
            c.x += c.vx * self._anime_speed * dt
            if c.x < -c.scale_h:
                c.x = w + 4.0
            elif c.x > w + c.scale_h:
                c.x = -c.scale_h
            if c.hop > 0.0 or c.vhop > 0.0:
                c.hop += c.vhop * dt
                c.vhop -= 190.0 * dt
                if c.hop <= 0.0:
                    c.hop = 0.0
                    c.vhop = 0.0

    def _draw_chibis(self, painter: QPainter) -> None:
        if not self._show_anime or not self._chibis:
            return
        sprites = self._active_sprites()
        if not sprites:
            return
        for c in self._chibis:
            pix = sprites[c.sprite_idx % len(sprites)]
            if pix.isNull() or pix.height() <= 0:
                continue
            draw_h = c.scale_h
            draw_w = draw_h * (pix.width() / pix.height())
            bob = math.sin(self._time * 3.4 + c.phase) * 1.8
            draw_y = c.y + bob - c.hop
            painter.save()
            painter.setOpacity(c.alpha * (0.55 if self._paused else 1.0))
            if c.flip_x:
                painter.translate(c.x + draw_w, draw_y)
                painter.scale(-1.0, 1.0)
                painter.drawPixmap(QRectF(0.0, 0.0, draw_w, draw_h), pix, QRectF(pix.rect()))
            else:
                painter.drawPixmap(QRectF(c.x, draw_y, draw_w, draw_h), pix, QRectF(pix.rect()))
            painter.restore()

    def _seed_particles(self) -> None:
        w = max(40.0, float(self.width()))
        h = max(20.0, float(self.height()))
        self._particles = [
            self._make_ambient_particle(w, h, spawn_at_edge=False)
            for _ in range(self._target_count())
        ]
        self._arc_points.clear()

    def _make_ambient_particle(
        self, w: float, h: float, *, spawn_at_edge: bool
    ) -> _Particle:
        k = self._effect_kind
        rng = self._rng
        glyphs = ("0", "1", "|", ":", "+", "*")

        if k in ("fire", "lava"):
            return _Particle(
                x=rng.uniform(0.0, w),
                y=h + rng.uniform(0.0, 6.0) if spawn_at_edge else rng.uniform(0.0, h),
                vx=rng.uniform(-10.0, 10.0),
                vy=-rng.uniform(18.0, 48.0),
                size=rng.uniform(3.5, 9.0),
                alpha=rng.uniform(0.35, 0.78),
                phase=rng.uniform(0.0, math.tau),
                rot=0.0,
                vrot=0.0,
            )
        if k in ("embers", "fireflies"):
            return _Particle(
                x=rng.uniform(0.0, w),
                y=h + 2.0 if (spawn_at_edge and k == "embers") else rng.uniform(0.0, h),
                vx=rng.uniform(-14.0, 14.0),
                vy=-rng.uniform(12.0, 32.0) if k == "embers" else rng.uniform(-10.0, 10.0),
                size=rng.uniform(1.6, 3.4),
                alpha=rng.uniform(0.4, 0.9),
                phase=rng.uniform(0.0, math.tau),
                rot=0.0,
                vrot=0.0,
            )
        if k == "rain":
            return _Particle(
                x=rng.uniform(-10.0, w + 10.0),
                y=-rng.uniform(4.0, 12.0) if spawn_at_edge else rng.uniform(0.0, h),
                vx=-28.0,
                vy=rng.uniform(110.0, 175.0),
                size=rng.uniform(5.0, 11.0),
                alpha=rng.uniform(0.28, 0.62),
                phase=0.0,
                rot=0.0,
                vrot=0.0,
            )
        if k == "meteor":
            return _Particle(
                x=rng.uniform(-10.0, w * 0.6) if spawn_at_edge else rng.uniform(0.0, w),
                y=-6.0 if spawn_at_edge else rng.uniform(0.0, h),
                vx=rng.uniform(85.0, 140.0),
                vy=rng.uniform(45.0, 85.0),
                size=rng.uniform(7.0, 14.0),
                alpha=rng.uniform(0.45, 0.85),
                phase=0.0,
                rot=0.0,
                vrot=0.0,
            )
        if k == "waterfall":
            return _Particle(
                x=rng.uniform(w * 0.04, w * 0.96),
                y=-6.0 if spawn_at_edge else rng.uniform(0.0, h),
                vx=rng.uniform(-3.0, 3.0),
                vy=rng.uniform(85.0, 145.0),
                size=rng.uniform(6.0, 14.0),
                alpha=rng.uniform(0.24, 0.55),
                phase=rng.uniform(0.0, math.tau),
                rot=0.0,
                vrot=0.0,
            )
        if k in ("sakura", "foliage", "petals_gold", "dandelion"):
            return _Particle(
                x=-6.0 if spawn_at_edge else rng.uniform(0.0, w),
                y=rng.uniform(-4.0, h * 0.5) if spawn_at_edge else rng.uniform(0.0, h),
                vx=rng.uniform(14.0, 32.0),
                vy=rng.uniform(7.0, 22.0) if k != "dandelion" else rng.uniform(-6.0, 8.0),
                size=rng.uniform(3.0, 5.5),
                alpha=rng.uniform(0.42, 0.78),
                phase=rng.uniform(0.0, math.tau),
                rot=rng.uniform(0.0, math.tau),
                vrot=rng.uniform(-2.5, 2.5),
            )
        if k in ("snow", "frost_crystals", "ash"):
            return _Particle(
                x=rng.uniform(0.0, w),
                y=-4.0 if spawn_at_edge else rng.uniform(0.0, h),
                vx=rng.uniform(-10.0, 10.0),
                vy=rng.uniform(10.0, 26.0),
                size=rng.uniform(1.8, 4.2 if k == "frost_crystals" else 3.2),
                alpha=rng.uniform(0.38, 0.80),
                phase=rng.uniform(0.0, math.tau),
                rot=rng.uniform(0.0, math.tau),
                vrot=rng.uniform(-1.2, 1.2),
            )
        if k in ("bubbles", "smoke"):
            return _Particle(
                x=rng.uniform(0.0, w),
                y=h + 4.0 if spawn_at_edge else rng.uniform(0.0, h),
                vx=rng.uniform(-6.0, 6.0),
                vy=-rng.uniform(10.0, 26.0),
                size=rng.uniform(2.5, 8.5 if k == "smoke" else 5.5),
                alpha=rng.uniform(0.24, 0.62),
                phase=rng.uniform(0.0, math.tau),
                rot=0.0,
                vrot=0.0,
            )
        if k == "sandstorm":
            return _Particle(
                x=-8.0 if spawn_at_edge else rng.uniform(0.0, w),
                y=rng.uniform(0.0, h),
                vx=rng.uniform(75.0, 145.0),
                vy=rng.uniform(-6.0, 8.0),
                size=rng.uniform(3.0, 8.0),
                alpha=rng.uniform(0.25, 0.58),
                phase=rng.uniform(0.0, math.tau),
                rot=0.0,
                vrot=0.0,
            )
        if k == "matrix":
            return _Particle(
                x=rng.uniform(4.0, w - 4.0),
                y=-4.0 if spawn_at_edge else rng.uniform(0.0, h),
                vx=0.0,
                vy=rng.uniform(28.0, 62.0),
                size=rng.uniform(7.5, 10.0),
                alpha=rng.uniform(0.35, 0.82),
                phase=rng.uniform(0.0, math.tau),
                rot=0.0,
                vrot=0.0,
                glyph=rng.choice(glyphs),
            )
        if k in ("starfield", "glitter"):
            return _Particle(
                x=rng.uniform(0.0, w),
                y=rng.uniform(0.0, h),
                vx=rng.uniform(-4.0, -1.0) if k == "starfield" else 0.0,
                vy=0.0,
                size=rng.uniform(1.2, 3.2 if k == "glitter" else 2.4),
                alpha=rng.uniform(0.30, 0.90),
                phase=rng.uniform(0.0, math.tau),
                rot=0.0,
                vrot=0.0,
            )
        if k in ("ripples", "sonar"):
            life = rng.uniform(1.2, 2.2)
            return _Particle(
                x=w * 0.5 if k == "sonar" else rng.uniform(w * 0.1, w * 0.9),
                y=h * 0.5 if k == "sonar" else rng.uniform(h * 0.2, h * 0.85),
                vx=0.0,
                vy=0.0,
                size=rng.uniform(2.0, 5.0),
                alpha=0.58,
                phase=0.0,
                rot=0.0,
                vrot=0.0,
                life=rng.uniform(0.1, life),
                max_life=life,
            )
        if k in ("explosion", "fireworks"):
            life = rng.uniform(0.6, 1.3)
            ang = rng.uniform(0.0, math.tau)
            spd = rng.uniform(18.0, 58.0)
            return _Particle(
                x=rng.uniform(w * 0.15, w * 0.85),
                y=rng.uniform(h * 0.2, h * 0.8),
                vx=math.cos(ang) * spd,
                vy=math.sin(ang) * spd,
                size=rng.uniform(1.8, 3.6),
                alpha=0.82,
                phase=0.0,
                rot=0.0,
                vrot=0.0,
                life=rng.uniform(0.1, life),
                max_life=life,
            )
        return _Particle(
            x=rng.uniform(0.0, w),
            y=rng.uniform(0.0, h),
            vx=rng.uniform(-12.0, 12.0),
            vy=rng.uniform(-10.0, 10.0),
            size=rng.uniform(3.0, 8.5 if k in ("bokeh", "plasma") else 4.5),
            alpha=rng.uniform(0.22, 0.58),
            phase=rng.uniform(0.0, math.tau),
            rot=rng.uniform(0.0, math.tau),
            vrot=rng.uniform(-2.0, 2.0),
        )

    def _spawn_lightning_arc(self) -> None:
        w = max(40.0, float(self.width()))
        h = max(20.0, float(self.height()))
        x = self._rng.uniform(w * 0.12, w * 0.88)
        y = 0.0
        pts = [QPointF(x, y)]
        steps = 5
        for i in range(1, steps + 1):
            x += self._rng.uniform(-16.0, 16.0)
            y = (h / steps) * i
            pts.append(QPointF(max(2.0, min(w - 2.0, x)), y))
        self._arc_points = [pts]

    def _step(self) -> None:
        dt = 0.033
        self._time += dt
        self._click_flash = max(0.0, self._click_flash - dt * 2.4)
        if self._wave_progress < 1.0:
            self._wave_progress = min(1.0, self._wave_progress + dt * 1.45)
        w = max(40.0, float(self.width()))
        h = max(20.0, float(self.height()))
        k = self._effect_kind

        if k == "lightning" and self._rng.random() < 0.04:
            self._spawn_lightning_arc()
            self._click_flash = max(self._click_flash, 0.55)
        elif k != "lightning" and self._arc_points:
            self._arc_points.clear()

        kept: list[_Particle] = []
        for p in self._particles:
            if p.burst or k in ("explosion", "fireworks", "ripples", "sonar"):
                p.life -= dt
                if p.life <= 0.0:
                    if p.burst:
                        continue
                    kept.append(self._make_ambient_particle(w, h, spawn_at_edge=True))
                    continue

            sway = math.sin(self._time * 2.6 + p.phase)
            speed_boost = 1.0 + (0.85 if self._combo_fever else 0.45) * self._combo_heat
            if k in ("sakura", "foliage", "petals_gold", "snow", "frost_crystals", "bubbles", "dandelion"):
                p.x += (p.vx + sway * 11.0) * speed_boost * dt
            else:
                p.x += p.vx * speed_boost * dt
            p.y += p.vy * speed_boost * dt
            p.rot += p.vrot * dt

            if not p.burst and k not in ("explosion", "fireworks", "ripples", "sonar"):
                if p.x < -14.0:
                    p.x = w + 10.0
                elif p.x > w + 14.0:
                    p.x = -10.0
                if p.y < -14.0:
                    p.y = h + 8.0
                    p.x = self._rng.uniform(0.0, w)
                elif p.y > h + 14.0:
                    p.y = -8.0
                    p.x = self._rng.uniform(0.0, w)
            kept.append(p)

        self._particles = kept
        while len(self._particles) < self._target_count():
            self._particles.append(self._make_ambient_particle(w, h, spawn_at_edge=True))

        self._step_chibis(dt, w)
        self.update()

    def _tinted(self, base: QColor, alpha_float: float) -> QColor:
        c = QColor(base)
        c.setAlphaF(max(0.0, min(1.0, alpha_float)))
        return c

    def _draw_varied_border(self, painter: QPainter, w: float, h: float) -> None:
        """Render one of 12 theme-matched border styles around the card."""
        b = self._border_kind
        r = float(self._corner_radius)
        rect = QRectF(0.75, 0.75, w - 1.5, h - 1.5)
        inner_rect = QRectF(3.0, 3.0, w - 6.0, h - 6.0)
        pulse = 0.55 + 0.45 * math.sin(self._time * 3.0)
        flash = self._click_flash * 0.35

        if b == "glow_neon":
            glow_pen = QPen(self._tinted(self._accent, 0.28 + flash), 3.2)
            painter.setPen(glow_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
            core_pen = QPen(self._tinted(self._secondary, 0.90), 1.2)
            painter.setPen(core_pen)
            painter.drawRoundedRect(rect, r, r)
        elif b == "ember_edge":
            col = QColor("#F97316")
            painter.setPen(QPen(self._tinted(col, 0.32 + 0.35 * pulse + flash), 2.4))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
            painter.setPen(QPen(self._tinted(self._accent, 0.85), 1.0))
            painter.drawRoundedRect(rect, r, r)
        elif b == "animated_flow":
            conical = QConicalGradient(QPointF(w * 0.5, h * 0.5), (self._time * 65.0) % 360.0)
            conical.setColorAt(0.0, self._tinted(self._accent, 0.95))
            conical.setColorAt(0.35, self._tinted(self._secondary, 0.75))
            conical.setColorAt(0.7, self._tinted(self._border_color, 0.55))
            conical.setColorAt(1.0, self._tinted(self._accent, 0.95))
            painter.setPen(QPen(conical, 1.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
        elif b == "gradient_sunset":
            grad = QLinearGradient(0, 0, w, h)
            grad.setColorAt(0.0, self._tinted(self._accent, 0.90))
            grad.setColorAt(0.5, self._tinted(QColor("#F97316"), 0.80))
            grad.setColorAt(1.0, self._tinted(self._secondary, 0.90))
            painter.setPen(QPen(grad, 1.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
        elif b == "dashed_tech":
            pen = QPen(self._tinted(self._accent, 0.82), 1.4, Qt.PenStyle.DashLine)
            pen.setDashPattern([6, 3])
            pen.setDashOffset(-self._time * 8.0)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
        elif b == "dotted_soft":
            pen = QPen(self._tinted(self._accent, 0.72), 1.6, Qt.PenStyle.DotLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
        elif b == "double_frame":
            painter.setPen(QPen(self._tinted(self._border_color, 0.88), 1.1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
            painter.setPen(QPen(self._tinted(self._accent, 0.45), 0.9))
            painter.drawRoundedRect(inner_rect, max(3.0, r - 2.0), max(3.0, r - 2.0))
        elif b == "frost_edge":
            painter.setPen(QPen(self._tinted(QColor("#FFFFFF"), 0.75 if self._is_dark else 0.95), 2.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
            painter.setPen(QPen(self._tinted(self._accent, 0.55), 1.0))
            painter.drawRoundedRect(rect, r, r)
        elif b == "corner_brackets":
            painter.setPen(QPen(self._tinted(self._border_color, 0.65), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
            arm = min(10.0, h * 0.28)
            painter.setPen(QPen(self._tinted(self._accent, 0.92), 2.0))
            # Top-left, top-right, bottom-left, bottom-right brackets
            painter.drawLine(QPointF(2, 2 + arm), QPointF(2, 2))
            painter.drawLine(QPointF(2, 2), QPointF(2 + arm, 2))
            painter.drawLine(QPointF(w - 2 - arm, 2), QPointF(w - 2, 2))
            painter.drawLine(QPointF(w - 2, 2), QPointF(w - 2, 2 + arm))
            painter.drawLine(QPointF(2, h - 2 - arm), QPointF(2, h - 2))
            painter.drawLine(QPointF(2, h - 2), QPointF(2 + arm, h - 2))
            painter.drawLine(QPointF(w - 2 - arm, h - 2), QPointF(w - 2, h - 2))
            painter.drawLine(QPointF(w - 2, h - 2), QPointF(w - 2, h - 2 - arm))
        elif b == "floral_tint":
            painter.setPen(QPen(self._tinted(self._accent, 0.45), 2.2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)
        elif b == "chiseled_stone":
            painter.setPen(QPen(self._tinted(QColor("#FFFFFF"), 0.55 if not self._is_dark else 0.25), 1.2))
            painter.drawLine(QPointF(r, 1.0), QPointF(w - r, 1.0))
            painter.setPen(QPen(self._tinted(self._border_color, 0.95), 1.4))
            painter.drawRoundedRect(rect, r, r)
        else:
            painter.setPen(QPen(self._border_color, 1.1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, r, r)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        w = float(self.width())
        h = float(self.height())
        if w <= 2 or h <= 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        clip_path = QPainterPath()
        clip_path.addRoundedRect(
            QRectF(0.5, 0.5, w - 1.0, h - 1.0),
            self._corner_radius,
            self._corner_radius,
        )
        painter.setClipPath(clip_path)

        k = self._effect_kind
        prog_boost = 0.72 + 0.45 * self._stage_progress + 0.55 * self._combo_heat
        scale = (0.85 if not self._is_dark else 1.0) * prog_boost

        # Progressive luminous aura for higher themes and active combo heat
        if self._stage_progress > 0.15 or self._combo_heat > 0.12:
            aura_alpha = min(
                0.42 if self._combo_fever else 0.30,
                0.04 + 0.18 * self._stage_progress + 0.20 * self._combo_heat,
            )
            aura = QRadialGradient(w * 0.5, h * 0.5, max(w, h) * 0.65)
            core_col = QColor("#F59E0B") if self._combo_fever else self._accent
            edge_col = QColor("#EF4444") if self._combo_fever else self._secondary
            aura.setColorAt(0.0, self._tinted(core_col, aura_alpha * 0.48))
            aura.setColorAt(0.75, self._tinted(edge_col, aura_alpha * 0.32))
            aura.setColorAt(1.0, self._tinted(core_col, aura_alpha))
            painter.fillRect(self.rect(), aura)

        # Background ambient washes
        if k == "sunset":
            grad = QLinearGradient(0, 0, w, h)
            grad.setColorAt(0.0, self._tinted(self._accent, 0.03))
            grad.setColorAt(0.65, self._tinted(self._accent, 0.15 * scale))
            grad.setColorAt(1.0, self._tinted(QColor("#F97316"), 0.24 * scale))
            painter.fillRect(self.rect(), grad)
        elif k in ("aurora", "nebula"):
            for band in range(2):
                wave_y = h * (0.35 + band * 0.28) + math.sin(self._time * 1.3 + band) * (h * 0.12)
                rg = QRadialGradient(
                    w * (0.35 + band * 0.35) + math.cos(self._time * 0.7 + band) * 28.0,
                    wave_y,
                    w * 0.45,
                )
                col = self._accent if band == 0 else self._secondary
                rg.setColorAt(0.0, self._tinted(col, 0.24 * scale))
                rg.setColorAt(1.0, self._tinted(col, 0.0))
                painter.fillRect(self.rect(), rg)
        elif k in ("fire", "lava"):
            grad = QLinearGradient(0, h, 0, 0)
            grad.setColorAt(0.0, self._tinted(QColor("#F97316" if k == "fire" else "#EF4444"), 0.26 * scale))
            grad.setColorAt(0.6, self._tinted(self._accent, 0.09 * scale))
            grad.setColorAt(1.0, self._tinted(self._accent, 0.0))
            painter.fillRect(self.rect(), grad)
        elif k == "waterfall":
            grad = QLinearGradient(0, h, 0, h * 0.65)
            grad.setColorAt(0.0, self._tinted(self._accent, 0.18 * scale))
            grad.setColorAt(1.0, self._tinted(self._accent, 0.0))
            painter.fillRect(self.rect(), grad)
        elif k == "waves":
            path = QPainterPath()
            base_y = h * 0.68
            path.moveTo(0, h)
            path.lineTo(0, base_y)
            steps = 16
            for i in range(steps + 1):
                wx = (w / steps) * i
                wy = base_y + math.sin(self._time * 2.4 + i * 0.6) * (h * 0.10)
                path.lineTo(wx, wy)
            path.lineTo(w, h)
            path.closeSubpath()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._tinted(self._accent, 0.18 * scale))
            painter.drawPath(path)
        elif k == "prism_rays":
            sweep = ((self._time * 40.0) % (w + 60.0)) - 30.0
            grad = QLinearGradient(sweep - 24.0, 0, sweep + 24.0, h)
            grad.setColorAt(0.0, self._tinted(self._accent, 0.0))
            grad.setColorAt(0.5, self._tinted(self._accent, 0.18 * scale))
            grad.setColorAt(1.0, self._tinted(self._secondary, 0.0))
            painter.fillRect(self.rect(), grad)
        elif k == "scanlines":
            painter.setPen(QPen(self._tinted(self._accent, 0.10 * scale), 1.0))
            for sy in range(2, int(h), 4):
                painter.drawLine(QPointF(0, sy), QPointF(w, sy))
            beam_y = (self._time * 28.0) % h
            painter.setPen(QPen(self._tinted(self._accent, 0.35 * scale), 2.0))
            painter.drawLine(QPointF(0, beam_y), QPointF(w, beam_y))
        elif k == "laser":
            sweep_x = ((self._time * 95.0) % (w + 40.0)) - 20.0
            painter.setPen(QPen(self._tinted(self._accent, 0.42 * scale), 1.6))
            painter.drawLine(QPointF(sweep_x, 0), QPointF(sweep_x - 16.0, h))
        elif k == "honeycomb":
            painter.setPen(QPen(self._tinted(self._accent, 0.15 * scale), 1.0))
            step = 14.0
            for hx in range(6, int(w), 16):
                for hy in range(6, int(h), 12):
                    painter.drawEllipse(QPointF(hx + ((hy // 12) % 2) * 8, hy), step * 0.28, step * 0.28)

        self._draw_chibis(painter)

        # Render individual particles
        for p in self._particles:
            life_fade = (p.life / p.max_life) if (p.burst or k in ("explosion", "fireworks", "ripples", "sonar")) else 1.0
            a = p.alpha * life_fade * scale * (0.45 if self._paused else 1.0)

            if k == "rain":
                painter.setPen(QPen(self._tinted(self._accent, a), 1.15))
                painter.drawLine(QPointF(p.x, p.y), QPointF(p.x - p.size * 0.25, p.y + p.size))
            elif k == "meteor":
                painter.setPen(QPen(self._tinted(self._accent, a), 1.5))
                painter.drawLine(QPointF(p.x, p.y), QPointF(p.x - p.size, p.y - p.size * 0.55))
            elif k == "waterfall":
                painter.setPen(QPen(self._tinted(self._accent, a), 1.5))
                painter.drawLine(QPointF(p.x, p.y), QPointF(p.x, p.y + p.size))
                if p.y + p.size > h - 5.0:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(self._tinted(QColor("#FFFFFF"), a * 0.55))
                    painter.drawEllipse(QPointF(p.x, h - 2.0), 2.5, 1.5)
            elif k == "sandstorm":
                painter.setPen(QPen(self._tinted(self._accent, a), 1.2))
                painter.drawLine(QPointF(p.x, p.y), QPointF(p.x + p.size, p.y + 1.0))
            elif k in ("fire", "lava"):
                col = QColor("#FB923C" if k == "fire" else "#F87171") if p.y > h * 0.5 else self._accent
                rg = QRadialGradient(p.x, p.y, p.size)
                rg.setColorAt(0.0, self._tinted(col, a * 0.85))
                rg.setColorAt(1.0, self._tinted(col, 0.0))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(rg)
                painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size * 1.35)
            elif k in ("sakura", "foliage", "petals_gold"):
                painter.save()
                painter.translate(p.x, p.y)
                painter.rotate(math.degrees(p.rot))
                painter.setPen(Qt.PenStyle.NoPen)
                col = (
                    QColor("#F472B6")
                    if k == "sakura"
                    else (QColor("#F59E0B") if k == "petals_gold" else self._accent)
                )
                painter.setBrush(self._tinted(col, a * 0.78))
                painter.drawEllipse(QRectF(-p.size, -p.size * 0.45, p.size * 2.0, p.size * 0.9))
                painter.restore()
            elif k == "dandelion":
                painter.setPen(QPen(self._tinted(self._secondary, a * 0.7), 0.9))
                painter.drawLine(QPointF(p.x, p.y), QPointF(p.x - 2.5, p.y + 3.0))
                painter.setBrush(self._tinted(self._accent, a * 0.65))
                painter.drawEllipse(QPointF(p.x, p.y), 1.3, 1.3)
            elif k == "frost_crystals":
                painter.save()
                painter.translate(p.x, p.y)
                painter.rotate(math.degrees(p.rot))
                painter.setPen(QPen(self._tinted(self._accent, a * 0.75), 1.0))
                for arm in range(3):
                    ang = arm * (math.pi / 3.0)
                    dx = math.cos(ang) * p.size
                    dy = math.sin(ang) * p.size
                    painter.drawLine(QPointF(-dx, -dy), QPointF(dx, dy))
                painter.restore()
            elif k == "bubbles":
                painter.setPen(QPen(self._tinted(self._accent, a * 0.85), 1.0))
                painter.setBrush(self._tinted(self._accent, a * 0.14))
                painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size)
            elif k in ("ripples", "sonar"):
                progress = 1.0 - (p.life / p.max_life)
                radius = p.size + progress * min(w * 0.28, 42.0)
                painter.setPen(QPen(self._tinted(self._accent, a * 0.75), 1.15))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(QPointF(p.x, p.y), radius, radius * (1.0 if k == "sonar" else 0.65))
            elif k == "matrix":
                painter.setPen(self._tinted(self._accent, a))
                font = painter.font()
                font.setFamily("Consolas")
                font.setPixelSize(int(p.size))
                painter.setFont(font)
                painter.drawText(QPointF(p.x, p.y), p.glyph)
            elif k in ("starfield", "fireflies"):
                twinkle = 0.45 + 0.55 * math.sin(self._time * 3.2 + p.phase)
                painter.setPen(Qt.PenStyle.NoPen)
                col = QColor("#A3E635") if k == "fireflies" else self._secondary
                painter.setBrush(self._tinted(col, a * twinkle))
                painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size)
            elif k == "glitter":
                twinkle = 0.35 + 0.65 * abs(math.sin(self._time * 4.0 + p.phase))
                painter.setPen(QPen(self._tinted(self._accent, a * twinkle), 1.1))
                painter.drawLine(QPointF(p.x - p.size, p.y), QPointF(p.x + p.size, p.y))
                painter.drawLine(QPointF(p.x, p.y - p.size), QPointF(p.x, p.y + p.size))
            elif k in ("bokeh", "plasma", "smoke"):
                painter.setPen(Qt.PenStyle.NoPen)
                col = self._secondary if k == "smoke" else self._accent
                painter.setBrush(self._tinted(col, a * 0.30))
                painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size)
            elif k in ("confetti", "fireworks"):
                painter.save()
                painter.translate(p.x, p.y)
                painter.rotate(math.degrees(p.rot))
                painter.setPen(Qt.PenStyle.NoPen)
                col = QColor("#FACC15") if (k == "fireworks" and int(p.phase * 10) % 2 == 0) else self._accent
                painter.setBrush(self._tinted(col, a * 0.80))
                painter.drawRect(QRectF(-p.size * 0.5, -p.size * 0.5, p.size, p.size * 0.7))
                painter.restore()
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                col = QColor("#FFFFFF") if k == "snow" and self._is_dark else self._accent
                painter.setBrush(self._tinted(col, a * 0.85))
                painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size)

        if k in ("lightning", "laser") and self._arc_points and self._click_flash > 0.05:
            painter.setPen(QPen(self._tinted(self._accent, self._click_flash * 0.85), 1.4))
            for pts in self._arc_points:
                for i in range(len(pts) - 1):
                    painter.drawLine(pts[i], pts[i + 1])

        if self._wave_progress < 1.0:
            wp = self._wave_progress
            cx = -w * 0.25 + wp * (w * 1.55)
            band_w = max(44.0, w * 0.42)
            fade = math.sin(wp * math.pi) * 0.42
            wave_grad = QLinearGradient(cx - band_w, 0, cx + band_w, h)
            wave_grad.setColorAt(0.0, self._tinted(self._wave_from, 0.0))
            wave_grad.setColorAt(0.35, self._tinted(self._wave_from, fade * 0.75))
            wave_grad.setColorAt(0.55, self._tinted(QColor("#FFFFFF"), fade * 0.65))
            wave_grad.setColorAt(0.75, self._tinted(self._wave_to, fade))
            wave_grad.setColorAt(1.0, self._tinted(self._wave_to, 0.0))
            painter.fillRect(self.rect(), wave_grad)

        painter.setClipping(False)
        self._draw_varied_border(painter, w, h)
        if self._combo_heat > 0.25:
            pulse = 0.6 + 0.4 * math.sin(self._time * (9.0 if self._combo_fever else 4.5))
            glow_col = QColor("#F97316" if self._combo_fever else self._accent)
            glow_alpha = min(0.85, (0.18 + 0.55 * self._combo_heat) * pulse)
            painter.setPen(QPen(self._tinted(glow_col, glow_alpha), 2.6 if self._combo_fever else 1.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(
                QRectF(1.0, 1.0, w - 2.0, h - 2.0),
                float(self._corner_radius),
                float(self._corner_radius),
            )


class EffectCard(QFrame):
    """QFrame with an embedded EffectCanvas pinned behind child widgets."""

    def __init__(self, corner_radius: int = 9, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.effect_canvas = EffectCanvas(corner_radius=corner_radius, parent=self)
        self.effect_canvas.lower()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self.effect_canvas.setGeometry(self.rect())
        self.effect_canvas.lower()
