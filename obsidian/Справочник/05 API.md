# API

[[Начать здесь|К оглавлению]]

Пошаговая подготовка ко всем четырём задачам 5: [[API с нуля|API с нуля — запрос, JSON, страницы и ошибки]].

Два основных маршрута: URL + params → GET → проверка статуса → JSON; затем выбери список записей → DataFrame. Остальные карточки нужны, если форма ответа другая, есть страницы или данные надо соединить со своими.

## Задачи и примеры

### Как сделать GET-запрос с параметрами и проверить ответ?

Нужно получить JSON по адресу из задания. Параметры запроса — словарь, а не кусок URL.

**Как сделать**

1. Подставь URL метода и имена параметров из документации. Пример: открытый поиск книг.
2. Сначала проверь статус, потом читай тело ответа.

~~~python
import requests

url = "https://openlibrary.org/search.json"
params = {"title": "War and Peace", "limit": 3}
response = requests.get(url, params=params, timeout=10)
response.raise_for_status()
data = response.json()
print(data["numFound"], len(data["docs"]))
~~~

**Что получится**

Первое число — сколько совпадений вообще, второе — сколько записей вернул этот запрос (до трёх). Точные числа меняются.

**Где легко ошибиться**

- Передавай params=, а не json= или data=. Requests сам закодирует пробелы, кириллицу и спецсимволы.
- 200 означает успех HTTP-запроса, но не гарантирует, что в ответе что-то найдено.

Материалы — Тема 5 · Тренажёр, задачи 2, 4–5; Шпаргалка API-1, §2–3.

### Почему запрос не сработал: статус, тайм-аут или не JSON?

Запрос упал или вместо таблицы пришла ошибка. Используй функцию вместо голого .json().

**Как сделать**

1. Различай неверные параметры (400), доступ (401/403), адрес (404), лимит (429) и сбой сервера (5xx).
2. При разборе ответа проверь Content-Type. Не печатай токены.

~~~python
import requests

def get_json(url, params=None):
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
    except requests.Timeout as e:
        raise RuntimeError("Сервер не ответил вовремя") from e
    except requests.HTTPError as e:
        raise RuntimeError(f"HTTP {e.response.status_code}") from e
    except requests.RequestException as e:
        raise RuntimeError("Не удалось выполнить запрос") from e
    try:
        return r.json()
    except ValueError as e:
        kind = r.headers.get("Content-Type", "?")
        raise ValueError(f"Ответ не JSON: {kind}") from e

# data = get_json(url_из_задания, {"limit": 10})
~~~

**Что получится**

На успехе функция возвращает разобранный JSON. На ошибке останавливается с понятным сообщением.

**Где легко ошибиться**

- Сам requests.get не бросает исключение на 404: нужен raise\_for\_status().
- Если условие обещает текст или статус 204 без тела, .json() вообще не нужен.

Материалы — Тема 5 · Воркбук «Обращение к API», «Ответ от сервера»; Тренажёр, «Частая ошибка»; обработка исключений добавлена к примеру.

### Что лежит в JSON и где искать строки будущей таблицы?

Не знаешь, что передавать в DataFrame. Подставь ответ API вместо учебного payload.

**Как сделать**

1. У словаря смотри ключи, у списка — длину и первый элемент.
2. Спустись по ключам до списка, где один элемент = одна будущая строка.

~~~python
payload = {"numFound": 2, "docs": [{"title": "Атлас"}, {"title": "Карта"}]}
print(type(payload).__name__, list(payload))
records = payload["docs"]
print(type(records).__name__, len(records))
print(records[0] if records else "Пустая выдача")
~~~

**Что получится**

dict, ключи numFound и docs; list длиной 2; первая запись {'title': 'Атлас'}.

**Где легко ошибиться**

- Если сам payload — список, не вызывай у него .keys() и бери records = payload.
- Число numFound или total — метаданные, а не список записей.

