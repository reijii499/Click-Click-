# Участие в разработке (Contributing)

Спасибо за интерес к проекту **Click Tracker**!

## Как подготовить окружение

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest
```

## Перед отправкой изменений (Pull Request)

1. Убедитесь, что все тесты проходят без ошибок:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v
   ```
2. Не добавляйте в коммит файл личной статистики `data/stats.json` и виртуальное окружение `.venv/`.
3. При добавлении новых строк интерфейса обновляйте переводы для всех трёх языков (`ru`, `en`, `ja`) в `click_tracker/i18n.py`.
4. Описывайте изменения и коммиты на понятном русском (или английском) языке.
