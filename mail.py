"""Sends each premium subscriber the new jobs that fit them.

Subscribers, the address and its app password come from repository secrets, never from a file.
The run log is public, so no name or address is ever printed.
"""
import csv, datetime as dt, email.message, html, json, os, pathlib, smtplib, sys

HERE = pathlib.Path(__file__).resolve().parent
SITE = "https://shanto070.github.io/aaj-kaaj/"
LIMIT = 20
CATS = {"software": "সফটওয়্যার", "qa": "টেস্টিং", "data": "ডেটা", "it": "আইটি ও ক্লাউড", "design": "ডিজাইন", "finance": "হিসাব ও ফাইন্যান্স",
        "marketing": "মার্কেটিং ও সেলস", "support": "কাস্টমার সাপোর্ট", "office": "এইচআর ও অফিস", "product": "প্রোডাক্ট ও প্রজেক্ট"}


def bn(n):
    return str(n).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


def score(j, s):
    """How well a job fits a subscriber. Zero means it is left out."""
    if s.get("fresher") and not j["fresher"] or s.get("where") == "office" and j["remote"] or s.get("where") == "remote" and not j["remote"]:
        return 0
    title = f" {j['title'].lower()} "
    return (3 * sum(w.lower() in title for w in s.get("words", [])) + 3 * any(c.lower() in j["company"].lower() for c in s.get("companies", []))
            + 2 * (j["cat"] in s.get("cats", [])))


def picks(jobs, s, today):
    fit = [(score(j, s), j) for j in jobs if j["first"] == today]
    return [j for n, j in sorted(fit, key=lambda x: -x[0]) if n][:LIMIT]


def weekly(rows, today):
    """On Saturdays, the three kinds of jobs that grew most in a week."""
    now, before = rows.get(today.isoformat()), rows.get((today - dt.timedelta(days=7)).isoformat())
    if today.weekday() != 5 or not now or not before:
        return []
    change = sorted(((int(now.get(k) or 0) - int(before.get(k) or 0), k) for k in CATS), reverse=True)
    return [f"{CATS[k]}: {bn(n)}টি বেড়েছে" for n, k in change[:3] if n > 0]


def write(s, jobs, today, week):
    day = f"{bn(today.day)}/{bn(today.month)}/{bn(today.year)}"
    left = (dt.date.fromisoformat(s["until"]) - today).days
    top = f"আপনার জন্য আজ {bn(len(jobs))}টি নতুন চাকরি" if jobs else "আজ আপনার বাছাইয়ে নতুন চাকরি আসেনি"
    text, rows = [f"{s.get('name', '')},".lstrip(","), "", top + "।", ""], []
    for j in jobs:
        meta = ", ".join(x for x in (j["company"], "ঘরে বসে" if j["remote"] else j["place"], j["kind"], j["pay"]) if x)
        src = "" if j["source"] == j["company"] else f"উৎস: {j['source']}"
        text += [j["title"], meta] + ([src] if src else []) + [j["url"], ""]
        e = html.escape
        rows.append(f'<p style="margin:0 0 18px"><a href="{e(j["url"])}" style="font-size:17px;font-weight:600;color:#1c2a4a">{e(j["title"])}</a><br>{e(meta)}'
                    + (f'<br><span style="color:#535f79">{e(src)}</span>' if src else "") + "</p>")
    end = (["এই সপ্তাহে যে ধরনের চাকরি বেড়েছে:"] + week + [""] if week else []) + (
        [f"আপনার প্রিমিয়াম শেষ হবে {bn(left)} দিন পরে।" if left else "আপনার প্রিমিয়াম আজ শেষ।"] if left <= 3 else []) + [
        f"পুরো তালিকা: {SITE}", "বাছাই বদলাতে বা ইমেইল বন্ধ করতে এই ইমেইলের উত্তর দিন।"]
    m = email.message.EmailMessage()
    m["Subject"], m["To"] = f"আজ কাজ {day}: {top}", s["email"]
    m.set_content("\n".join(text + end))
    m.add_alternative(f'<div style="font:16px/1.6 sans-serif;color:#1c2a4a;max-width:600px"><p>{html.escape(s.get("name", ""))}</p><h2>{top}</h2>{"".join(rows)}'
                      + "".join(f"<p>{html.escape(x)}</p>" for x in end if x) + "</div>", subtype="html")
    return m


def main():
    user, password, people = (os.environ.get(k, "") for k in ("MAIL_USER", "MAIL_PASS", "SUBSCRIBERS"))
    if not (user and password and people):
        return print("Premium mail is off.")
    try:
        people = json.loads(people)
    except ValueError:
        sys.exit("SUBSCRIBERS is not valid JSON.")
    data = json.loads((HERE / "jobs.json").read_text("utf-8"))
    today = dt.date.fromisoformat(data["day"])
    with (HERE / "history.csv").open(encoding="utf-8", newline="") as f:
        week = weekly({r["day"]: r for r in csv.DictReader(f)}, today)
    sent = failed = 0
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as box:
        box.login(user, password)
        for s in people:
            try:
                if dt.date.fromisoformat(s["until"]) < today:
                    continue
                m = write(s, picks(data["jobs"], s, data["day"]), today, week)
                m["From"] = f"Aaj Kaaj <{user}>"
                box.send_message(m)
                sent += 1
            except (smtplib.SMTPException, KeyError, ValueError, TypeError) as e:
                failed += 1
                print("One mail failed:", type(e).__name__)
    print(sent, "mails sent,", failed, "failed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
