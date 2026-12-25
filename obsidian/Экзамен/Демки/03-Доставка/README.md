# Демка 3 — Доставка

60 минут · 10 баллов. Данные вымышленные, API работает без сети.

| Файл | Содержимое |
| --- | --- |
| [Доставка.ipynb](%D0%94%D0%BE%D1%81%D1%82%D0%B0%D0%B2%D0%BA%D0%B0.ipynb) | Тетрадь для решения |
| [orders.csv](orders.csv) | События |
| [customers.xlsx](customers.xlsx) | Справочник, лист указан в `SHEET` |
| [Условия.md](Условия.md) | Задания и баллы |

## Запуск в ЦУЛабе

1. Распакуй ZIP этой демки.
2. Загрузи **Доставка.ipynb, orders.csv и customers.xlsx в одну папку ЦУЛаба**.
3. Открой `Доставка.ipynb` и запусти первую ячейку с кодом.
4. Проверь чтение данных:

```python
display(pd.read_csv(csv_file()).head())
display(pd.read_excel(excel_file(), sheet_name=SHEET).head())
```

Для запуска нужны `pandas`, `numpy`, `matplotlib`, `seaborn`, `requests` и `openpyxl`. `FileNotFoundError` означает, что файл не найден в рабочей папке ядра: сверь `Path.cwd()` и точные имена файлов. При `ModuleNotFoundError` выбери ядро с нужными библиотеками.

Для учебного API используй `api.get(API_URL, params=..., timeout=...)` из условия.

[Все демки](../../Подготовка.md)