Материалы — Тема 5 · Тренажёр, задачи 3–4; Лонгрид, разбор JSON; презентация «Работа с API», слайд 39.

### Как превратить ответ API в датафрейм?

В ответе список объектов или словарь с таким списком внутри. У одного объекта поля будущих столбцов.

**Как сделать**

1. Подставь свой путь к списку: payload\["entries"\], payload\["docs"\] или сам список.
2. Если нужны вложенные колонки с точками, используй pd.json\_normalize.

~~~python
import pandas as pd

payload = {"entries": [{"title": "Атлас", "pages": 80},
                       {"title": "Карта", "pages": 36}]}
records = payload["entries"]
books = pd.json_normalize(records)
print(books.shape)
print(books.head())
~~~

**Что получится**

Таблица 2 × 2: колонки title и pages. Для плоского списка записей pd.DataFrame(records) даст тот же результат.

**Где легко ошибиться**

- Не передавай весь словарь-обёртку вместо его записей.
- Проверь len(books) == len(records), а не равенство с числом записей на всех страницах.

Материалы — Тема 5 · Тренажёр, задача 3 «Ответ в формате JSON — в таблицу».

### Как развернуть вложенные словари в обычные столбцы?

В DataFrame в одной ячейке остался словарь. Нужна отдельная колонка для каждого вложенного поля.

**Как сделать**

1. Возьми список товаров, а не весь ответ.
2. Имена получатся вида родитель.поле; обращайся к ним через квадратные скобки.

~~~python
import pandas as pd

payload = {"items": [
    {"title": "А", "price": {"value": 500}, "stock": {"store": 2, "warehouse": 1}},
    {"title": "Б", "price": {"value": 800}, "stock": {"store": 0, "warehouse": 4}}]}
books = pd.json_normalize(payload["items"])
books["stock_total"] = books["stock.store"] + books["stock.warehouse"]
print(books[["title", "price.value", "stock_total"]])
~~~

**Что получится**

А → цена 500, остаток 3; Б → цена 800, остаток 4.

**Где легко ошибиться**

- pd.DataFrame(payload\["items"\]) не раскроет вложенные словари.
- Пропавший вложенный ключ даст пропуск, а не автоматически ноль.

Материалы — Тема 5 · Тренажёр, задача 6 «Вложенный JSON»; Семинар, задача 6\*.

### Внутри записи список: как получить по строке на каждый элемент?

У каждой книги список авторов, а для группировки нужна пара «книга — автор».

**Как сделать**

1. Сначала сделай таблицу книг, затем разверни только колонку со списками.
2. В примере оставляем только реальные пары, поэтому исключаем книги без автора.

~~~python
import pandas as pd

records = [{"title": "А", "authors": ["Ира", "Олег"]},
           {"title": "Б", "authors": []}]
pairs = (pd.DataFrame(records)
         .explode("authors", ignore_index=True)
         .dropna(subset=["authors"]))
print(pairs)
~~~

**Что получится**

Две строки: (А, Ира) и (А, Олег). Название А повторяется намеренно.

**Где легко ошибиться**

- json\_normalize разворачивает словари, но обычный список внутри ячейки сам на строки не делит.
- После explode число строк уже не равно числу книг.

Материалы — Тема 5 · Дополнение к Тренажёру, задачи 3–4 (записи книг из Open Library).

### Как из словаря списков сделать таблицу погоды?

daily содержит отдельный список на колонку: даты, осадки, температура.

**Как сделать**

1. Подай словарь столбцов в DataFrame.
2. Преобразуй дату в datetime, прежде чем объединять с другой таблицей.

~~~python
import pandas as pd

payload = {"daily": {"time": ["2025-01-01", "2025-01-02"],
                     "precipitation_sum": [0.0, 5.2]}}
weather = pd.DataFrame(payload["daily"]).rename(columns={"time": "date"})
weather["date"] = pd.to_datetime(weather["date"])
weather["rain"] = weather["precipitation_sum"] > 0
print(weather)
~~~

