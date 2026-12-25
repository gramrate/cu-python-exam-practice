"""Execute all four worked solutions and save their real outputs to the notes."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "obsidian/Экзамен/Демки"
SPECS = [(1, "01-Кинотеатр", "Кинотеатр"), (2, "02-Фитнес-клуб", "Фитнес-клуб"),
         (3, "03-Доставка", "Доставка"), (4, "04-Стриминг", "Стриминг")]
VALIDATION = {
    1: '''assert len(matched) == 8
assert monthly['revenue'].tolist() == [650, 850, 600]
assert monthly['payments'].tolist() == [3, 3, 2]
assert retention.loc[pd.Period('2026-02'), 0] == 2/3
assert int(is_event_day.sum()) == 1
''',
    2: '''assert len(matched) == 9
assert monthly_all['visits'].tolist() == [2, 2, 5]
assert len(classes) == 2
assert classes['coach_name'].tolist() == ['Аня', 'Олег']
assert (matched['completion'] > 1).any()
''',
    3: '''assert len(matched) == 11
assert monthly['revenue'].sum() == 2500
assert 307 not in matched['order_id'].tolist()
assert 313 not in matched['order_id'].tolist()
assert pd.isna(chain.loc[pd.Period('2025-10'), 2])
assert missing_regions.tolist() == ['X']
assert len(zones) == 3
''',
    4: '''assert len(matched) == 15
assert monthly['minutes'].tolist() == [40, 99, 187]
assert np.allclose(overall_retention, [.75, 1/3, 2/3])
assert weighted['valid_events'].sum() == 11
assert weighted.loc['Web', 'weighted_completion'] == 234/320
assert weighted.loc['неизвестно', 'valid_events'] == 0
assert pd.isna(weighted.loc['неизвестно', 'weighted_completion'])
assert len(catalog) == 4
assert catalog.set_index('title_id').loc[102, 'genre'] == 'детектив'
assert views_with_genre['genre'].isna().sum() == 1
''',
}


def stable_id(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def cell(kind, source):
    factory = nbformat.v4.new_code_cell if kind == "code" else nbformat.v4.new_markdown_cell
    return factory(source.strip(), id=stable_id(kind + source))


def parse_note(text):
    text = re.sub(r'<!-- output-start:([^>]+) -->.*?<!-- output-end:\1 -->', '', text, flags=re.S)
    matches = list(re.finditer(r'<a id="([a-z0-9-]+)"></a>\n## ([^\n]+)\n', text))
    parts = []
    for i, match in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        body = text[match.end():end]
        solution = re.search(r'<!-- solution-code -->\n```python\n(.*?)```', body, re.S)
        if solution is None:
            raise ValueError(f"Missing solution code: {match[1]}")
        parts.append((match[1], match[2], body[:solution.start()], solution[1], body[solution.end():]))
    return text[:matches[0].start()], parts


def output_markdown(outputs, folder, anchor, title):
    chunks = []
    image_number = 0
    for output in outputs:
        if output.output_type == "stream":
            if output.name == "stderr" and not output.text.strip():
                continue
            chunks.append("```text\n" + output.text.rstrip() + "\n```")
        elif output.output_type in {"display_data", "execute_result"}:
            data = output.data
            if "image/png" in data:
                image_number += 1
                filename = "Графики.png" if image_number == 1 else f"Графики-{image_number}.png"
                (folder / filename).write_bytes(base64.b64decode(data["image/png"]))
                chunks.append(f"![Результат задачи 2 — {title}]({filename})\n\n[Открыть график в полном размере]({filename})")
            elif "text/html" in data:
                table = re.sub(r'<style\b[^>]*>.*?</style>', '', data["text/html"], flags=re.S)
                table = re.sub(r'<table\b[^>]*>', '<table>', table)
                chunks.append(table.strip())
            elif "text/plain" in data:
                chunks.append("```text\n" + data["text/plain"].rstrip() + "\n```")
        elif output.output_type == "error":
            raise RuntimeError(f"Error output in {anchor}: {output.ename}")
    return "\n\n".join(chunks)


def build(number=None):
    with tempfile.TemporaryDirectory(prefix="cu-solution-kernel-") as temporary:
        temp = Path(temporary)
        kernel = temp / "kernels/cu-exam-solutions"
        kernel.mkdir(parents=True)
        (kernel / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "Python for exam solutions", "language": "python",
        }))
        previous = {key: os.environ.get(key) for key in ("JUPYTER_PATH", "JUPYTER_RUNTIME_DIR", "IPYTHONDIR")}
        os.environ["JUPYTER_PATH"] = str(temp)
        os.environ["JUPYTER_RUNTIME_DIR"] = str(temp / "runtime")
        os.environ["IPYTHONDIR"] = str(temp / "ipython")
        try:
            for n, folder_name, title in SPECS:
                if number is not None and n != number:
                    continue
                folder = DEMOS / folder_name
                source = folder / "Подробный разбор.md"
                original_text = source.read_text()
                intro, parts = parse_note(original_text)
                practice = nbformat.read(folder / (title + ".ipynb"), as_version=4)
                setup = next(c.source for c in practice.cells if c.cell_type == "code")
                notebook = nbformat.v4.new_notebook(metadata={
                    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                    "language_info": {"name": "python", "version": f"{sys.version_info.major}.{sys.version_info.minor}"},
                })
                notebook.cells = [cell("markdown", intro), cell("code", "%matplotlib inline\n\n" + setup)]
                code_cells = {}
                for anchor, heading, before, code, after in parts:
                    notebook.cells.append(cell("markdown", "## " + heading + "\n\n" + before))
                    code_cells[anchor] = len(notebook.cells)
                    notebook.cells.append(cell("code", code))
                    after = after.replace("### Результат выполнения", "", 1)
                    notebook.cells.append(cell("markdown", after))
                notebook.cells.append(cell("code", VALIDATION[n]))
                NotebookClient(notebook, timeout=120, kernel_name="cu-exam-solutions",
                               resources={"metadata": {"path": str(folder)}}).execute()
                notebook.cells.pop()  # Validation is for the author, not an exercise cell.
                text = original_text
                for anchor, *_ in parts:
                    outputs = notebook.cells[code_cells[anchor]].outputs
                    rendered = output_markdown(outputs, folder, anchor, title)
                    pattern = rf'(<!-- output-start:{re.escape(anchor)} -->).*?(<!-- output-end:{re.escape(anchor)} -->)'
                    text = re.sub(pattern, lambda match: match[1] + "\n\n" + rendered + "\n\n" + match[2], text, flags=re.S)
                nbformat.validate(notebook)
                nbformat.write(notebook, folder / f"Решение — {title}.ipynb")
                source.write_text(text)
                print(f"PASS: {title} — все пять задач с чистого ядра, контрольные числа совпали", flush=True)
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", type=int, choices=range(1, 5))
    args = parser.parse_args()
    build(args.demo)
