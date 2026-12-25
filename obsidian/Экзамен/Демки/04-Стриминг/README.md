# Демка 4 — Стриминг

60 минут · 10 баллов. Данные вымышленные, API работает без сети.

| Файл | Содержимое |
| --- | --- |
| [Стриминг.ipynb](%D0%A1%D1%82%D1%80%D0%B8%D0%BC%D0%B8%D0%BD%D0%B3.ipynb) | Тетрадь для решения |
| [views.csv](views.csv) | События |
| [profiles.xlsx](profiles.xlsx) | Справочник, лист указан в `SHEET` |
| [Условия.md](Условия.md) | Задания и баллы |

## Запуск в ЦУЛабе

1. Распакуй ZIP этой демки.
2. Загрузи **Стриминг.ipynb, views.csv и profiles.xlsx в одну папку ЦУЛаба**.
3. Открой `Стриминг.ipynb` и запусти первую ячейку с кодом.
4. Проверь чтение данных:

```python
display(pd.read_csv(csv_file()).head())
display(pd.read_excel(excel_file(), sheet_name=SHEET).head())
```

Для запуска нужны `pandas`, `numpy`, `matplotlib`, `seaborn`, `requests` и `openpyxl`. `FileNotFoundError` означает, что файл не найден в рабочей папке ядра: сверь `Path.cwd()` и точные имена файлов. При `ModuleNotFoundError` выбери ядро с нужными библиотеками.

Для учебного API используй `api.get(API_URL, params=..., timeout=...)` из условия.

[Все демки](../../Подготовка.md)
