# Pandas с нуля

Иди по шагам и запускай блоки по порядку в одном Jupyter-ноутбуке. Здесь один набор данных на всю практику. В первых двух ячейках создашь файлы сам, дальше очистишь заказы, присоединишь справочник, посчитаешь выручку и retention.

## 1. Как устроены Jupyter и таблицы

Открой новый ноутбук с ядром Python. Вставь код в ячейку и нажми `Shift+Enter`. Переменные остаются в памяти, поэтому после перезапуска ядра запускай ячейки сверху вниз. `NameError` обычно значит, что ячейка с нужной переменной ещё не запущена или имя написано с ошибкой.

В таблице `orders_raw` одна строка описывает заказ. В таблице `users` одна строка описывает пользователя. `order_id` и `user_id` — ключи из самих данных. Индекс, который pandas показывает слева, — отдельная метка строки. Совпадение индексов двух таблиц само по себе ничего не говорит о связи заказов с пользователями.

~~~python
from pathlib import Path
import pandas as pd

orders_raw = pd.DataFrame(
    [
        (101, 1, "2026-01-03", "120"),
        (102, 2, "2026-01-15", "80"),
        (102, 2, "2026-01-15", "80"),
        (103, 1, "2026-02-03", "150"),
        (104, 3, "2026-02-11", "0"),
        (105, 99, "2026-02-18", "90"),
        (106, 3, "2026-03-05", "неизвестно"),
        (107, 3, "2026-03-08", "60"),
        (108, 2, "плохая дата", "40"),
        (109, None, "2026-04-04", None),
    ],
    columns=["order_id", "user_id", "ordered_at", "amount"],
)

users = pd.DataFrame(
    [
        (1, "Alice", "A", "2026-01-01"),
        (2, "Boris", "B", "2026-01-03"),
        (3, "Cara", "B", "2026-02-01"),
        (4, "Dima", "C", "2026-02-03"),
    ],
    columns=["user_id", "name", "channel_code", "registered_at"],
)

orders_raw["user_id"] = orders_raw["user_id"].astype("Int64")
print(orders_raw.shape, users.shape)
~~~

`DataFrame` — таблица. `orders_raw["amount"]` даёт одну колонку как `Series`, `orders_raw[["order_id", "amount"]]` даёт таблицу из двух колонок. `shape` показывает число строк и столбцов. Здесь получится `(10, 4) (4, 4)`.

## 2. Загрузить CSV и Excel

`read_csv` читает текстовую таблицу, `read_excel` — лист книги. Относительный путь отсчитывается от рабочей папки **ядра** Jupyter. На удалённом сервере сначала загрузи файл в рабочее окружение. `Path.cwd()` покажет папку, где ядро ищет файл.

~~~python
practice_dir = Path("pandas-practice")
practice_dir.mkdir(exist_ok=True)
orders_raw.to_csv(practice_dir / "orders.csv", index=False)
users.to_excel(practice_dir / "users.xlsx", sheet_name="users", index=False)

orders = pd.read_csv(
    practice_dir / "orders.csv",
    dtype={"user_id": "Int64"},
)
users = pd.read_excel(practice_dir / "users.xlsx", sheet_name="users")

print(orders.shape, pd.ExcelFile(practice_dir / "users.xlsx").sheet_names)
~~~

Если CSV загрузился одной колонкой, проверь разделитель. Например, `pd.read_csv(path, sep=";")` для файла с точкой с запятой. В случае `FileNotFoundError` проверь `Path.cwd()`, точное имя и расширение. Для Excel нужен установленный `openpyxl`. Коды с ведущими нулями вроде `001` читай как строки.

## 3. Проверить пропуски, дубликаты и типы

`head()` показывает первые строки. `info()` показывает типы, имена колонок и число заполненных значений. `isna().sum()` считает пропуски по колонкам. Полный дубликат и повтор ключа — две разные проверки.

~~~python
print(orders.head())
orders.info()
print(orders.isna().sum())
print("Полных дублей:", orders.duplicated().sum())
print(orders.loc[orders.duplicated("order_id", keep=False)])
print("Ключ пользователя уникален:", users["user_id"].is_unique)

assert orders.duplicated().sum() == 1
assert orders.loc[orders.duplicated("order_id", keep=False), "order_id"].tolist() == [102, 102]
~~~

`keep=False` показывает все строки, у которых повторяется ключ. Если один заказ встречается в нескольких версиях, посмотри на время обновления и правило из задания. Когда нужна последняя версия, сначала отсортируй по времени обновления, затем используй `drop_duplicates("order_id", keep="last")`.

