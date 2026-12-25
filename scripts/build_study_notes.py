"""Regenerate the study guides and FAQ inside the static site.

Install the authoring dependency with:
    python -m pip install -r scripts/requirements.txt
The published site itself has no Python or network dependency.
"""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import argparse
import hashlib
import html
import os
import re
import struct

import markdown

ROOT = Path(__file__).resolve().parents[1]
NOTES = ROOT / "obsidian/Справочник"
SITE = ROOT / "site/index.html"
ROUTES = {
    "Все 4 демки.md": "all-demos-guide",
    "API с нуля.md": "api-course",
    "05 API.md": "topic-5",
    "Pandas с нуля.md": "lesson-1",
    "../Экзамен/Подготовка.md": "guide",
    "../Экзамен/Демки/01-Кинотеатр/Понятными словами.md": "demo-1-explained",
    "Словарь кода с примерами.md": "code-dictionary",
}
DEMOS = [(1, "01-Кинотеатр", "Кинотеатр"), (2, "02-Фитнес-клуб", "Фитнес-клуб"),
         (3, "03-Доставка", "Доставка"), (4, "04-Стриминг", "Стриминг")]
PATH_ROUTES = {(NOTES / path).resolve(): anchor for path, anchor in ROUTES.items()}
for number, folder, _ in DEMOS:
    PATH_ROUTES[(ROOT / f"obsidian/Экзамен/Демки/{folder}/Подробный разбор.md").resolve()] = f"solution-demo-{number}"
    PATH_ROUTES[(ROOT / f"obsidian/Экзамен/Демки/{folder}/Условия.md").resolve()] = f"demo-{number}"


def render(text, source=None):
    result = markdown.markdown(text, extensions=["fenced_code", "tables"])
    def image_dimensions(match):
        tag = match[0]
        src = re.search(r'src="([^"]+)"', tag)
        if source is not None and src:
            path = (source.parent / unquote(html.unescape(src[1]))).resolve()
            if path.suffix == ".png" and path.is_file():
                data = path.read_bytes()
                width, height = struct.unpack(">II", data[16:24])
                tag = tag.replace("<img ", f'<img width="{width}" height="{height}" loading="lazy" decoding="async" ', 1)
        return tag
    result = re.sub(r'<img\b[^>]*>', image_dimensions, result)
    def route(match):
        attribute, value = match[1], html.unescape(match[2])
        url = urlsplit(value)
        destination = None
        path = None
        if not url.scheme and url.path and source is not None:
            path = (source.parent / unquote(url.path)).resolve()
            destination = PATH_ROUTES.get(path)
        if destination:
            value = "#" + (url.fragment or destination)
        elif path is not None and path.is_relative_to(ROOT) and path.exists():
            from urllib.parse import quote
            value = quote(os.path.relpath(path, SITE.parent).replace(os.sep, "/"), safe="/")
            value += "#" + url.fragment if url.fragment else ""
        return attribute + '="' + html.escape(value, quote=True) + '"'
    result = re.sub(r'(href|src)="([^"]*)"', route, result)
    result = re.sub(r'<code(\s|>)', r'<code translate="no"\1', result)
    result = result.replace("<th>", '<th scope="col">')
    result = re.sub(r'<tbody>.*?</tbody>', lambda match: match[0].replace('scope="col"', 'scope="row"'), result, flags=re.S)
    result = result.replace("<table>", '<div class="table-scroll" tabindex="0" role="region" aria-label="Таблица конспекта"><table>')
    return result.replace("</table>", "</table></div>")


def sections(text, level=2):
    pattern = rf'<a id="([a-z0-9-]+)"></a>\n{"#" * level} ([^\n]+)\n'
    matches = list(re.finditer(pattern, text))
    if not matches:
        raise ValueError("Missing explicit section anchors")
    intro = text[:matches[0].start()]
    items = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        items.append((match[1], match[2], text[match.end():end].strip()))
    return intro, items


def guide(filename, panel_id, context):
    source = (NOTES / filename).resolve()
    text = source.read_text()
    intro, entries = sections(text)
    title, intro = intro.split("\n", 1)
    output = [f'<section class="panel study-guide" id="{panel_id}"><h2>{html.escape(title.removeprefix("# "))}</h2>', render(intro, source)]
    output.append('<nav class="study-index" aria-label="Разделы: ' + html.escape(context) + '"><ul>')
    output.extend(f'<li><a href="#{key}">{html.escape(title)}</a></li>' for key, title, _ in entries)
    output.append("</ul></nav>")
    for key, title, body in entries:
        tags = html.escape(title + " " + key, quote=True)
        output.append(f'<details class="study-lesson" id="{key}" data-kind="learn" data-search="{tags}" data-context="{html.escape(context, quote=True)}"><summary>{html.escape(title)}</summary><div>')
        output.append(render(body, source))
        output.append(f'<p class="lesson-back"><a href="#{panel_id}">К разделам конспекта</a></p></div></details>')
    output.append("</section>")
    return "\n".join(output)


