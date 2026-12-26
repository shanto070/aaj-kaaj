"""Puts jobs.json into template.html and writes the finished page to site/index.html."""
import json, os, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
data = json.loads((HERE / "jobs.json").read_text("utf-8"))
text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
page = (HERE / "template.html").read_text("utf-8")
assert page.count("%DATA%") == page.count("%PREMIUM%") == 1
plan = {"open": False}
if os.environ.get("PREMIUM_OPEN") == "1":        # set only on the host that may take payments, never on GitHub Pages
    plan = {**json.loads((HERE / "premium.json").read_text("utf-8")), "open": True}
    assert re.fullmatch(r"01[3-9]\d{8}", plan["bkash"]), "Premium cannot open without a valid bKash number."
(HERE / "site").mkdir(exist_ok=True)
(HERE / "site" / "index.html").write_text(page.replace("%PREMIUM%", json.dumps(plan)).replace("%DATA%", text), "utf-8")
print("site/index.html:", len(data["jobs"]), "jobs")