**Что получится**

У первой даты rain=False, у второй rain=True.

**Где легко ошибиться**

- pd.json\_normalize(payload\["daily"\]) оставит списки в одной строке; в этой форме нужен pd.DataFrame.
- Списки должны быть одинаковой длины; не обрезай их молча.

Материалы — Тема 5 · Семинар, задание 3 «Смотрят ли больше в дождь».

### Как собрать таблицу, если ключи JSON — коды валют или ID?

Каждая запись в Valute лежит под своим кодом. Вытаскиваем записи и учитываем номинал.

**Как сделать**

1. Подай словарь в DataFrame.from\_dict(..., orient="index"): внешний ключ станет индексом.
2. Цена в рублях за одну единицу валюты равна Value / Nominal.

~~~python
import pandas as pd

payload = {"Valute": {"KZT": {"Value": 16.0, "Nominal": 100},
                      "USD": {"Value": 80.0, "Nominal": 1}}}
rates = (pd.DataFrame.from_dict(payload["Valute"], orient="index")
         .rename_axis("code").reset_index())
rates["rub_per_unit"] = rates["Value"] / rates["Nominal"]
print(rates[["code", "rub_per_unit"]])
~~~

**Что получится**

На учебных числах KZT → 0.16 рубля за тенге, USD → 80 рублей за доллар. Это не текущие курсы.

**Где легко ошибиться**

- Если Value дан за 100 единиц, он не равен курсу одной единицы. Цена подписки в валюте = цена в рублях / rub\_per\_unit.

Материалы — Тема 5 · Семинар, задание 1 «Цена подписки в валютах СНГ».

### Биржа MOEX: как читать отдельно columns и data?

API вернул не список словарей, а названия полей отдельно от строк.

**Как сделать**

1. Из одного блока (например, history) одновременно бери названия столбцов и строки.
2. Приведи даты к datetime и отсортируй, если дальше считаешь динамику.

~~~python
import pandas as pd

payload = {"history": {"columns": ["TRADEDATE", "CLOSE"],
                       "data": [["2025-02-04", 105], ["2025-02-03", 100]]}}
block = payload["history"]
prices = pd.DataFrame(block["data"], columns=block["columns"])
prices["TRADEDATE"] = pd.to_datetime(prices["TRADEDATE"])
prices = prices.sort_values("TRADEDATE").reset_index(drop=True)
prices["return_pct"] = prices["CLOSE"].pct_change(fill_method=None) * 100
print(prices)
~~~

**Что получится**

Вторая дата в отсортированной таблице: доходность (105 / 100 − 1) × 100 = 5%. У первой даты сравнивать не с чем.

**Где легко ошибиться**

- Если API отдал несколько бумаг, считай изменение отдельно по каждой; проверь, нет ли повторов дата–бумага.

Материалы — Тема 5 · Воркшоп, часть 1 «API Московской биржи», «Доходность и скользящее среднее».

### Как забрать все страницы API, а не только первую?

В ответе есть номер страницы page (нумерация с 0), число страниц pages и список items. Если API устроено иначе, меняются правила остановки.

**Как сделать**

1. Запрашивай страницы, накапливай элементы через extend.
2. Пример без сети имитирует две страницы. Для реального API замени только функцию fetch.

~~~python
import pandas as pd

def collect(fetch):
    page, rows = 0, []
    while True:
        data = fetch(page)
        rows.extend(data["items"])
        page += 1
        if page >= data["pages"]:
            return pd.json_normalize(rows)

pages = [{"pages": 2, "items": [{"id": 11}, {"id": 12}]},
         {"pages": 2, "items": [{"id": 13}]}]
jobs = collect(lambda page: pages[page])
# С функцией get_json из карточки про ошибки:
# jobs = collect(lambda page: get_json(url, {"page": page, "per_page": 50}))
print(jobs["id"].tolist())
~~~

**Что получится**

Результат \[11, 12, 13\], а не только первая страница \[11, 12\].