## 4. Очистить таблицу и выбрать строки через loc

`pd.to_numeric(..., errors="coerce")` превращает нечисловое значение в `NaN`. У дат после `pd.to_datetime` с тем же параметром появится `NaT`. Сохрани подозрительные строки отдельно, чтобы видеть, что отсеялось.

~~~python
prepared = orders.drop_duplicates().copy()
prepared["amount"] = pd.to_numeric(prepared["amount"], errors="coerce")
prepared["ordered_at"] = pd.to_datetime(prepared["ordered_at"], errors="coerce")

is_valid = (
    prepared["user_id"].notna()
    & prepared["ordered_at"].notna()
    & prepared["amount"].gt(0)
)
rejected = prepared.loc[~is_valid].copy()
paid_orders = prepared.loc[is_valid].copy()

print("Исключены:", rejected["order_id"].tolist())
print("Остались:", paid_orders["order_id"].tolist())
assert paid_orders["order_id"].tolist() == [101, 102, 103, 105, 107]
~~~

Запись `df.loc[условие, "колонка"]` выбирает строки по условию и указанную колонку. `loc` работает с метками, `iloc` — с позициями. Для условий используй `&` (и), `|` (или), `~` (отрицание). Сравнения вида `(df["amount"] >= 100)` бери в скобки. В учебной задаче положительная сумма — условие отбора. В другой задаче ноль может быть допустим.

## 5. Соединить через merge и найти строки без пары

Сначала определи, какая таблица должна целиком остаться. Для поиска заказов без пользователя ставь заказы слева. В справочнике один ряд на пользователя, а заказов на пользователя может быть несколько. Это связь `m:1`.

~~~python
merged = paid_orders.merge(
    users,
    on="user_id",
    how="left",
    validate="m:1",
    indicator=True,
)

orphans = merged.loc[merged["_merge"].eq("left_only")]
matched = merged.loc[merged["_merge"].eq("both")].copy()

print(merged[["order_id", "user_id", "name", "_merge"]])
assert len(merged) == len(paid_orders)
assert orphans["order_id"].tolist() == [105]
assert matched["order_id"].tolist() == [101, 102, 103, 107]
~~~

- `left` сохраняет левую таблицу, `inner` оставляет совпавшие пары, `outer` сохраняет ключи с обеих сторон.
- Для пользователей без покупок поставь **пользователей** слева, используй `how="left"` и отбери `left_only`. Для поиска обеих групп сразу используй `outer` и проверь `right_only` отдельно.
- Если строк стало больше, проверь повтор ключа справа. `validate` остановит объединение, когда заявленная связь неверна.
- У pandas пропущенные ключи могут совпасть друг с другом. Уточни правило задачи и обработай их до объединения.

## 6. Посчитать заказ, клиента и выручку через groupby

Чтобы собрать месячный отчёт, преврати дату в месяц, сгруппируй по нему и выбери, что посчитать. `size` считает строки, `count` — непустые значения выбранной колонки, `nunique` — разные непустые значения.

~~~python
matched["month"] = matched["ordered_at"].dt.to_period("M")

monthly = matched.groupby("month").agg(
    orders=("order_id", "size"),
    customers=("user_id", "nunique"),
    revenue=("amount", "sum"),
).sort_index()

print(monthly)
assert monthly["revenue"].tolist() == [200, 150, 60]
assert monthly["customers"].tolist() == [2, 1, 1]
~~~

Здесь считаем только заказы с найденным пользователем. Если по условию нужны все валидные заказы, группируй `paid_orders`. Если метрику надо добавить к каждой исходной строке, используй `transform`: `matched.groupby("month")["amount"].transform("sum")` повторит итог месяца в каждом заказе этого месяца.

Для таблицы «месяц × канал» подойдёт `pivot_table(index="month", columns="channel", values="amount", aggfunc="sum")`. Заполняй пустые ячейки нулями только если для этой метрики ноль имеет смысл.

## 7. Назначить категории через map, lambda и np.select

Словарь удобен для расшифровки готовых кодов. `lambda` задаёт короткое правило для одного значения. Если условия сложнее, `np.select` выбирает первую ветку, где условие истинно.

~~~python
import numpy as np

