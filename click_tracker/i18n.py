"""Russian, English, and Japanese localization strings for Click Tracker."""

from __future__ import annotations

from .storage import VALID_LANGUAGES, LanguageCode, StageSource

_TRANSLATIONS: dict[str, dict[LanguageCode, str]] = {
    "app_title": {
        "ru": "Счётчик кликов",
        "en": "Click Counter",
        "ja": "クリックカウンター",
    },
    "details_title": {
        "ru": "Счётчик кликов — Подробности",
        "en": "Click Counter — Details",
        "ja": "クリックカウンター — しょうさい",
    },
    "settings_title": {
        "ru": "Настройки виджета",
        "en": "Widget Settings",
        "ja": "ウィジェットのせってい",
    },
    "source_session": {
        "ru": "Текущая сессия",
        "en": "Current session",
        "ja": "このセッション",
    },
    "source_today": {"ru": "За сегодня", "en": "Today", "ja": "きょうの合計"},
    "source_total": {
        "ru": "Всего за всё время",
        "en": "All-time total",
        "ja": "トータル合計",
    },
    "short_session": {"ru": "сессия", "en": "session", "ja": "今回"},
    "short_today": {"ru": "сегодня", "en": "today", "ja": "きょう"},
    "short_total": {"ru": "всего", "en": "total", "ja": "トータル"},
    "card_session": {"ru": "Сессия", "en": "Session", "ja": "セッション"},
    "card_today": {"ru": "Сегодня", "en": "Today", "ja": "きょう"},
    "card_total": {"ru": "Всего", "en": "Total", "ja": "トータル"},
    "hero_session": {
        "ru": "Клики за текущую сессию",
        "en": "Clicks this session",
        "ja": "このセッションのクリック数",
    },
    "hero_today": {
        "ru": "Клики за сегодня",
        "en": "Clicks today",
        "ja": "きょうのクリック数",
    },
    "hero_total": {
        "ru": "Всего кликов за всё время",
        "en": "All-time clicks",
        "ja": "これまでのトータル",
    },
    "theme_badge": {
        "ru": "Тема {idx}/{total} • {name}",
        "en": "Theme {idx}/{total} • {name}",
        "ja": "テーマ {idx}/{total} • {name}",
    },
    "status_tracking": {
        "ru": "● Отслеживание",
        "en": "● Tracking",
        "ja": "● カウント中",
    },
    "status_paused": {
        "ru": "❚❚ На паузе",
        "en": "❚❚ Paused",
        "ja": "❚❚ いちじ停止",
    },
    "btn_pause": {"ru": "Пауза", "en": "Pause", "ja": "いちじ停止"},
    "btn_resume": {"ru": "Продолжить", "en": "Resume", "ja": "さいかい"},
    "btn_reset_session": {
        "ru": "Сброс сессии",
        "en": "Reset session",
        "ja": "セッションをリセット",
    },
    "btn_settings": {
        "ru": "Настройки и пороги",
        "en": "Settings & thresholds",
        "ja": "せってい・しきい値",
    },
    "next_theme_details": {
        "ru": "До «{name}»: ещё {remaining} ({current} / {target})",
        "en": "Until «{name}»: {remaining} left ({current} / {target})",
        "ja": "つぎ「{name}」まで あと {remaining} ({current} / {target})",
    },
    "max_theme_details": {
        "ru": "Финальное оформление (от {floor} кликов)",
        "en": "Final theme reached (from {floor} clicks)",
        "ja": "さいしゅうテーマにとうたつ（{floor}〜）",
    },
    "widget_next": {
        "ru": "ещё {remaining}",
        "en": "{remaining} left",
        "ja": "あと {remaining}",
    },
    "widget_max": {"ru": "макс. тема", "en": "max theme", "ja": "さいだいテーマ"},
    "cpm_unit": {
        "ru": "{cpm} кл/мин",
        "en": "{cpm} cpm",
        "ja": "{cpm} 回/分",
    },
    "lmb": {"ru": "ЛКМ", "en": "LMB", "ja": "左クリック"},
    "rmb": {"ru": "ПКМ", "en": "RMB", "ja": "右クリック"},
    "mmb": {"ru": "СКМ", "en": "MMB", "ja": "中クリック"},
    "other_btn": {"ru": "Доп.", "en": "Other", "ja": "そのほか"},
    "group_tooltip": {
        "ru": "Темы {start}–{end}: от {min_t} до {max_t}",
        "en": "Themes {start}–{end}: from {min_t} to {max_t}",
        "ja": "テーマ {start}–{end}: {min_t}〜{max_t}",
    },
    "menu_details": {
        "ru": "Подробная статистика",
        "en": "Detailed statistics",
        "ja": "くわしい統計をひらく",
    },
    "menu_source": {
        "ru": "Источник смены темы",
        "en": "Theme counter source",
        "ja": "テーマ切替のカウント基準",
    },
    "menu_settings": {
        "ru": "Настройки порогов и языка…",
        "en": "Thresholds & language…",
        "ja": "しきい値と言語のせってい…",
    },
    "menu_reset_session": {
        "ru": "Сбросить сессию",
        "en": "Reset session",
        "ja": "セッションをリセット",
    },
    "menu_quit": {"ru": "Выход", "en": "Exit", "ja": "しゅうりょう"},
    "tip_pause": {
        "ru": "Пауза / Продолжить",
        "en": "Pause / Resume",
        "ja": "いちじ停止 / さいかい",
    },
    "tip_expand": {
        "ru": "Подробная статистика и настройки",
        "en": "Details & settings",
        "ja": "くわしい統計とせってい",
    },
    "widget_tooltip": {
        "ru": (
            "Тема {idx}/{total}: {theme} ({effect})\n"
            "Источник: {source} | Темп: {cpm} кл/мин\n"
            "Сессия: {session} | Сегодня: {today} | Всего: {total_clicks}\n"
            "Закреплён на панели задач • Двойной клик: подробности • ПКМ: меню"
        ),
        "en": (
            "Theme {idx}/{total}: {theme} ({effect})\n"
            "Source: {source} | Pace: {cpm} cpm\n"
            "Session: {session} | Today: {today} | Total: {total_clicks}\n"
            "Pinned to taskbar • Double-click: details • Right-click: menu"
        ),
        "ja": (
            "テーマ {idx}/{total}: {theme}（{effect}）\n"
            "基準: {source} | ペース: {cpm} 回/分\n"
            "今回: {session} | きょう: {today} | トータル: {total_clicks}\n"
            "タスクバーこてい • ダブルクリック: しょうさい • 右クリック: メニュー"
        ),
    },
    "effect_caption": {
        "ru": "{desc} • Эффект: {effect} • Рамка: {border}",
        "en": "{desc} • Effect: {effect} • Border: {border}",
        "ja": "{desc} • エフェクト: {effect} • わく: {border}",
    },
    "tray_tooltip": {
        "ru": "Счётчик кликов — Сегодня: {today} | {theme}",
        "en": "Click Counter — Today: {today} | {theme}",
        "ja": "クリックカウンター — きょう: {today} | {theme}",
    },
    "hook_error_tip": {
        "ru": "Ошибка перехвата мыши: {msg}",
        "en": "Mouse hook error: {msg}",
        "ja": "マウスフックのエラー: {msg}",
    },
    "hook_error_msg": {
        "ru": "Не удалось запустить глобальный перехват мыши: {msg}",
        "en": "Failed to start global mouse hook: {msg}",
        "ja": "マウス監視を開始できませんでした: {msg}",
    },
    "lbl_language": {
        "ru": "Язык интерфейса / Language:",
        "en": "Language / 言語:",
        "ja": "ひょうじ言語 / Language:",
    },
    "lbl_fonts_section": {
        "ru": "Шрифты по языкам (системные):",
        "en": "System font per language:",
        "ja": "言語ごとのフォント設定:",
    },
    "lbl_font_ru": {"ru": "RU:", "en": "RU:", "ja": "RU:"},
    "lbl_font_en": {"ru": "EN:", "en": "EN:", "ja": "EN:"},
    "lbl_font_ja": {"ru": "JA:", "en": "JA:", "ja": "JA:"},
    "btn_reset_fonts": {
        "ru": "Шрифты по умолчанию",
        "en": "Default fonts",
        "ja": "フォントしょき値",
    },
    "lbl_anime_bg": {
        "ru": "Аниме-персонажи на фоне",
        "en": "Anime characters in background",
        "ja": "はいけいにアニメキャラをひょうじ",
    },
    "lbl_autostart": {
        "ru": "Запускать вместе с Windows",
        "en": "Launch with Windows",
        "ja": "Windowsとどうじに起動する",
    },
    "lbl_source": {
        "ru": "Считать пороги смены темы по:",
        "en": "Count theme thresholds by:",
        "ja": "テーマ切替のカウント基準:",
    },
    "lbl_offset": {
        "ru": "Отступ справа на панели задач (px):",
        "en": "Taskbar right offset (px):",
        "ja": "タスクバー右はしからの余白 (px):",
    },
    "lbl_thresholds": {
        "ru": "Пороги переключения ({count} тем):",
        "en": "Theme switch thresholds ({count} themes):",
        "ja": "テーマ切替のしきい値（全 {count} テーマ）:",
    },
    "lbl_quick_step": {
        "ru": "Быстрый шаг:",
        "en": "Quick step:",
        "ja": "いっかつステップ:",
    },
    "btn_apply_all": {
        "ru": "Применить ко всем",
        "en": "Apply to all",
        "ja": "すべてにてきよう",
    },
    "col_num": {"ru": "№", "en": "#", "ja": "#"},
    "col_theme": {"ru": "Тема", "en": "Theme", "ja": "テーマ"},
    "col_effect": {"ru": "Эффект", "en": "Effect", "ja": "エフェクト"},
    "col_clicks": {"ru": "Клики", "en": "Clicks", "ja": "クリック"},
    "base_zero": {"ru": "0 (базовая)", "en": "0 (base)", "ja": "0（きほん）"},
    "btn_defaults": {
        "ru": "Пороги по умолчанию",
        "en": "Default thresholds",
        "ja": "しょき値にもどす",
    },
    "btn_reset_all": {
        "ru": "Сбросить всю статистику",
        "en": "Reset all stats",
        "ja": "とうけいをすべてリセット",
    },
    "btn_cancel": {"ru": "Отмена", "en": "Cancel", "ja": "キャンセル"},
    "btn_save": {"ru": "Сохранить", "en": "Save", "ja": "ほぞんする"},
    "confirm_reset_title": {
        "ru": "Сброс статистики",
        "en": "Reset Statistics",
        "ja": "とうけいのリセット",
    },
    "confirm_reset_body": {
        "ru": "Обнулить счётчики за сегодня, за всё время и статистику кнопок?",
        "en": "Reset today's count, all-time total, and mouse button stats?",
        "ja": "きょう・トータルのクリック数とボタン別とうけいをすべてリセットしますか？",
    },
    "btn_achievements": {
        "ru": "Достижения",
        "en": "Achievements",
        "ja": "じっせき",
    },
    "menu_achievements": {
        "ru": "Достижения…",
        "en": "Achievements…",
        "ja": "じっせき…",
    },
    "ach_title": {
        "ru": "Достижения",
        "en": "Achievements",
        "ja": "じっせきいちらん",
    },
    "ach_summary": {
        "ru": "Открыто: {unlocked} из {total} • Пик темпа: {max_cpm} кл/мин",
        "en": "Unlocked: {unlocked} / {total} • Peak pace: {max_cpm} cpm",
        "ja": "かいほう: {unlocked} / {total} • さいこうペース: {max_cpm} 回/分",
    },
    "ach_unlocked": {
        "ru": "Открыто ({date})",
        "en": "Unlocked ({date})",
        "ja": "かいほう ({date})",
    },
    "ach_locked": {
        "ru": "{current} / {target}",
        "en": "{current} / {target}",
        "ja": "{current} / {target}",
    },
    "ach_banner": {
        "ru": "🏆 Достижение: {title}",
        "en": "🏆 Achievement: {title}",
        "ja": "🏆 じっせきかいほう: {title}",
    },
    "btn_themes": {
        "ru": "Темы",
        "en": "Themes",
        "ja": "テーマ",
    },
    "menu_themes": {
        "ru": "Просмотр тем (500)…",
        "en": "Browse themes (500)…",
        "ja": "テーマいちらん (500)…",
    },
    "gallery_title": {
        "ru": "Галерея тем (500)",
        "en": "Theme Gallery (500)",
        "ja": "テーマギャラリー (500)",
    },
    "gallery_search": {
        "ru": "Поиск по названию или эффекту…",
        "en": "Search by theme or effect…",
        "ja": "テーマ名・エフェクトでけんさく…",
    },
    "gallery_only_unlocked": {
        "ru": "Только открытые",
        "en": "Unlocked only",
        "ja": "かいほう済みのみ",
    },
    "gallery_apply_theme": {
        "ru": "Применить тему",
        "en": "Apply theme",
        "ja": "このテーマをてきよう",
    },
    "gallery_auto_theme": {
        "ru": "Авто по кликам",
        "en": "Auto by clicks",
        "ja": "クリック数で自動切替",
    },
    "gallery_unlocked_tag": {"ru": "Открыта", "en": "Unlocked", "ja": "かいほう済"},
    "gallery_locked_tag": {"ru": "Нужно {req}", "en": "Need {req}", "ja": "必要 {req}"},
    "gallery_status_pinned": {
        "ru": "Закреплена: №{idx} {name}",
        "en": "Pinned: #{idx} {name}",
        "ja": "こてい中: #{idx} {name}",
    },
    "gallery_status_auto": {
        "ru": "Режим: автоматическая прогрессия по кликам",
        "en": "Mode: automatic progression by clicks",
        "ja": "モード: クリック数による自動しんこう",
    },
    "btn_custom_icons": {
        "ru": "Мои иконки…",
        "en": "Custom icons…",
        "ja": "マイアイコン…",
    },
    "menu_custom_icons": {
        "ru": "Свои иконки персонажей…",
        "en": "Custom character icons…",
        "ja": "マイアイコンせってい…",
    },
    "icons_title": {
        "ru": "Свои круглые иконки",
        "en": "Custom Circle Icons",
        "ja": "カスタム丸アイコン",
    },
    "icons_hint": {
        "ru": "Встроено портретов: {builtin} • Своих: {custom}. Любое фото автоматически обрежется в круг 128×128.",
        "en": "Built-in portraits: {builtin} • Custom: {custom}. Images are cropped to clean 128×128 circles.",
        "ja": "ひょうじゅん: {builtin} • カスタム: {custom}。画像は自動で128×128の丸型にカットされます。",
    },
    "icons_add": {
        "ru": "Добавить PNG / JPG…",
        "en": "Add PNG / JPG…",
        "ja": "画像をついか…",
    },
    "icons_delete": {
        "ru": "Удалить выбранную",
        "en": "Delete selected",
        "ja": "せんたくをさくじょ",
    },
    "icons_empty": {
        "ru": "Пока нет своих иконок — нажмите «Добавить».",
        "en": "No custom icons yet — click Add to import images.",
        "ja": "カスタムアイコンはまだありません。「ついか」から読み込めます。",
    },
    "lbl_game_dnd": {
        "ru": "Не мешать в играх / полноэкранных окнах",
        "en": "Game / fullscreen Do Not Disturb",
        "ja": "ゲーム・フルスクリーン時はおうだん停止",
    },
    "status_game_dnd": {
        "ru": "🎮 Игровой режим (пауза анимации)",
        "en": "🎮 Game DND (visuals paused)",
        "ja": "🎮 ゲームモード（びょうが停止）",
    },
    "lbl_position_section": {
        "ru": "Позиционирование и вид на панели задач:",
        "en": "Taskbar position & sizing:",
        "ja": "タスクバー上のいち・サイズ:",
    },
    "lbl_anchor": {"ru": "Край:", "en": "Edge:", "ja": "基準:"},
    "anchor_right": {"ru": "Справа", "en": "Right", "ja": "右はし"},
    "anchor_left": {"ru": "Слева", "en": "Left", "ja": "左はし"},
    "lbl_widget_width": {"ru": "Ширина (px):", "en": "Width (px):", "ja": "はば (px):"},
    "lbl_widget_opacity": {"ru": "Прозрачность (%):", "en": "Opacity (%):", "ja": "とうめい度 (%):"},
    "lbl_backup_section": {
        "ru": "Резервная копия прогресса:",
        "en": "Progress backup:",
        "ja": "データのバックアップ:",
    },
    "btn_export_progress": {
        "ru": "Экспорт в JSON…",
        "en": "Export JSON…",
        "ja": "JSONへかきだし…",
    },
    "btn_import_progress": {
        "ru": "Импорт из JSON…",
        "en": "Import JSON…",
        "ja": "JSONからよみこみ…",
    },
    "export_success": {
        "ru": "Прогресс сохранён в файл:\n{path}",
        "en": "Progress exported to:\n{path}",
        "ja": "データを保存しました:\n{path}",
    },
    "import_success": {
        "ru": "Прогресс и настройки успешно импортированы!",
        "en": "Progress and settings imported successfully!",
        "ja": "データとせっていをインポートしました！",
    },
    "import_error": {
        "ru": "Не удалось загрузить файл: {msg}",
        "en": "Failed to import file: {msg}",
        "ja": "インポートにしっぱいしました: {msg}",
    },
    "combo_label": {
        "ru": "Жара / Комбо",
        "en": "Heat / Combo",
        "ja": "ヒート / コンボ",
    },
    "combo_fever": {
        "ru": "🔥 FEVER x{mult} • серия {streak}",
        "en": "🔥 FEVER x{mult} • streak {streak}",
        "ja": "🔥 FEVER x{mult} • {streak} れんぞく",
    },
    "combo_active": {
        "ru": "⚡ x{mult} • серия {streak}",
        "en": "⚡ x{mult} • streak {streak}",
        "ja": "⚡ x{mult} • {streak} れんぞく",
    },
    "combo_idle": {
        "ru": "x1 • кликайте быстрее!",
        "en": "x1 • click faster!",
        "ja": "x1 • 連打でチャージ！",
    },
    "menu_compact_mode": {
        "ru": "Компактный мини-значок",
        "en": "Compact mini badge",
        "ja": "コンパクト・ミニバッジ",
    },
    "tip_compact": {
        "ru": "Свернуть в мини-значок / Развернуть",
        "en": "Collapse to mini badge / Expand",
        "ja": "ミニバッジ切替",
    },
    "history_title": {
        "ru": "Активность по дням",
        "en": "Daily Activity",
        "ja": "日別アクティビティ",
    },
    "history_stats": {
        "ru": "🔥 Серия: {streak} дн.  •  В среднем: {avg}/день",
        "en": "🔥 Streak: {streak}d  •  Avg: {avg}/day",
        "ja": "🔥 連続: {streak}日  •  平均: {avg}/日",
    },
    "history_7d": {"ru": "7 дн", "en": "7d", "ja": "7日"},
    "history_30d": {"ru": "30 дн", "en": "30d", "ja": "30日"},
    "lbl_anime_section": {
        "ru": "Фильтр и параметры персонажей:",
        "en": "Character filter & tuning:",
        "ja": "キャラクターの絞り込みと調整:",
    },
    "lbl_anime_pack": {"ru": "Пак:", "en": "Pack:", "ja": "パック:"},
    "pack_all": {"ru": "Авто по теме", "en": "Auto by theme", "ja": "テーマ自動"},
    "pack_fire": {"ru": "Огонь и экшн", "en": "Fire & Action", "ja": "炎・アクション"},
    "pack_water": {"ru": "Вода и лёд", "en": "Water & Ice", "ja": "水・氷"},
    "pack_nature": {"ru": "Сакура и романтика", "en": "Sakura & Calm", "ja": "桜・日常"},
    "pack_cyber": {"ru": "Киберпанк", "en": "Cyberpunk", "ja": "サイバー"},
    "pack_cosmos": {"ru": "Космос и ночь", "en": "Cosmos & Night", "ja": "宇宙・夜"},
    "pack_custom_only": {"ru": "Только свои иконки", "en": "Custom icons only", "ja": "マイアイコンのみ"},
    "lbl_anime_scale": {"ru": "Размер (%):", "en": "Size (%):", "ja": "サイズ (%):"},
    "lbl_anime_density": {"ru": "Кол-во (%):", "en": "Count (%):", "ja": "表示数 (%):"},
    "lbl_anime_speed": {"ru": "Скорость (%):", "en": "Speed (%):", "ja": "速度 (%):"},
    "apps_title": {
        "ru": "Топ-5 приложений",
        "en": "Top 5 apps",
        "ja": "よく使うアプリ Top 5",
    },
    "apps_empty": {
        "ru": "Кликайте в окнах программ",
        "en": "Click inside apps to track",
        "ja": "アプリ内でクリックすると記録",
    },
}


def tr(lang: str, key: str, **kwargs: object) -> str:
    """Return localized UI text for 'ru', 'en', or 'ja'."""
    code: LanguageCode = lang if lang in VALID_LANGUAGES else "ru"  # type: ignore[assignment]
    template = _TRANSLATIONS[key][code]
    return template.format(**kwargs) if kwargs else template


def source_label(lang: str, source: StageSource) -> str:
    return tr(lang, f"source_{source}")


def short_source_label(lang: str, source: StageSource) -> str:
    return tr(lang, f"short_{source}")
