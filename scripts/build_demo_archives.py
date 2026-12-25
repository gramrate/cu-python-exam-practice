"""Package each notebook with its data and the shared study notes."""
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
import os
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "obsidian/Экзамен/Демки"
NOTES = ROOT / "obsidian/Справочник"
SITE_URL = "https://gramrate.github.io/cu-python-exam-practice/site/"
SPECS = [(1, "01-Кинотеатр", "cinema"), (2, "02-Фитнес-клуб", "fitness"),
         (3, "03-Доставка", "delivery"), (4, "04-Стриминг", "streaming")]
EXTERNAL_ROUTES = {
    (NOTES / "05 API.md").resolve(): "topic-5",
    (NOTES / "Pandas с нуля.md").resolve(): "lesson-1",
    (DEMOS / "01-Кинотеатр/Понятными словами.md").resolve(): "demo-1-explained",
    (ROOT / "obsidian/Экзамен/Подготовка.md").resolve(): "guide",
}


def build_archives():
    for number, name, slug in SPECS:
        source = DEMOS / name
        files = {path.resolve(): Path(name) / path.name for path in source.iterdir() if path.is_file()}
        for note in ("Все 4 демки.md", "API с нуля.md", "Словарь кода с примерами.md"):
            files[(NOTES / note).resolve()] = Path(name) / "Конспект" / note
        destination = ROOT / f"site/downloads/demo-{number}-{slug}.zip"
        destination.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path, target in sorted(files.items(), key=lambda row: str(row[1])):
                data = path.read_bytes()
                if path.suffix == ".md":
                    def replace(match):
                        url = urlsplit(match[2])
                        if url.scheme or not url.path:
                            return match[0]
                        resolved = (path.parent / unquote(url.path)).resolve()
                        if resolved in files:
                            relative = os.path.relpath(files[resolved], target.parent).replace(os.sep, "/")
                            href = quote(relative, safe="/") + ("#" + url.fragment if url.fragment else "")
                        elif resolved in EXTERNAL_ROUTES:
                            href = SITE_URL + "#" + (url.fragment or EXTERNAL_ROUTES[resolved])
                        else:
                            raise ValueError(f"Unmapped link in {path.name}: {match[2]}")
                        return match[1] + href + ")"
                    data = re.sub(r'(\[[^\]\n]+\]\()([^\n)]*)\)', replace, data.decode()).encode()
                info = zipfile.ZipInfo(str(target), date_time=(2026, 12, 25, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                archive.writestr(info, data)
        print(destination.relative_to(ROOT))


if __name__ == "__main__":
    build_archives()
