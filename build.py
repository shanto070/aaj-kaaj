"""Puts jobs.json into template.html and writes the finished page to site/index.html."""
import json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
data = json.loads((HERE / "jobs.json").read_text("utf-8"))
text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
page = (HERE / "template.html").read_text("utf-8")
assert page.count("%DATA%") == 1
(HERE / "site").mkdir(exist_ok=True)
(HERE / "site" / "index.html").write_text(page.replace("%DATA%", text), "utf-8")
print("site/index.html:", len(data["jobs"]), "jobs")
