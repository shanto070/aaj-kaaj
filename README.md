# Aaj Kaaj (আজ কাজ)

A job list for people in Bangladesh that rebuilds itself every morning: **https://aaj-kaaj.pages.dev/**

The page is in Bangla and English. It shows remote jobs that accept applicants from Bangladesh and office jobs in the country, with search, filters, a list for freshers and saved jobs. Every job links to the original post.

## How it works

1. GitHub Actions starts every morning at about 7:45 in Dhaka.
2. `collect.py` reads the sources in `sources.json`, keeps the jobs that are open to Bangladesh, removes repeats and old posts, and sorts each job into a category from its title.
3. `build.py` puts the result into `template.html`, makes a page for each kind of job and a sitemap, and the page is published. The commit from step 4 makes Cloudflare Pages build the public site, and the copy on GitHub Pages forwards to it.
4. The run commits two files: `history.csv` (how many jobs were open that day, by category) and `seen.json` (when each job first appeared). These commits are made automatically.
5. If the owner has set the secrets `MAIL_USER`, `MAIL_PASS` and `SUBSCRIBERS`, `mail.py` sends each premium subscriber the new jobs that fit them. Subscriber details are never in this repository or its logs.

If a source is down, the others still work. If fewer than 20 jobs are found, the run stops and the page from the day before stays online.

`functions/api/count.js` counts visitors and presses of the Apply button. It stores totals per day and nothing about the visitor.

## Sources

- [Himalayas](https://himalayas.app) and [Jobicy](https://jobicy.com), through their public APIs, with a link back to every post.
- The public job boards of companies that hire in Bangladesh (Lever, Greenhouse, Ashby, Workable and Manatal).

Job texts are not stored in this repository. To add a company, add a line to `sources.json`.

## Run it yourself

Python 3.10 or newer, no packages needed.

```
python -m unittest
python collect.py
python build.py
```

Then open `site/index.html`.

Made by [Md. Shahariyar Kabir Shanto](https://shanto070.github.io/portfolio/).
