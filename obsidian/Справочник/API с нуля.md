# API с нуля — все четыре демки

API — способ получить данные у программы по адресу. В этих задачах ты отправляешь GET-запрос, проверяешь ответ, находишь в JSON список записей и делаешь из него таблицу pandas. Дальше работаешь с обычным датафреймом: преобразуешь даты, сортируешь, убираешь повторы и соединяешь с другими таблицами.

Начни с «Запрос и ответ». Если основы уже понятны, переходи к нужной демке: [Кинотеатр](#api-demo-1), [Фитнес-клуб](#api-demo-2), [Доставка](#api-demo-3), [Стриминг](#api-demo-4). Все примеры с `api.get` выполняются без интернета после первой ячейки соответствующей тетради. Примеры разных демок запускай в разных тетрадях.

<a id="api-basics"></a>
## Запрос и ответ: что происходит по шагам

Запрос — твоё обращение к API. Ответ — то, что API прислал. В запросе нужны адрес и параметры. У ответа есть HTTP-статус и тело с данными.

| Часть | В демке 1 | Что означает |
| --- | --- | --- |
| Метод | GET | Получить данные |
| URL | `API_URL` | Адрес метода календаря |
| Параметры | `year=2026`, `month=2` | Выбрать февраль 2026 года |
| Тайм-аут | `timeout=5` | Ограничить ожидание при обращении |
| Статус | `200` | HTTP-запрос выполнен успешно |
| Тело | JSON с полем `data.days` | Записи календаря |

```python
# В тетради демки 1 сначала выполни первую ячейку.
response = api.get(
    API_URL,
    params={"year": 2026, "month": 2},
    timeout=5,
)
print(response.status_code)
response.raise_for_status()
payload = response.json()
print(type(payload).__name__)
print(payload)
```

Получишь `200`, затем `dict` и словарь с данными. `response` хранит HTTP-ответ; `payload` хранит уже разобранные данные Python. Имя переменной выбираешь сам: `r`, `response`, `data` не являются специальными словами Python.

`params` — словарь: названия параметров берёшь из условия, значения подставляешь свои. В демке год и месяц должны быть числами. Нельзя заменить `month` на `месяц`: API ожидает конкретные имена.

`timeout=5` полезен, чтобы запрос не ожидал бесконечно. В requests он ограничивает ожидание соединения и чтения; это не общий секундомер всего скачивания.

<a id="api-requests"></a>
## Как написать запрос через requests

В настоящем задании с доступным сервером вызов выглядит как `requests.get(url, params=..., timeout=...)`. В четырёх тетрадях сервер заменён учебным объектом `api`: он принимает те же аргументы и возвращает `requests.Response`. Поэтому проверка статуса и разбор ответа одинаковы.

В учебных тетрадях `API_URL` начинается с `https://exam.example.test`. По этому адресу нет сервера. Простая замена `api.get(API_URL, ...)` на `requests.get(API_URL, ...)` приведёт к сетевой ошибке.

Вот функция для задания, где выдан действующий URL. Определение функции само не отправляет запрос. Вызови её, передав адрес из задания.

```python
import requests
import pandas as pd

def load_calendar(url):
    response = requests.get(
        url,
        params={"year": 2026, "month": 2},
        timeout=5,
    )
    response.raise_for_status()
    payload = response.json()
    records = payload["data"]["days"]
    calendar = pd.DataFrame(records)
    calendar = calendar[["date", "name", "kind"]].copy()
    calendar["date"] = pd.to_datetime(calendar["date"])
    return calendar

# Когда в условии дан действующий адрес:
# calendar = load_calendar(url_из_условия)
```

Путь `payload["data"]["days"]` подходит к формату первой демки. У другого API список может лежать в `items`, `docs` или прямо в корне ответа. Сначала посмотри на структуру, затем выбирай путь.

Не подменяй `requests.get` во всём модуле и не отключай проверку сертификатов. Для этих тренировок уже есть `api.get`; в задании с сервером используй его URL и обычный requests.

<a id="api-response"></a>
## Статус, text, json: что проверять до таблицы

`response.status_code` — число, без круглых скобок. `response.raise_for_status()` вызывает ошибку на HTTP-статусах 4xx и 5xx. `response.json()` разбирает JSON, но сам HTTP-статус не проверяет.

Правильный порядок: получить ответ → `raise_for_status()` → `json()`. Если статус 503, не пытайся превратить тело ошибки в каталог фильмов.

| Статус | Что проверить |
| --- | --- |
| 200 | Успех HTTP; ещё проверь формат и содержимое |
| 400 | Имена и значения параметров |
| 401 / 403 | Условия доступа к сервису |
| 404 | Адрес метода и путь |
| 429 | Ограничение частоты запросов |
| 500 / 503 | Сбой сервера; в демке 4 ошибка 503 задана намеренно |

`response.text` — тело как строка. `response.json()` — тело как объект Python. Если API возвращает текстовую строку календаря или HTML, `json()` не подойдёт. Статус 200 тоже может сопровождаться HTML, поэтому при ошибке разбора смотри `response.headers.get("Content-Type")` и короткий фрагмент `response.text`. Ответы с токенами и личными данными целиком не печатай.

```python
response = api.get(API_URL, params={"year": 2026, "month": 2}, timeout=5)
response.raise_for_status()
print(response.headers.get("Content-Type"))
print(type(response.text).__name__)    # str
print(type(response.json()).__name__)  # dict
```

<a id="api-json-path"></a>
## Как читать вложенный JSON и найти строки таблицы

После `json()` словарь выглядит как `{ключ: значение}`, список — как `[элемент, элемент]`. У словаря берёшь значение по имени ключа, у списка — по позиции с нуля. JSON-значения `null`, `true`, `false` превращаются в Python `None`, `True`, `False` автоматически.

```python
import pandas as pd

payload = {
    "data": {
        "days": [
            {"date": "2026-02-05", "name": "Показ", "kind": "event"},
            {"date": "2026-02-23", "name": "Выходной", "kind": "holiday"},
        ]
    }
}
print(list(payload))                  # ['data']
records = payload["data"]["days"]     # весь список записей
print(type(records).__name__)         # list
print(records[0]["date"])             # 2026-02-05
calendar = pd.DataFrame(records)      # одна запись списка = одна строка
display(calendar)
```

`pd.DataFrame(payload)` передаст в pandas внешнюю обёртку. Здесь нужна именно `pd.DataFrame(records)`. В таблице будет 2 строки и 3 столбца. Конструкция `records[0]` нужна для просмотра первой записи; в DataFrame передавай весь список, чтобы не потерять остальные.

Если не знаешь структуру, выведи `type(payload)` и `list(payload)` для словаря. Затем посмотри тип выбранного поля и первую запись, если список непустой. `KeyError: 'items'` означает, что такого ключа на текущем уровне нет. Не скрывай это через `.get("items", [])`, если `items` обязателен по условию: так ошибка формата превратится в незаметную пустую выдачу.

<a id="api-demo-1"></a>
## Демка 1: календарь, даты и число оплат

Перед этим примером выполни первую ячейку тетради и задачу 1. `matched` — очищенные платные события, которым нашёлся пользователь; его `event_at` уже имеет тип datetime. Если решаешь только API-часть отдельно, сначала собери `matched` по разбору задачи 1.

```python
response = api.get(API_URL, params={"year": 2026, "month": 2}, timeout=5)
response.raise_for_status()
payload = response.json()
records = payload["data"]["days"]

calendar = pd.DataFrame(records)[["date", "name", "kind"]].copy()
calendar["date"] = pd.to_datetime(calendar["date"])

event_dates = matched["event_at"].dt.normalize()
calendar_dates = calendar["date"].dt.normalize()
is_event_day = event_dates.isin(calendar_dates)

display(calendar)
display(matched.loc[is_event_day, ["event_id", "event_at", "amount"]])
print("Оплат в даты из календаря:", int(is_event_day.sum()))
```

`.dt.normalize()` обнуляет часы: `2026-02-05 15:30` становится `2026-02-05 00:00`. `.isin(...)` проверяет каждую дату события: есть она среди дат календаря или нет. Получается булева серия, где `True` считается как 1. Её сумма — число событий, а не число разных дат.

Контроль первой демки: календарь содержит 5 и 23 февраля. Совпадает платёж `event_id=102` от 5 февраля; итог — 1. В условии сказано брать все даты календаря, поэтому не фильтруй только `kind="holiday"`: запись «Показ» тоже участвует.

Если нужен признак праздника в каждой строке события, используй `merge` по нормализованной дате с `how="left"`, `indicator=True` и проверкой уникальности даты справа. Для простого подсчёта присутствия даты `isin` короче и не размножает события из-за повторов дат календаря.

<a id="api-demo-2"></a>
## Демка 2: вложенное имя тренера и переименование

В ответе фитнес-клуба список называется `items`, а имя тренера находится в `coach.name`. После `pd.json_normalize` вложенный словарь становится колонкой с точкой в имени. Сам `pd.DataFrame` оставил бы словарь `coach` в одной ячейке.

```python
response = api.get(
    API_URL,
    params={"city": "Казань", "limit": 2},
    timeout=5,
)
response.raise_for_status()
payload = response.json()

classes = pd.json_normalize(payload["items"])
classes = classes.rename(columns={"coach.name": "coach_name"})
classes = classes[["class_id", "title", "coach_name"]]
classes = classes.sort_values("class_id").reset_index(drop=True)
display(classes)
```

`rename(columns={старое: новое})` возвращает таблицу с новым названием. Поэтому результат присваивается обратно. Двойные квадратные скобки выбирают несколько колонок в нужном порядке. `reset_index(drop=True)` даёт обычную нумерацию после сортировки.

Контроль: 2 строки, `class_id` идут 1 и 2; занятия «Пилатес» и «Бокс», тренеры Аня и Олег. Параметр `limit=2` ограничивает число записей; это не номер страницы.

<a id="api-pages"></a>
## Пагинация: как получить все страницы

Пагинация означает, что API отдаёт данные частями. В демках 3 и 4 страницы начинаются с 1; `pages` — их количество. При `pages=2` нужны страницы 1 и 2. У `range(2, pages + 1)` правая граница не включается: `+1` нужен, чтобы запросить последнюю страницу.

Ниже функция для двух этих демок. Определи её в тетради один раз, затем используй с нужными параметрами. `api` и `API_URL` берутся из первой ячейки текущей демки.

```python
def collect_pages(params):
    # dict(...) создаёт копию, исходный словарь не меняется.
    first_params = dict(params, page=1)
    response = api.get(API_URL, params=first_params, timeout=5)
    response.raise_for_status()
    first = response.json()
    pages = first["pages"]
    rows = list(first["items"])

    for page in range(2, pages + 1):
        response = api.get(API_URL, params=dict(params, page=page), timeout=5)
        response.raise_for_status()
        payload = response.json()
        rows.extend(payload["items"])

    return pd.json_normalize(rows)
```

Первая страница уже попала в `rows`, поэтому цикл начинается со второй. `extend` добавляет каждую запись следующей страницы в общий список. `append` добавил бы весь список как один вложенный элемент. Статус проверяется на каждой странице, а общая таблица создаётся один раз после сбора.

Не делай `rows = rows.extend(...)`: `extend` меняет список и возвращает `None`. Правило «перестать, если страница короткая» здесь не нужно — количество страниц уже дано в ответе. Для API с нумерацией с нуля, курсором или полем `next` алгоритм остановки будет другим.

<a id="api-demo-3"></a>
## Демка 3: тарифы, все страницы и строки без тарифа

Сначала выполни первую ячейку и определи `collect_pages` из предыдущего раздела. Если задача 1 уже решена, `monthly` должна быть витриной по месяцу и `region_code`. Для соединения удобно держать эти ключи обычными колонками: после `groupby(...).agg(...)` вызови `reset_index()`, если они стали индексом.

```python
zones = collect_pages({"active": 1})
zones = zones.rename(columns={"region.code": "region_code"})
zones = zones[["zone_id", "region_code", "fee"]]
display(zones)

# У monthly колонки: month, region_code и рассчитанные метрики.
monthly_with_fee = monthly.merge(
    zones,
    on="region_code",
    how="left",
    validate="m:1",
    indicator=True,
)
missing_regions = monthly_with_fee.loc[
    monthly_with_fee["_merge"].eq("left_only"), "region_code"
].drop_duplicates()
print("Регионы без тарифа:", missing_regions.tolist())
display(monthly_with_fee.drop(columns="_merge"))
```

Левая таблица сохраняется целиком благодаря `how="left"`. `validate="m:1"` требует не больше одного тарифа на регион. `_merge="left_only"` означает, что тариф не нашёлся. По самому `fee.isna()` искать отсутствие пары хуже: сумма тарифа может быть пропущена и у совпавшей записи.

Контроль API: со всех страниц собираются 3 тарифа для M, S, K. На очищенной витрине демки без тарифа остаётся X. Регион K может присутствовать в API и отсутствовать в витрине — это не потерянный заказ.

<a id="api-demo-4"></a>
## Демка 4: свежая версия каталога и ошибка 503

Запусти первую ячейку тетради «Стриминг» и определи `collect_pages`. Рабочий каталог состоит из страниц 1–2: именно такое `pages` приходит в первом ответе. Страница 3 нужна отдельным запросом только для проверки обработки ошибки.

```python
catalog = collect_pages({"market": "ru"})
catalog["updated_at"] = pd.to_datetime(catalog["updated_at"])
catalog = (
    catalog.sort_values("updated_at", kind="stable")
    .drop_duplicates("title_id", keep="last")
    .rename(columns={"meta.genre": "genre"})
)
catalog = catalog[["title_id", "genre", "updated_at"]]
display(catalog)

# matched — просмотры после очистки задачи 1.
views_with_genre = matched.merge(
    catalog,
    on="title_id",
    how="left",
    validate="m:1",
    indicator=True,
)
print("Событий без жанра:", int(views_with_genre["genre"].isna().sum()))

try:
    response = api.get(API_URL, params={"market": "ru", "page": 3}, timeout=5)
    response.raise_for_status()
except requests.HTTPError as error:
    print("Учебная ошибка HTTP:", error.response.status_code)

# Каталог и обогащённая таблица остаются в отдельных переменных.
display(views_with_genre.drop(columns="_merge"))
```

На страницах встречается один и тот же `title_id=102`. Сортировка по `updated_at` и `keep="last"` сохраняют запись с самой поздней датой: жанр «детектив» вместо «комедия». Если просто убрать повторы без сортировки, результат будет зависеть от порядка страниц.

После очистки каталога в нём 4 фильма. Просмотр фильма 999 не получает жанр. При очистке просмотров по условиям демки число событий без жанра равно 1. Отдельный запрос страницы 3 даёт 503, ошибка перехвачена; `catalog` и `views_with_genre` продолжают содержать успешный результат.

Число событий без жанра и число разных фильмов без жанра — разные метрики. Здесь считаются строки просмотров. Если один неизвестный фильм просмотрели пять раз, таких событий пять.

<a id="api-error-handling"></a>
## Как различать сетевую ошибку, HTTP-ошибку и плохой JSON

В сетевом задании запрос может не получить ответ вообще. `Timeout` означает превышение ожидания, `ConnectionError` — проблему соединения. Если ответ получен, `raise_for_status()` проверяет HTTP. Если HTTP успешен, `json()` ещё может упасть из-за неподходящего тела.

```python
def request_json(url, params):
    try:
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
    except requests.Timeout:
        print("Истёк тайм-аут. Проверь доступность сервера.")
        raise
    except requests.HTTPError as error:
        print("Ошибка HTTP:", error.response.status_code)
        raise
    except requests.ConnectionError:
        print("Нет соединения. Проверь URL и сеть.")
        raise

    try:
        return response.json()
    except ValueError:
        print("Сервер ответил, но тело не удалось разобрать как JSON.")
        raise
```

`try` содержит действие, которое может завершиться ошибкой. `except` описывает, что сделать при определённой ошибке. `as error` сохраняет объект ошибки в переменную. `raise` повторно передаёт ошибку выше, чтобы следующий код не работал с несуществующими данными. В демке 4 ожидаемую ошибку страницы 3, наоборот, перехватывают без повторного `raise`, потому что рабочая таблица уже собрана.

Если JSON разобрался, но его форма не соответствует условию, проверяй схему отдельно. Пустой список `items=[]` — допустимая пустая выдача; отсутствующий обязательный `items` — другая ситуация.

```python
def items_table(payload):
    items = payload["items"]
    if not isinstance(items, list):
        raise ValueError("В поле items ожидался список записей")
    return pd.json_normalize(items)

empty = items_table({"items": []}).reindex(columns=["id", "name"])
print(empty.shape)  # (0, 2): пустая таблица с известными колонками
```

<a id="api-checklist"></a>
## Самопроверка задачи с API

Проверь URL и имена параметров по условию. Вызывай `raise_for_status()` до `json()` для каждого ответа, включая страницы. Найди список будущих строк; не передавай в DataFrame обёртку с метаданными. После нормализации проверь `table.columns.tolist()` и `table.head()`.

Если есть страницы, собери их все по правилам конкретного API. Если есть версии, выбери последнюю по дате до соединения. Приведи ключи к одинаковому типу, а даты — к одному календарному дню. Для левого join проверь `validate` и строки без пары. В конце выведи таблицу и требуемый подсчёт.

| Демка | Параметры | Где записи | Что сделать после таблицы |
| --- | --- | --- | --- |
| Кинотеатр | year=2026, month=2 | data → days | Сравнить календарные даты через isin |
| Фитнес-клуб | city=Казань, limit=2 | items | Раскрыть coach.name и отсортировать class_id |
| Доставка | active=1, page=1…pages | items | Раскрыть region.code, добавить тариф по региону |
| Стриминг | market=ru, page=1…pages | items | Последний updated_at, жанр, отдельная проверка 503 |

Полный набор рецептов по остальным темам находится в [конспекте для всех четырёх демок](Все%204%20демки.md). Сигнатуры методов и дополнительные форматы ответов — в [справочнике API](05%20API.md).
