# Демка 2 — Фитнес-клуб

60 минут · 10 баллов. Данные вымышленные, API работает без сети.

| Файл | Содержимое |
| --- | --- |
| [Фитнес-клуб.ipynb](%D0%A4%D0%B8%D1%82%D0%BD%D0%B5%D1%81-%D0%BA%D0%BB%D1%83%D0%B1.ipynb) | Тетрадь для решения |
| [visits.csv](visits.csv) | События |
| [members.xlsx](members.xlsx) | Справочник, лист указан в `SHEET` |
| [Условия.md](Условия.md) | Задания и баллы |

## Запуск в ЦУЛабе

1. Распакуй ZIP этой демки.
2. Загрузи **Фитнес-клуб.ipynb, visits.csv и members.xlsx в одну папку ЦУЛаба**.
3. Открой `Фитнес-клуб.ipynb` и запусти первую ячейку с кодом.
4. Проверь чтение данных:

```python
display(pd.read_csv(csv_file()).head())
display(pd.read_excel(excel_file(), sheet_name=SHEET).head())
```

Для запуска нужны `pandas`, `numpy`, `matplotlib`, `seaborn`, `requests` и `openpyxl`. `FileNotFoundError` означает, что файл не найден в рабочей папке ядра: сверь `Path.cwd()` и точные имена файлов. При `ModuleNotFoundError` выбери ядро с нужными библиотеками.

Для учебного API используй `api.get(API_URL, params=..., timeout=...)` из условия.

[Все демки](../../Подготовка.md)