**Где легко ошибиться**

- Здесь pages — количество, не индекс последней страницы. В MOEX вместо page используют смещение start и общий TOTAL; в других API бывают next/cursor.
- Уточни ограничения API: даже число доступных страниц иногда ограничено сервисом.

Материалы — Тема 5 · Семинар, задание 6\* «Сколько платить аналитику: пагинация»; Воркшоп, часть 1 (смещение в MOEX).

### Если вместо JSON пришла строка 0012: как собрать календарь?

В ДЗ календарь приходит строкой: по одному символу на каждый день, обе границы периода включены.

**Как сделать**

1. Для текстового API бери response.text.strip(), не .json().
2. Сверь длину и допустимые коды. 0 — рабочий день, 1 — нерабочий, 2 — сокращённый рабочий при pre=1.

~~~python
import pandas as pd

text = "0012"  # в запросе: text = response.text.strip()
dates = pd.date_range("2025-01-01", "2025-01-04")
if len(text) != len(dates) or not set(text) <= {"0", "1", "2"}:
    raise ValueError("Неверная длина или коды календаря")
calendar = pd.DataFrame({"date": dates, "code": list(text)})
calendar["is_day_off"] = calendar["code"].eq("1")
print(calendar)
~~~

**Что получится**

На условных кодах только третья дата помечена как нерабочая. Это пример формата, не календарь реальных праздников.

**Где легко ошибиться**

- Не превращай ответ целиком в int: потеряешь нули в начале.
- Нерабочий день не обязательно официальный праздник; 2 не означает выходной.

Материалы — Тема 5 · Домашнее задание, задачи 1.1–1.2 «Производственный календарь из API».

### Как присоединить API-данные к своим по дате и найти дни без пары?

Например, у нас много просмотров за день, а календарь содержит одну строку на день. Нужен левый join по дате.

**Как сделать**

1. Приведи ключи к одному календарному дню (если есть часовые пояса, сначала приведи их к нужному).
2. Проверь уникальность календаря и строки без совпадений.

~~~python
import pandas as pd

views = pd.DataFrame({"ts": ["2025-04-01 09:00", "2025-04-02 12:00"]})
cal = pd.DataFrame({"date": ["2025-04-01"], "is_day_off": [False]})
views["date"] = pd.to_datetime(views["ts"]).dt.normalize()
cal["date"] = pd.to_datetime(cal["date"])
out = views.merge(cal, on="date", how="left", validate="many_to_one",
                  indicator=True)
missing = out.loc[out["_merge"].eq("left_only"), "date"].drop_duplicates()
print(missing.dt.strftime("%Y-%m-%d").tolist())
~~~

**Что получится**

\["2025-04-02"\]: этой даты нет в календаре, но исходная строка не потерялась.

**Где легко ошибиться**

- Не заменяй пропущенную погоду или тип дня на ноль без основания.
- Если в обеих таблицах ровно по одной строке на дату, используй validate="one\_to\_one".

Материалы — Тема 5 · ДЗ, задача 2 «Праздники и метрики»; Семинар, задание 3 про погоду.

### Пустой ответ, нет поля, null: что поставить в таблицу?

Различай ошибки схемы и допустимые пропуски: если обязательный items исчез, нельзя считать это обычной пустой выдачей.

**Как сделать**

1. Обязательный список бери через \["items"\] и проверь тип.
2. Для необязательных колонок задай нужные имена через reindex. Пустая выдача будет таблицей с заголовками.

~~~python
import pandas as pd

def table(payload):
    items = payload["items"]
    if not isinstance(items, list):
        raise ValueError("Ожидался список items")
    return pd.json_normalize(items).reindex(columns=["id", "price"])

print(table({"items": []}).shape)
print(table({"items": [{"id": 1, "price": 0}, {"id": 2}]}))
~~~

**Что получится**

Пустая таблица имеет размер (0, 2). У первой записи цена равна 0, у второй неизвестна (NaN).