matched["channel"] = matched["channel_code"].map(
    {"A": "органика", "B": "реклама"}
).fillna("неизвестно")
matched["segment"] = matched["amount"].map(
    lambda value: "крупный" if value >= 100 else "обычный"
)
value = matched["amount"].to_numpy(dtype=float)
matched["amount_band"] = np.select(
    [value < 70, value < 100],
    ["до 70", "от 70 до 99"],
    default="от 100",
)

print(matched[["order_id", "channel", "segment", "amount_band"]])
assert matched["segment"].tolist() == ["крупный", "обычный", "крупный", "обычный"]
~~~

В этом блоке сумма уже проверена. Если на входе есть `NaN`, добавь `np.isnan(value)` первой маской и явно присвой метку «нет данных». В условиях на пороги отдельно проверь значения на границах, например 70 и 100.

## 8. Посчитать когорты и retention

В примере когорта — месяц регистрации. Возвращение — хотя бы один оплаченный заказ в месяце. Размер когорты берём из таблицы пользователей, включая тех, кто ни разу не сделал заказ. В другом условии стартом может быть первая покупка. Тогда надо пересчитать принадлежность к когорте и её размер.

~~~python
cohorts = users[["user_id", "registered_at"]].copy()
cohorts["cohort"] = pd.to_datetime(cohorts["registered_at"]).dt.to_period("M")
sizes = cohorts.groupby("cohort")["user_id"].nunique()

active = matched[["user_id", "month"]].merge(
    cohorts[["user_id", "cohort"]], on="user_id", validate="m:1"
)
active["age"] = (
    (active["month"].dt.year - active["cohort"].dt.year) * 12
    + active["month"].dt.month - active["cohort"].dt.month
)

cutoff = pd.Period("2026-03", freq="M")
counts = (
    active.loc[active["age"].between(0, 2) & active["month"].le(cutoff)]
    .groupby(["cohort", "age"])["user_id"].nunique()
    .unstack(fill_value=0)
    .reindex(index=sizes.index, columns=range(3), fill_value=0)
    .astype(float)
)

for age in counts:
    counts.loc[counts.index + age > cutoff, age] = np.nan

retention = counts.div(sizes, axis=0)
print(retention)
assert retention.loc[pd.Period("2026-01"), 1] == 0.5
assert retention.loc[pd.Period("2026-02"), 0] == 0
assert pd.isna(retention.loc[pd.Period("2026-02"), 2])
~~~

На первом месяце после регистрации в январской когорте активен 1 из 2 пользователей. В феврале покупки в месяц регистрации отсутствуют, поэтому там 0. Для февральской когорты месяц M2 ещё не наблюдался, поэтому там пропуск. Один пользователь с пятью заказами считается как один активный.

## 9. Сделать два графика, вторую ось Y и heatmap

`plt.subplots(1, 2)` создаёт две панели. `twinx()` добавляет правую ось Y в одну панель и сохраняет общий X. Для heatmap заранее собери прямоугольную таблицу.

~~~python
import matplotlib.pyplot as plt
import seaborn as sns

months = monthly.index.astype(str)
fig, (ax, ax_heat) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
ax_right = ax.twinx()
revenue_line, = ax.plot(months, monthly["revenue"], "o-", label="Выручка")
orders_line, = ax_right.plot(
    months, monthly["orders"], "s--", color="tab:orange", label="Заказы"
)
ax.set(title="Продажи", xlabel="Месяц", ylabel="Выручка, руб.")
ax_right.set_ylabel("Заказы, шт.")
ax.legend(handles=[revenue_line, orders_line])

plot_data = retention.copy()
plot_data.index = plot_data.index.astype(str)
sns.heatmap(plot_data, annot=True, fmt=".0%", vmin=0, vmax=1, ax=ax_heat)
ax_heat.set(title="Удержание", xlabel="Месяц жизни", ylabel="Когорта")
plt.show()
~~~

Подпиши единицы на каждой оси. `fmt=".0%"` отображает 0.5 как 50%. Если в таблице уже записано 50, используй числовой формат и укажи процент в подписи. Если сохраняешь рисунок, вызови `fig.savefig(...)` до `plt.show()`.

## 10. Разделить массивы без деления на ноль

Сначала создай выход с пропусками, затем укажи, где делить. `np.where(mask, a / b, np.nan)` успеет вычислить `a / b` до выбора ветви.

~~~python
a = np.array([3, 5, np.nan, 0], dtype=float)
b = np.array([6, 0, 2, 4], dtype=float)
ratio = np.full(a.shape, np.nan)
valid = np.isfinite(a) & np.isfinite(b) & (b != 0)
np.divide(a, b, where=valid, out=ratio)

