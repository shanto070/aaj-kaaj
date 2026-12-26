"""Puts jobs.json into template.html and writes the finished pages to site/."""
import html, json, os, pathlib, re, shutil

HERE, URL = pathlib.Path(__file__).resolve().parent, "https://aaj-kaaj.pages.dev/"
SITE = HERE / "site"
# address, filter, Bangla name, English name
PAGES = [("software-jobs", {"cat": "software"}, "সফটওয়্যার", "Software"), ("qa-jobs", {"cat": "qa"}, "সফটওয়্যার টেস্টিং", "QA and testing"),
         ("data-jobs", {"cat": "data"}, "ডেটা", "Data"), ("it-jobs", {"cat": "it"}, "আইটি ও ক্লাউড", "IT and cloud"), ("design-jobs", {"cat": "design"}, "ডিজাইন", "Design"),
         ("marketing-jobs", {"cat": "marketing"}, "মার্কেটিং ও সেলস", "Marketing and sales"), ("finance-jobs", {"cat": "finance"}, "হিসাব ও ফাইন্যান্স", "Accounts and finance"),
         ("customer-support-jobs", {"cat": "support"}, "কাস্টমার সাপোর্ট", "Customer support"), ("hr-jobs", {"cat": "office"}, "এইচআর ও অফিস", "HR and office"),
         ("product-jobs", {"cat": "product"}, "প্রোডাক্ট ও প্রজেক্ট", "Product and project"), ("fresher-jobs", {"where": "fresher"}, "ফ্রেশারদের", "Fresher"),
         ("remote-jobs", {"where": "remote"}, "ঘরে বসে করার", "Remote"), ("office-jobs", {"where": "office"}, "বাংলাদেশে অফিসের", "Office")]


def fits(j, f):
    w = f.get("where")
    return (not f.get("cat") or j["cat"] == f["cat"]) and (not w or (j["fresher"] if w == "fresher" else j["remote"] == (w == "remote")))


def bn(n):
    return str(n).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


def rows(jobs):
    """The first jobs as plain HTML, for search engines and for browsers without JavaScript."""
    e = html.escape
    return "<ul>" + "".join(f'<li><div><h3 lang="en">{e(j["title"])}</h3><p class="co"><b lang="en">{e(j["company"])}</b> {e("ঘরে বসে" if j["remote"] else j["place"])}</p>'
                            f'<p class="src">উৎস: {e(j["source"])}</p></div><div class="act"><a href="{e(j["url"])}" rel="noopener">আবেদন</a></div></li>' for j in jobs[:30]) + "</ul>"


def main():
    data = json.loads((HERE / "jobs.json").read_text("utf-8"))
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (HERE / "template.html").read_text("utf-8")
    plan = {"open": False}
    if os.environ.get("PREMIUM_OPEN") == "1":        # set only on the host that may take payments, never on GitHub Pages
        plan = {**json.loads((HERE / "premium.json").read_text("utf-8")), "open": True}
        assert re.fullmatch(r"01[3-9]\d{8}", plan["bkash"]), "Premium cannot open without a valid bKash number."
    shutil.rmtree(SITE, ignore_errors=True)
    shutil.copytree(HERE / "static", SITE)
    kinds = "".join(f'<a href="/{slug}/" data-bn="{b}" data-en="{e}">{b}</a>' for slug, _, b, e in PAGES)
    made = [("", {}, None, None)] + PAGES
    for slug, f, b, e in made:
        got = [j for j in data["jobs"] if fits(j, f)]
        info = dict(f)
        if b:
            info |= {"h1": {"bn": f"{b} চাকরি", "en": f"{e} jobs"}, "title": {"bn": f"{b} চাকরি, বাংলাদেশ | আজ কাজ", "en": f"{e} jobs in Bangladesh | Aaj Kaaj"}}
            title, desc = f"{b} চাকরি | {e} jobs in Bangladesh | আজ কাজ", f"আজ খোলা {bn(len(got))}টি {b} চাকরি, বাংলাদেশ থেকে আবেদন করা যায়। প্রতিদিন সকালে নতুন তালিকা। {e} jobs you can apply for from Bangladesh."
        else:
            title = "আজকের চাকরির খবর, এক পাতায় | আজ কাজ (Aaj Kaaj)"
            desc = f"বাংলাদেশ থেকে আবেদন করা যায় এমন {bn(len(got))}টি চাকরি: অফিসে বা ঘরে বসে, ফ্রেশারদের আলাদা তালিকাসহ। প্রতিদিন সকালে নতুন। Daily jobs in Bangladesh."
        out = page
        for k, v in {"TITLE": html.escape(title), "DESC": html.escape(desc), "CANON": URL + (slug + "/" if slug else ""), "H1": f"{b} চাকরি" if b else "আজকের চাকরি, এক পাতায়",
                     "ROWS": rows(got), "KINDS": kinds, "PAGE": json.dumps(info, ensure_ascii=False), "PREMIUM": json.dumps(plan), "DATA": text}.items():
            assert f"%{k}%" in page, k
            out = out.replace(f"%{k}%", v)
        (SITE / slug).mkdir(exist_ok=True)
        (SITE / slug / "index.html").write_text(out, "utf-8")
    (SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{URL}{s + '/' if s else ''}</loc><lastmod>{data['day']}</lastmod></url>\n" for s, *_ in made) + "</urlset>\n", "utf-8")
    print(len(made), "pages,", len(data["jobs"]), "jobs")


if __name__ == "__main__":
    main()