def faq():
    source = NOTES / "Частые вопросы.md"
    text = source.read_text()
    intro, *groups = re.split(r'^## ([^\n]+)\n', text, flags=re.M)
    group_keys = ["api", "pandas", "plots", "cohorts", "numpy", "errors"]
    parsed = []
    for key, title, body in zip(group_keys, groups[::2], groups[1::2]):
        _, items = sections(body, level=3)
        parsed.append((key, title, items))
    assert len(parsed) == 6
    output = ['<section class="panel" id="faq" aria-labelledby="faq-title"><h2 id="faq-title">Частые вопросы</h2>', render(intro.split("\n", 1)[1], source)]
    output.append('<nav class="faq-topics" aria-label="Темы частых вопросов">')
    for key, title, items in parsed:
        output.append(f'<a href="#faq-topic-{key}" data-faq-link="{key}">{html.escape(title)} <span class="faq-count">{len(items)}</span></a>')
    output.append('</nav><p class="faq-status" id="faq-status" role="status"></p>')
    for key, title, items in parsed:
        output.append(f'<section class="faq-group" id="faq-topic-{key}" data-faq-topic="{key}" data-faq-label="{html.escape(title)}"><h3>{html.escape(title)}</h3>')
        for anchor, question, body in items:
            output.append(f'<details class="faq-question" id="{anchor}" data-kind="quick" data-search="{html.escape(question, quote=True)}" data-context="Частые вопросы · {html.escape(title)}"><summary>{html.escape(question)}</summary><div>')
            output.append(render(body, source))
            output.append("</div></details>")
        output.append("</section>")
    output.append("</section>")
    return "\n".join(output)


def replace_region(page, name, content):
    start = f"<!-- {name}:start -->"
    end = f"<!-- {name}:end -->"
    replacement = start + "\n" + content + "\n" + end
    if start in page:
        return re.sub(re.escape(start) + r'.*?' + re.escape(end), lambda _: replacement, page, count=1, flags=re.S)
    if name == "study-faq":
        begin = re.search(r'<section\b[^>]*\bid="faq"[^>]*>', page).start()
        depth = 0
        for match in re.finditer(r'</?section\b[^>]*>', page[begin:]):
            depth += -1 if match[0].startswith("</") else 1
            if depth == 0:
                return page[:begin] + replacement + page[begin + match.end():]
        raise ValueError("Unclosed FAQ section")
    position = page.index("<!-- study-faq:end -->") + len("<!-- study-faq:end -->")
    return page[:position] + "\n" + replacement + "\n" + page[position:]


def build():
    page = SITE.read_text()
    page = replace_region(page, "study-faq", faq())
    guides = [guide("Все 4 демки.md", "all-demos-guide", "Конспект всех 4 демок"),
              guide("API с нуля.md", "api-course", "API с нуля"),
              guide("Словарь кода с примерами.md", "code-dictionary", "Код по словам")]
    overview = ['<section class="panel" id="solutions"><h2>Подробные разборы всех четырёх демок</h2><p>Выбери вариант. Внутри — полные решения пяти задач, объяснения конструкций, маленькие примеры, таблицы и рисунки, полученные при запуске.</p><nav class="study-index" aria-label="Разборы демок"><ul>']
    overview.extend(f'<li><a href="#solution-demo-{number}">Демка {number} — {title}</a></li>' for number, _, title in DEMOS)
    overview.append('</ul></nav><p><a href="#code-dictionary">Словарь: как читать слова и знаки в коде</a></p></section>')
    guides.append("\n".join(overview))
    for number, folder, title in DEMOS:
        guides.append(guide(f"../Экзамен/Демки/{folder}/Подробный разбор.md", f"solution-demo-{number}", f"Подробный разбор · {title}"))
    page = replace_region(page, "study-guides", "\n".join(guides))
    version = hashlib.sha256((ROOT / "site/search.js").read_bytes()).hexdigest()[:12]
    page = re.sub(r'search\.js\?v=[a-z0-9]+', 'search.js?v=' + version, page)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Check that the committed HTML matches the Markdown")
    args = parser.parse_args()
    result = build()
    if args.check:
        if SITE.read_text() != result:
            raise SystemExit("The site differs from the study notes; run scripts/build_study_notes.py")
        print("Study notes and FAQ match the static HTML")
    else:
        SITE.write_text(result)
        print("Updated the study guides, FAQ and search script version")