print(ratio)
assert np.allclose(ratio, [0.5, np.nan, np.nan, 0], equal_nan=True)
~~~

Если задача требует долю от 0 до 1, обрежь выход через `np.clip(ratio, 0, 1)` только если это соответствует условию. При расчёте для двух таблиц сначала выровняй данные по ключам. NumPy делит по позициям, даже если исходные строки шли в разном порядке.

## 11. Получить JSON из API и превратить его в таблицу

GET-параметры передавай в `params`, время ожидания — в `timeout`. После ответа вызови `raise_for_status()` и только потом разбирай JSON. Для тренировок без сети проделай те же шаги с готовым словарём.

~~~python
payload = {
    "items": [
        {"id": 101, "meta": {"channel": "organic"}, "amount": 120},
        {"id": 102, "meta": {"channel": "ads"}, "amount": 80},
    ]
}
items = payload["items"]
api_orders = pd.json_normalize(items)

print(api_orders)
assert api_orders.columns.tolist() == ["id", "amount", "meta.channel"]
~~~

Пример запроса, когда в условии дан адрес. Подставь `url` и параметры, а путь до записей сверь с фактическим JSON.

~~~python
# Шаблон для задания с выданным URL.
import requests

response = requests.get(url, params={"limit": 10}, timeout=5)
response.raise_for_status()
payload = response.json()
table = pd.json_normalize(payload["items"])
~~~

Если упал сетевой запрос, проверь адрес и тайм-аут. Если HTTP успешен, а `json()` падает, посмотри заголовок `Content-Type` и начало ответа. Если падает `payload["items"]`, проверь форму данных: нужный список может лежать в `data.items` или под другим именем.

## 12. Мини-практика перед первым пробником

1. Посчитай число и сумму **всех** валидных заказов по месяцам, включая заказ без пользователя.
2. Найди пользователей без валидного заказа через `merge`, поставив справочник пользователей слева.
3. Посчитай средний чек по месяцам на заказах, оставшихся после соединения. Сравни каждое значение с отношением выручки к числу заказов.
4. Собери график выручки и заказов. Подпиши единицы, затем открой любой новый ноутбук и повтори без копирования решения.

Контрольные результаты: январь — 2 заказа и 200, февраль — 2 заказа и 240, март — 1 заказ и 60. Пользователь без валидного заказа — Dima (ID 4). Средний чек по совпавшим заказам — 100, 150 и 60.

На пробнике сначала найди в условии ключ, единицу наблюдения и итог, который хотят увидеть. После каждого шага выведи пару строк или `shape`. В конце перезапусти ядро, выполни все ячейки сверху вниз и сохрани ноутбук.

## 13. Разобрать типовые ошибки

| Ошибка или симптом | Что проверить |
| --- | --- |
| `NameError: name 'df' is not defined` | Запущена ли ячейка, которая создаёт `df`. Сверь регистр и имя переменной. |
| `KeyError: 'user_id'` | Выведи `df.columns.tolist()`. Ищи пробелы, опечатки, неверный разделитель CSV и суффиксы `_x` / `_y` после merge. |
| `FileNotFoundError` | В какой папке запущено ядро. Проверь `Path.cwd()`, имя и расширение файла. |
| `TypeError` при сравнении числа со строкой | Посмотри `df.dtypes`. Для чисел используй `pd.to_numeric(..., errors="coerce")` и проверь появившиеся пропуски. |
| Не работает `.dt` | Приведи колонку к дате через `pd.to_datetime`. Проверь строки, получившие `NaT`. |
| `MergeError` или стало больше строк | Сверь связь в `validate` и проверь повтор ключа на стороне справочника. |
| `ValueError: The truth value of a Series is ambiguous` | Используй поэлементные `&`, `|`, `~` и скобки в условиях. Для ответа на вопрос «хотя бы одно?» примени `.any()`. |
| `SettingWithCopyWarning` или предупреждение о chained assignment | Запиши присваивание как `df.loc[mask, "col"] = value`. Если нужна отдельная таблица, создай её через `df.loc[mask].copy()`. |
| `ZeroDivisionError` или `inf` в массиве | Сформируй маску знаменателя и используй `np.divide(..., out=..., where=...)`. |
| Размер когорты неожиданно больше | Пересчитай уникальные ID через `.nunique()` и проверь знаменатель. События одного пользователя не прибавляют новых людей. |
