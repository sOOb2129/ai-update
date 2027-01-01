"""ساخت PDF درس و PDF واژه‌های یک روز Model Internals از days/NNN.json"""
import json, sys, html, argparse, pathlib, re
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("day", type=int)
ap.add_argument("--out", default="out")
ap.add_argument("--font", default=str(pathlib.Path(__file__).parent / "fonts"), help="پوشه‌ی ttf فونت Vazirmatn")
ap.add_argument("--chrome", default="", help="مسیر کروم؛ خالی یعنی کرومیوم خود playwright")
a = ap.parse_args()

base = pathlib.Path(__file__).parent
d = json.load(open(base / f"days/{a.day:03d}.json", encoding="utf-8"))
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
F = pathlib.Path(a.font).resolve().as_uri()
fa = lambda n: str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
e = html.escape

CSS = f"""
@font-face{{font-family:V;src:url('{F}/Vazirmatn-Regular.ttf')}}
@font-face{{font-family:V;font-weight:700;src:url('{F}/Vazirmatn-Bold.ttf')}}
@font-face{{font-family:V;font-weight:500;src:url('{F}/Vazirmatn-Medium.ttf')}}
@page{{size:A4;margin:18mm 17mm 20mm 17mm}}
*{{box-sizing:border-box}}
body{{font-family:V,sans-serif;direction:rtl;color:#1d2430;font-size:11.4pt;line-height:2.0;margin:0}}
code,.ltr{{font-family:'DejaVu Sans Mono',monospace;direction:ltr;unicode-bidi:isolate;font-size:9.5pt;background:#eef1f6;padding:1px 5px;border-radius:4px}}
pre{{direction:ltr;text-align:left;unicode-bidi:isolate;background:#eef1f6;border-radius:8px;padding:8px 12px;margin:0 0 10px;white-space:pre-wrap;word-break:break-all;line-height:1.6;break-inside:avoid}}
pre code{{background:none;padding:0;font-size:8.8pt}}
.hero{{background:#16324f;color:#fff;border-radius:14px;padding:18px 22px 16px;margin-bottom:16px}}
.hero .k{{font-size:9.5pt;opacity:.8}}
.hero h1{{font-size:19pt;margin:4px 0 2px;line-height:1.5}}
.hero .en{{direction:ltr;text-align:right;font-size:10pt;opacity:.75}}
.hero .meta{{margin-top:8px;font-size:9.5pt;display:flex;gap:18px;flex-wrap:wrap}}
.box{{border-radius:12px;padding:12px 18px;margin:12px 0;break-inside:avoid}}
.sum{{background:#f2f6fb;border:1px solid #d5e1ef}}
.sum h3,.note h3{{margin:0 0 4px;font-size:11.5pt}}
.sum ol{{margin:0;padding-right:20px;list-style:persian}}
.lt{{direction:ltr;unicode-bidi:isolate}}
h2{{font-size:14.5pt;color:#16324f;margin:22px 0 0;line-height:1.6;break-after:avoid}}
.h2en{{direction:ltr;text-align:right;color:#7a8696;font-size:9.5pt;margin:0 0 6px;break-after:avoid}}
p{{margin:0 0 10px;text-align:justify}}
.about{{background:#eef6ef;border-right:4px solid #4b8b5a;border-radius:8px;padding:8px 14px;margin:4px 0 12px;font-size:10.6pt;line-height:1.9;break-inside:avoid}}
.about b{{color:#2f6b3d}}
.tn{{direction:rtl;unicode-bidi:isolate;color:#6b5a2e;background:#fbf5e6;font-size:10pt;padding:0 3px;border-radius:3px}}
.note{{background:#fff7e8;border:1px solid #f0d7a6}}
.note .lab{{font-size:9pt;color:#9a6a12}}
.quiz{{break-before:page}}
.quiz h2{{margin-top:0}}
.q{{margin:10px 0;break-inside:avoid}}
.q b{{color:#16324f}}
.ans{{border-top:2px dashed #c9d2de;margin-top:22px;padding-top:10px}}
.vc{{border:1px solid #d9e0ea;border-radius:12px;padding:10px 16px;margin:0 0 10px;break-inside:avoid}}
.vt{{display:flex;justify-content:space-between;align-items:baseline;gap:10px}}
.vt .w{{direction:ltr;font-weight:700;font-size:13pt;color:#16324f;font-family:'DejaVu Sans',sans-serif}}
.vt .ipa{{direction:ltr;color:#6a7686;font-size:10pt;font-family:'DejaVu Sans',sans-serif}}
.vt .fa{{font-weight:700;font-size:12pt}}
.def{{font-size:10.5pt;color:#3b4656}}
.ex{{direction:ltr;text-align:left;font-size:10.3pt;color:#1d2430;font-family:'DejaVu Sans',sans-serif;line-height:1.6;margin-top:4px}}
.extr{{font-size:10pt;color:#5d6878}}
.num{{display:inline-block;min-width:22px;color:#9aa5b4;font-size:9pt}}
"""

