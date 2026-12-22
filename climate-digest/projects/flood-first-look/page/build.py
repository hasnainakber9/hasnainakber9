"""python3 page/build.py -> page/index.html (template + data)"""
from pathlib import Path

here = Path(__file__).parent
data = (here / "data.json").read_text(encoding="utf-8").replace("</", "<\\/")
page = (here / "template.html").read_text(encoding="utf-8").replace("__DATA__", data)
(here / "index.html").write_text(page, encoding="utf-8")
print(len(page) // 1024, "KB")