**Где легко ошибиться**

- payload.get("items", \[\]) скроет ошибку, если items обязательно, но поле переименовано.
- Ноль и неизвестное значение — не одно и то же. Если обязательное поле пропало у записи, проверь данные.

Материалы — Тема 5 · Дополнение к Тренажёру, задачи 3 и 6 (контроль структуры ответа).

### Как проверить разбор ответа без интернета на готовом JSON?

В условии дали JSON-файл или пример ответа. Можно проверить таблицу, не отправляя запрос повторно.

**Как сделать**

1. Строку JSON читай через json.loads; файл — через json.load(open(...)) с контекстным менеджером.
2. Дальше разбирай структуру так же, как результат response.json().

~~~python
import json
import pandas as pd

raw = '{"entries":[{"title":"Атлас"},{"title":"Карта"}]}'
payload = json.loads(raw)
# Вместо строки, если дан файл:
# with open("books.json", encoding="utf-8") as f:
#     payload = json.load(f)
books = pd.json_normalize(payload["entries"])
print(books["title"].tolist())
~~~

**Что получится**

Вывод: \[«Атлас», «Карта»\]. Код проверяет обработку данных, но не доступность API.

**Где легко ошибиться**

- json.loads ждёт строку, json.load — открытый файл.
- Не используй учебный JSON вместо реального запроса, если в задании требуется запросить данные.

Материалы — Тема 5 · Лонгрид «API: внешние данные, база», с. 9; Тренажёр, задача 3.

## Методы и параметры

В примерах методов предполагается, что указанные переменные и импорты уже есть. Подготовка данных показана в карточках задач.

### requests.get

**Сокращённая сигнатура**

`requests.get(url, params=None, timeout=None)`

- url: Адрес API (хост + путь метода).
- params: Словарь параметров URL; например, {"q": "python", "limit": 5}.
- timeout: Сколько секунд ждать подключения/данных, например 10; по умолчанию ожидание не ограничено.

~~~python
r = requests.get(url, params={"q": "python", "limit": 5}, timeout=10)
~~~

Сначала import requests. url — адрес из задания. r — объект Response, не сам JSON. Обязательно проверь статус.

### response.status\_code (свойство)

**Сокращённая сигнатура**

`r.status_code`

~~~python
print(r.status_code)  # например, 200
~~~

200 — успешный ответ; 404 — адрес не найден; 401/403 — доступ; 429 — лимит. Пишется без ().

### response.raise\_for\_status

**Сокращённая сигнатура**

`r.raise_for_status()`

~~~python
r.raise_for_status()
data = r.json()
~~~

При кодах 4xx/5xx бросает requests.HTTPError, при остальных ничего не возвращает. Вызывай перед чтением тела.

### response.json

**Сокращённая сигнатура**

`r.json()`

~~~python
payload = r.json()
print(type(payload))
~~~

Разбирает JSON в объект Python: словарь, список и т. п. Может выдать ValueError, если пришёл не JSON. Не проверяет статус.

### response.text (свойство)

**Сокращённая сигнатура**

`r.text`

~~~python
text = r.text.strip()
~~~

Текстовое тело ответа, без вызова (). Подходит для календарей, HTML и другого текста. .strip() удаляет пробельные символы по краям.

### dict.get

**Сокращённая сигнатура**

`d.get(key, default=None)`

- key: Имя поля словаря, которое нужно получить.
- default: Значение, если ключ отсутствует. По умолчанию None.

~~~python
title = {"title": "Книга"}.get("title", "Нет названия")
~~~

Если ключ обязателен, лучше d\["title"\], чтобы не скрыть ошибку. .get() не заменяет значение None, если ключ есть.

### pd.DataFrame

**Сокращённая сигнатура**

`pd.DataFrame(data=None, columns=None)`

- data: Список словарей (один элемент — строка), словарь списков (ключ — имя колонки) или список списков.
- columns: Порядок/имена нужных столбцов, например \["id", "price"\]. Для списка списков задаёт названия.