FOOT = ("<div style=\"width:100%;font-family:V,sans-serif;font-size:7.5pt;color:#8792a2;direction:rtl;"
        "text-align:center;padding:0 17mm\">ترجمه غیررسمی برای استفاده شخصی از Model Internals نوشته Matt Suiche، "
        "مجوز <span dir=ltr style='unicode-bidi:isolate'>CC BY-NC-SA 4.0</span>، <span dir=ltr style='unicode-bidi:isolate'>book.weightle.ss</span> &nbsp;·&nbsp; صفحه <span class=pageNumber></span></div>")
FOOT = f"<style>@font-face{{font-family:V;src:url('{F}/Vazirmatn-Regular.ttf')}}</style>" + FOOT

def hero(sub):
    return (f"<div class=hero><div class=k>Model Internals · روز {fa(d['day'])} از {fa(d['total'])} · {sub}</div>"
            f"<h1>{e(d['chapter'])}</h1><div class=en>{e(d['chapter_en'])}</div>"
            f"<div class=meta><span>{e(d['parts'])}</span><span>حدود {fa(d['minutes'])} دقیقه مطالعه</span></div></div>")

# درس
L = [hero("درس")]
L.append("<div class='box sum'><h3>خلاصه در سه خط</h3><ol>" + "".join(f"<li>{e(s)}</li>" for s in d["summary"]) + "</ol><div style='font-size:9.5pt;color:#5d6878;margin-top:4px'>متن‌های <span class=tn>[داخل کروشه با این رنگ]</span> توضیح مترجم‌اند، نه حرف نویسنده.</div></div>")
for s in d["sections"]:
    L.append(f"<h2>{e(s['h'])}</h2><div class=h2en>{e(s['en'])}</div>")
    if s.get("about"): L.append(f"<div class=about><b>این بخش درباره‌ی چیست؟ </b>{e(s['about'])}</div>")
    fix = lambda p: re.sub(r'\(([A-Za-z][A-Za-z0-9 .\-]*)\)', r'<span class=lt style="white-space:nowrap">(\1)</span>', p)
    L += [f"<p>{fix(p)}</p>" for p in s["body"]]  # body may contain <code>
L.append(f"<div class='box note'><div class=lab>یادداشت مترجم · از متن کتاب نیست</div><p style='margin:0'>{e(d['note'])}</p></div>")
L.append("<div class=quiz><h2>سؤال‌های مرور</h2>")
L += [f"<div class=q><b>{fa(i)}. </b>{e(q['q'])}</div>" for i, q in enumerate(d["quiz"], 1)]
L.append("<div class=ans><b>جواب‌ها</b>")
L += [f"<div class=q><b>{fa(i)}. </b>{e(q['a'])}</div>" for i, q in enumerate(d["quiz"], 1)]
L.append("</div></div>")

# واژه‌ها
V = [hero("واژه‌ها")]
for i, (w, ipa, faw, df, ex, extr) in enumerate(d["vocab"], 1):
    V.append(f"<div class=vc><div class=vt><span class=fa><span class=num>{fa(i)}</span>{e(faw)}</span>"
             f"<span dir=ltr style='unicode-bidi:isolate'><span class=w>{e(w)}</span> &nbsp;<span class=ipa>/{e(ipa)}/</span></span></div>"
             f"<div class=def>{e(df)}</div><div class=ex>{e(ex)}</div><div class=extr>{e(extr)}</div></div>")
rev = d.get("review") or []
V.append("<div class='box sum'><h3>مرور واژه‌های روزهای قبل</h3>" +
         ("".join(f"<div><span class=ltr>{e(w)}</span> ← {e(m)}</div>" for w, m in rev) if rev else
          "<div>مرور از روز دوم شروع می‌شود.</div>") + "</div>")

def page(body): return f"<!doctype html><html lang=fa dir=rtl><meta charset=utf-8><style>{CSS}</style><body>{''.join(body)}</body></html>"

names = {"lesson": f"Model-Internals-Day-{a.day:03d}-Lesson.pdf", "vocab": f"Model-Internals-Day-{a.day:03d}-Vocab.pdf"}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=a.chrome) if a.chrome else pw.chromium.launch()
    for key, body in (("lesson", L), ("vocab", V)):
        hp = out / f"{key}.html"; hp.write_text(page(body), encoding="utf-8")
        pg = b.new_page(); pg.goto(hp.resolve().as_uri()); pg.wait_for_timeout(400)
        pg.pdf(path=str(out / names[key]), format="A4", print_background=True, display_header_footer=True,
               header_template="<span></span>", footer_template=FOOT,
               margin={"top": "18mm", "bottom": "20mm", "left": "17mm", "right": "17mm"})
    b.close()
cap = {"lesson": "درس", "vocab": "واژه‌ها"}
for key, n in names.items():
    (out / n).with_suffix(".txt").write_text(f"Model Internals · روز {fa(d['day'])} از {fa(d['total'])} · {cap[key]}\n{d['chapter']}", encoding="utf-8")
print(*[out / n for n in names.values()], sep="\n")
