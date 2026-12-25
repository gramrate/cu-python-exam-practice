"""Copy original exercise statements into the worked notes and notebook prose.

Run before build_study_notes.py and build_demo_archives.py. Code cells and their
saved outputs are preserved; the original practice notebooks are the source.
"""
import argparse
import json
from pathlib import Path
import re

import markdown

from build_solutions import SPECS, parse_note, stable_id

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "obsidian/Экзамен/Демки"
BLOCK = re.compile(r'<!-- task-condition:start -->.*?<!-- task-condition:end -->\n*', re.S)
SECTION = re.compile(r'(<a id="(solve-[a-z0-9-]+)"></a>\n## [^\n]+\n)')


def sync(check=False):
    changed = []
    for _, folder_name, title in SPECS:
        folder = DEMOS / folder_name
        practice = json.loads((folder / f"{title}.ipynb").read_text())
        conditions = ["".join(c["source"]).strip() for c in practice["cells"]
                      if c["cell_type"] == "markdown" and re.match(r'^## [1-5]\. ', "".join(c["source"]))]
        assert len(conditions) == 5, folder_name
        note = folder / "Подробный разбор.md"
        original = note.read_text()
        text = BLOCK.sub("", original)
        sections = list(SECTION.finditer(text))
        assert len(sections) == 5, folder_name
        for section, condition in reversed(list(zip(sections, conditions))):
            # Render HTML so the same disclosure also works in notebook Markdown.
            statement = markdown.markdown("#" + condition, extensions=["fenced_code", "tables"])
            disclosure = ('\n<!-- task-condition:start -->\n'
                          f'<details class="task-condition" id="{section[2]}-condition">\n'
                          '<summary>Показать исходное условие</summary>\n<div>\n'
                          + statement + '\n</div>\n</details>\n'
                          '<!-- task-condition:end -->\n\n')
            text = text[:section.end()] + disclosure + text[section.end():].lstrip("\n")
        if text != original:
            changed.append(note)
            if not check:
                note.write_text(text)

        # Refresh only the five pre-solution Markdown cells, without re-execution.
        path = folder / f"Решение — {title}.ipynb"
        original_notebook = path.read_text()
        notebook = json.loads(original_notebook)
        _, parts = parse_note(text)
        for i, (_, heading, before, _, _) in enumerate(parts):
            target = notebook["cells"][2 + 3 * i]
            assert target["cell_type"] == "markdown"
            source = ("## " + heading + "\n\n" + before).strip()
            target["source"] = source.splitlines(keepends=True)
            target["id"] = stable_id("markdown" + "## " + heading + "\n\n" + before)
        updated_notebook = json.dumps(notebook, ensure_ascii=False, indent=1) + "\n"
        if json.loads(original_notebook) != notebook:
            changed.append(path)
            if not check:
                path.write_text(updated_notebook)
    if check and changed:
        raise SystemExit("Outdated task conditions: " + ", ".join(str(p.relative_to(ROOT)) for p in changed))
    print(f"20 original statements synchronized; {len(changed)} files {'need updates' if check else 'updated'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    sync(parser.parse_args().check)