~~~python
df = pd.DataFrame([{"id": 1, "price": 20}, {"id": 2, "price": 35}])
~~~

Импорт: import pandas as pd. Словарь JSON может быть обёрткой с полем items — в таком случае передавай payload\["items"\], а не весь ответ.

### pd.json\_normalize

**Сокращённая сигнатура**

`pd.json_normalize(data, sep=".", max_level=None)`

- data: Список записей (словари) или один словарь.
- sep: Символ между частями вложенных имён столбцов. Например price.value при sep=".".
- max\_level: Глубина разворачивания словарей. None — развернуть до конца.

~~~python
df = pd.json_normalize([{"id": 1, "price": {"value": 20}}])
# колонки id, price.value
~~~

В отличие от pd.DataFrame раскрывает вложенные словари, но не распаковывает обычные списки в строки. Для них см. explode.

### pd.DataFrame.from\_dict

**Сокращённая сигнатура**

`pd.DataFrame.from_dict(data, orient="columns")`

- data: Исходный словарь, например код валюты → словарь её свойств.
- orient: "columns" — внешние ключи становятся колонками; "index" — строками.

~~~python
df = pd.DataFrame.from_dict({"USD": {"Value": 80}, "EUR": {"Value": 90}}, orient="index")
~~~

При orient="index" внешний ключ становится индексом. Если нужно сделать его колонкой: df.rename\_axis("code").reset\_index().

### df.explode

**Сокращённая сигнатура**

`df.explode(column, ignore_index=False)`

- column: Имя столбца со списками.
- ignore\_index: True — создать новый обычный индекс после разворачивания.

~~~python
df = pd.DataFrame({"id": [1], "authors": [["Аня", "Ира"]]})
df = df.explode("authors", ignore_index=True)
~~~

Одна исходная строка может превратиться в несколько строк. Пустой список даст строку с пропуском.

### df.merge

**Сокращённая сигнатура**

`df.merge(right, on=None, how="inner", validate=None, indicator=False)`

- right: Вторая таблица.
- on: Одинаковое поле(я), например "date" или \["date", "id"\].
- how: "left" — оставить все строки первой таблицы, "inner" — только пары, "outer" — все строки обеих.
- validate: Проверка связи: "many\_to\_one", "one\_to\_one" и др.
- indicator: True — добавить \_merge: both, left\_only, right\_only.

~~~python
out = views.merge(weather, on="date", how="left", validate="many_to_one", indicator=True)
~~~

Первую/вторую таблицу подставляй из задания. Ключи должны быть одного типа; при разных именах вместо on используй left\_on/right\_on.

### pd.to\_datetime

**Сокращённая сигнатура**

`pd.to_datetime(arg, format=None, errors="raise")`

- arg: Строка или столбец с датами.
- format: Формат, если известен, например "%d.%m.%Y".
- errors: "raise" — ошибка на плохой дате; "coerce" — NaT (пропуск).

~~~python
df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
~~~

Если надо убрать время у столбца datetime — .dt.normalize(). Не забывай проверить пропуски при errors="coerce".

### list.extend

**Сокращённая сигнатура**

`rows.extend(iterable)`

- iterable: Список записей следующей страницы.

~~~python
rows = [{"id": 1}]
rows.extend([{"id": 2}, {"id": 3}])
~~~

Изменяет список на месте и возвращает None. Не rows = rows.extend(...). В отличие от append добавляет каждый элемент отдельно.

### json.loads / json.load

**Сокращённая сигнатура**

`json.loads(s) / json.load(fp)`

- s: Строка в формате JSON для loads.
- fp: Открытый JSON-файл для load.

~~~python
import json
payload = json.loads('{"items": [{"id": 1}]}')
~~~

Для JSON из requests используй r.json(), а для сохранённой строки или файла — модуль json. load: with open("data.json", encoding="utf-8") as f: payload = json.load(f).
