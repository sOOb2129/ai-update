"""کد اول: یک صفحهٔ سایت را به PDF تبدیل می‌کند.

نمونه‌ها:
  python scripts/make_pdf.py ai                      آخرین شمارهٔ AI Update
  python scripts/make_pdf.py tax                     آخرین نکتهٔ مالیاتی
  python scripts/make_pdf.py tax T6-03               یک نکتهٔ مشخص
  python scripts/make_pdf.py ai --base https://soob2129.github.io/ai-update/

بدون --base، صفحه از فایل‌های همین پوشه ساخته می‌شود و منتظر به‌روز شدن سایت نمی‌ماند.
کنار هر PDF یک فایل .txt هم ساخته می‌شود که متن زیر پیام تلگرام است.
"""
import argparse
import functools
import http.server
import json
import threading
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://soob2129.github.io/ai-update/"
CSS = """
@page{size:A4;margin:11mm}
html{zoom:ZOOM}
nav,#step,.mark,.pn,#prog,#mapbox,.opts,.why{display:none!important}
body{overflow:visible;width:100%}
/* همهٔ بخش‌ها از دو طرف یک لبه دارند تا صفحه متقارن باشد. */
header,main>*,.issue section,footer{padding:16px 22px!important}
header>*,main>*>*,section>*,footer>*{max-width:none!important}
p{max-width:none!important;orphans:3;widows:3}
header{margin-bottom:10px}
main>.issue{padding:0!important}
.pics img{height:64px;width:auto;max-width:100%;margin-inline:auto}
.pics a{padding-bottom:0!important}
.issue section+section{break-before:page}
.issue ol li{padding-bottom:13px}
.res{margin-top:18px!important}.src{margin-top:12px!important}
.sec{padding-top:16px!important}
#item ol,.list{list-style-type:persian}
h1,h2,h3{break-after:avoid}
.id,.quiz,.sum,.pt,.res,.row,.law,li,.flow,.scr,.two,.news,.ask,table{break-inside:avoid}
.mt>h3{margin-top:20px!important}.flow{grid-template-columns:repeat(5,1fr)!important}
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as reply:
        return json.load(reply)


def pick(items, wanted, order):
    items = sorted(items, key=lambda x: x[order], reverse=True)
    if not wanted:
        return items[0]
    for item in items:
        if item["id"] == wanted:
            return item
    raise SystemExit(f"شماره‌ای با شناسهٔ {wanted} پیدا نشد.")


def plan(kind, wanted, base):
    """نشانی صفحه، عنصری که باید دیده شود، نام فایل، متن پیام و جواب سؤال‌ها."""
    if kind == "ai":
        issue = pick(fetch(base + "issues.json"), wanted, "id")
        lines = [f"AI Update، {issue['date']}", ""]
        if issue.get("type") == "method":
            card = issue["cards"][0]
            lines += [card["title"], "", card["short"]]
        else:
            lines += [f"• {c['name']}: {c['short']}" for c in issue["cards"]]
        lines += ["", f"{SITE}#d-{issue['id']}"]
        return f"{base}#d-{issue['id']}", ".issue section", f"ai-update-{issue['id']}", lines, []
    tip = pick(fetch(base + "tax/index.json"), wanted, "day")
    week = tip["type"] == "week"
    name = "مرور هفته" if week else f"نکته مالیاتی {tip['id']}"
    lines = [f"{name}، {tip['date']}", "", tip["title"], "", tip["rule"], "", f"{SITE}tax/#{tip['id']}"]
    if week:
        quiz = fetch(f"{base}tax/items/{tip['id']}.json")["quiz"]
        answers = [f"{q['o'][q['a']]}. {q['why']}" for q in quiz]
    else:
        answers = [f"{'درست' if tip['a'] else 'غلط'}. {tip['why']}"]
    return f"{base}tax/#{tip['id']}", "#item .quiz", f"tax-{tip['id']}", lines, answers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["ai", "tax"])
    parser.add_argument("id", nargs="?", default="")
    parser.add_argument("--base", default="", help="نشانی سایت؛ خالی یعنی فایل‌های همین پوشه")
    parser.add_argument("--out", default="pdf")
    args = parser.parse_args()

    base = args.base.rstrip("/") + "/" if args.base else serve()
    url, ready, name, lines, answers = plan(args.kind, args.id, base)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1000, "height": 1400}, color_scheme="light")
        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_selector(ready, timeout=30000)
        page.evaluate(
            """answers => {
              // گزینه‌های چهارجوابی در PDF دکمه نیستند، پس به متن تبدیل می‌شوند.
              document.querySelectorAll('#item .quiz').forEach(q => {
                const o = [...q.querySelectorAll('.opts button')].map(b => b.textContent);
                const p = document.createElement('div');
                p.textContent = o.join(' / ');
                q.append(p);
              });
              if (!answers.length) return;
              const box = document.createElement('div');
              box.className = 'sec';
              const h = document.createElement('h2');
              h.textContent = answers.length > 1 ? 'جواب سؤال‌ها' : 'جواب سؤال';
              const list = document.createElement('ol');
              list.append(...answers.map(a => Object.assign(document.createElement('li'), {textContent: a})));
              box.append(h, list);
              document.querySelector('#item').append(box);
            }""",
            answers,
        )
        page.add_style_tag(content=CSS.replace("ZOOM", "0.74" if args.kind == "ai" else "0.82"))
        page.evaluate("document.fonts.ready.then(() => true)")
        pdf = out / f"{name}.pdf"
        # از scale استفاده نشود: در صفحهٔ راست‌به‌چپ محتوا را جابه‌جا می‌کند و می‌بُرد.
        page.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True)
        browser.close()

    pdf.with_suffix(".txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"{pdf} ساخته شد ({pdf.stat().st_size // 1024} کیلوبایت)")


if __name__ == "__main__":
    main()
