"""Achievements catalog and unlock evaluation for Click Tracker."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .storage import AppState


@dataclass(frozen=True)
class AchievementDef:
    """Definition of a single unlockable milestone achievement."""

    id: str
    icon: str
    kind: str
    target: int
    title_ru: str
    title_en: str
    title_ja: str
    desc_ru: str
    desc_en: str
    desc_ja: str

    def localized_title(self, lang: str) -> str:
        if lang == "en":
            return self.title_en
        if lang == "ja":
            return self.title_ja
        return self.title_ru

    def localized_desc(self, lang: str) -> str:
        if lang == "en":
            return self.desc_en
        if lang == "ja":
            return self.desc_ja
        return self.desc_ru


ACHIEVEMENTS: tuple[AchievementDef, ...] = (
    AchievementDef(
        id="first_click",
        icon="✨",
        kind="total",
        target=1,
        title_ru="Первый шаг",
        title_en="First Spark",
        title_ja="はじめの一歩",
        desc_ru="Сделать первый клик",
        desc_en="Make your very first click",
        desc_ja="最初のクリックをする",
    ),
    AchievementDef(
        id="clicks_100",
        icon="⚡",
        kind="total",
        target=100,
        title_ru="Разминка",
        title_en="Warm Up",
        title_ja="ウォーミングアップ",
        desc_ru="Набрать 100 кликов за всё время",
        desc_en="Reach 100 all-time clicks",
        desc_ja="累計100クリックに到達",
    ),
    AchievementDef(
        id="clicks_1k",
        icon="🔥",
        kind="total",
        target=1_000,
        title_ru="Первая тысяча",
        title_en="First Thousand",
        title_ja="千本ノック",
        desc_ru="Набрать 1 000 кликов за всё время",
        desc_en="Reach 1,000 all-time clicks",
        desc_ja="累計1,000クリックに到達",
    ),
    AchievementDef(
        id="clicks_10k",
        icon="💎",
        kind="total",
        target=10_000,
        title_ru="Десять тысяч",
        title_en="Ten Thousand",
        title_ja="一万回の軌跡",
        desc_ru="Набрать 10 000 кликов за всё время",
        desc_en="Reach 10,000 all-time clicks",
        desc_ja="累計10,000クリックに到達",
    ),
    AchievementDef(
        id="clicks_50k",
        icon="🌌",
        kind="total",
        target=50_000,
        title_ru="Мастер клика",
        title_en="Click Master",
        title_ja="クリックマスター",
        desc_ru="Набрать 50 000 кликов за всё время",
        desc_en="Reach 50,000 all-time clicks",
        desc_ja="累計50,000クリックに到達",
    ),
    AchievementDef(
        id="clicks_100k",
        icon="👑",
        kind="total",
        target=100_000,
        title_ru="Легенда панели задач",
        title_en="Taskbar Legend",
        title_ja="タスクバーの伝説",
        desc_ru="Набрать 100 000 кликов за всё время",
        desc_en="Reach 100,000 all-time clicks",
        desc_ja="累計100,000クリックに到達",
    ),
    AchievementDef(
        id="session_500",
        icon="🎯",
        kind="session",
        target=500,
        title_ru="Серия без остановки",
        title_en="Nonstop Session",
        title_ja="連続セッション",
        desc_ru="Сделать 500 кликов за одну сессию",
        desc_en="Reach 500 clicks in a single session",
        desc_ja="1セッションで500クリック達成",
    ),
    AchievementDef(
        id="today_2500",
        icon="📅",
        kind="today",
        target=2_500,
        title_ru="Продуктивный день",
        title_en="Productive Day",
        title_ja="実りある一日",
        desc_ru="Сделать 2 500 кликов за один день",
        desc_en="Reach 2,500 clicks in a single day",
        desc_ja="1日で2,500クリック達成",
    ),
    AchievementDef(
        id="speed_120",
        icon="🚀",
        kind="rate",
        target=120,
        title_ru="Турбо-режим",
        title_en="Turbo Pace",
        title_ja="ターボペース",
        desc_ru="Достичь темпа 120 кл/мин",
        desc_en="Reach a pace of 120 clicks/min",
        desc_ja="毎分120クリックのペースに到達",
    ),
    AchievementDef(
        id="speed_300",
        icon="☄️",
        kind="rate",
        target=300,
        title_ru="Молниеносные пальцы",
        title_en="Lightning Fingers",
        title_ja="電光石火",
        desc_ru="Достичь темпа 300 кл/мин",
        desc_en="Reach a pace of 300 clicks/min",
        desc_ja="毎分300クリックのペースに到達",
    ),
    AchievementDef(
        id="right_500",
        icon="🖱️",
        kind="right",
        target=500,
        title_ru="Ценитель ПКМ",
        title_en="Right-Click Tactician",
        title_ja="右クリックの達人",
        desc_ru="Нажать правую кнопку мыши 500 раз",
        desc_en="Press right mouse button 500 times",
        desc_ja="右クリックを500回達成",
    ),
    AchievementDef(
        id="middle_50",
        icon="🎡",
        kind="middle",
        target=50,
        title_ru="Сила колёсика",
        title_en="Wheel Power",
        title_ja="ホイールの使い手",
        desc_ru="Нажать среднюю кнопку мыши 50 раз",
        desc_en="Press middle mouse button 50 times",
        desc_ja="中クリックを50回達成",
    ),
    AchievementDef(
        id="stage_100",
        icon="🌈",
        kind="stage",
        target=100,
        title_ru="Сотня миров",
        title_en="Century of Themes",
        title_ja="百花繚乱",
        desc_ru="Открыть 100-ю тему оформления",
        desc_en="Unlock Theme #100",
        desc_ja="テーマ100番を解放",
    ),
    AchievementDef(
        id="stage_500",
        icon="🏆",
        kind="stage",
        target=500,
        title_ru="Повелитель 500 тем",
        title_en="Master of 500 Themes",
        title_ja="500テーマ制覇",
        desc_ru="Открыть финальную 500-ю тему",
        desc_en="Unlock the final Theme #500",
        desc_ja="最終テーマ500番を解放",
    ),
)

ACHIEVEMENT_BY_ID: dict[str, AchievementDef] = {a.id: a for a in ACHIEVEMENTS}


def achievement_progress(
    ach: AchievementDef,
    state: AppState,
    session_clicks: int,
    stage_idx: int,
) -> int:
    """Return current progress value toward an achievement target."""
    if ach.kind == "total":
        return state.total_clicks
    if ach.kind == "today":
        return max(state.today_clicks, state.best_today_clicks)
    if ach.kind == "session":
        return max(session_clicks, state.best_session_clicks)
    if ach.kind == "rate":
        return state.max_cpm
    if ach.kind == "right":
        return state.buttons.right
    if ach.kind == "middle":
        return state.buttons.middle
    if ach.kind == "stage":
        return max(stage_idx + 1, state.max_stage_reached + 1)
    return 0


def evaluate_achievements(
    state: AppState,
    *,
    session_clicks: int,
    current_cpm: int,
    stage_idx: int,
    unlock_date: str | None = None,
) -> list[AchievementDef]:
    """Update peak stats & return any newly unlocked achievements."""
    state.max_cpm = max(state.max_cpm, int(current_cpm))
    state.best_today_clicks = max(state.best_today_clicks, state.today_clicks)
    state.best_session_clicks = max(state.best_session_clicks, int(session_clicks))
    state.max_stage_reached = max(state.max_stage_reached, int(stage_idx))

    day_str = unlock_date or date.today().isoformat()
    newly_unlocked: list[AchievementDef] = []
    for ach in ACHIEVEMENTS:
        if ach.id in state.unlocked_achievements:
            continue
        if achievement_progress(ach, state, session_clicks, stage_idx) >= ach.target:
            state.unlocked_achievements[ach.id] = day_str
            newly_unlocked.append(ach)
    return newly_unlocked
