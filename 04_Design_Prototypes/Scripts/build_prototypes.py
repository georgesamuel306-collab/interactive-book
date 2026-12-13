"""Design prototypes for the lesson 'خيمة الاجتماع'.

Content is read from the extracted document model (never rewritten).
Three design systems render the same blocks:
  A  textbook  - section ribbons, numbered badges, icon cards (pattern from the Science textbook)
  B  editorial - typographic, hairline rules, almost no boxes (pattern from the Arabic standards: restraint)
  C  visual    - diagram-led: tabernacle plan and journey timeline drawn from the lesson's own tables
"""
import glob
import html
import json
import sys
from pathlib import Path

from weasyprint import HTML

MODEL = glob.glob("/home/claude/work/p2/EducationalBook/workspace/extracted/DOC_001*/document_model.json")[0]
OUT = Path("/home/claude/work/proto")
OUT.mkdir(parents=True, exist_ok=True)
E = lambda s: html.escape(s or "", quote=True)

# ---------------------------------------------------------------- content blocks
def build_blocks():
    els = json.load(open(MODEL, encoding="utf-8"))["elements"]
    blocks, buf = [], None
    title = None

    def flush():
        nonlocal buf
        if buf:
            blocks.append(("ul", buf))
            buf = None

    for i, el in enumerate(els):
        t = el["type"]
        if t == "list_item":
            buf = buf or []
            buf.append(el["text"])
            continue
        flush()
        if t == "heading":
            if i == 0 and el.get("level") == 1:
                title = el["text"]
            elif el.get("level") == 1:
                blocks.append(("h1", el["text"]))
            else:
                blocks.append(("h2", el["text"]))
        elif t == "paragraph":
            if el.get("text", "").strip():
                blocks.append(("p", el["text"]))
        elif t == "table":
            cells = el["cells"]
            ncols = el["columns"]
            if ncols == 2 and el["rows"] == 1:
                # layout box: first cell empty, text in second
                txt = cells[0][1]["text"] if cells[0][0]["text"] == "" else cells[0][0]["text"]
                lines = [l for l in txt.split("\n") if l.strip()]
                kind = "box"
                if lines and lines[0].startswith("مصطلحات"):
                    kind = "terms"
                elif lines and lines[0].startswith("الرسالة"):
                    kind = "final"
                blocks.append((kind, lines))
            else:
                rows = [[c["text"] for c in sorted(r, key=lambda c: c["col"])] for r in cells]
                blocks.append(("table", rows, el.get("has_header_row", False)))
        elif t == "text_box" or t == "unsupported":
            pass
    flush()
    return title, blocks


# ---------------------------------------------------------------- shared svg pieces
TENT = """<svg viewBox="0 0 220 150" class="tent" aria-hidden="true">
<polygon points="110,10 205,140 15,140" fill="currentColor" opacity=".18"/>
<polygon points="110,10 205,140 110,140" fill="currentColor" opacity=".28"/>
<polygon points="110,62 138,140 82,140" fill="currentColor" opacity=".75"/>
<line x1="8" y1="140" x2="212" y2="140" stroke="currentColor" stroke-width="3"/>
</svg>"""

PLAN_SVG = """<svg viewBox="0 0 400 230" class="planbg" aria-hidden="true">
<rect x="20" y="20" width="360" height="190" rx="4" fill="#F6EBD0" stroke="#1F5F5B" stroke-width="2"/>
<rect x="378" y="92" width="6" height="46" fill="#1F5F5B"/>
<rect x="60" y="80" width="170" height="70" fill="#CFE8E2" stroke="#1F5F5B" stroke-width="2"/>
<rect x="60" y="80" width="57" height="70" fill="#2A8C82"/>
<line x1="117" y1="80" x2="117" y2="150" stroke="#E76F51" stroke-width="3"/>
<rect x="76" y="103" width="26" height="24" fill="#E9C46A" stroke="#7A5B12"/>
<circle cx="150" cy="104" r="6" fill="#E76F51"/>
<rect x="158" y="124" width="16" height="10" fill="#E76F51"/>
<rect x="98" y="108" width="10" height="10" fill="#E76F51" transform="rotate(45 103 113)"/>
<rect x="315" y="125" width="30" height="30" fill="#D65A31"/>
<circle cx="285" cy="140" r="14" fill="#3F7FB0"/>
<g font-family="Tajawal" font-size="11" font-weight="700" text-anchor="middle" fill="#fff">
<circle cx="330" cy="72" r="9" fill="#1F5F5B"/><text x="330" y="76">1</text>
<circle cx="290" cy="110" r="9" fill="#1F5F5B"/><text x="290" y="114">2</text>
<circle cx="150" cy="84" r="9" fill="#1F5F5B"/><text x="150" y="88">3</text>
<circle cx="192" cy="134" r="9" fill="#1F5F5B"/><text x="192" y="138">4</text>
<circle cx="128" cy="94" r="9" fill="#1F5F5B"/><text x="128" y="98">5</text>
<circle cx="117" cy="62" r="9" fill="#E76F51"/><text x="117" y="66">6</text>
<circle cx="89" cy="90" r="9" fill="#7A5B12"/><text x="89" y="94">7</text>
</g>
</svg>"""

PLAN_LABELS = [  # (x, y, text, css-class) in SVG units of the 400x230 plan
    (115, 38, "الدار الخارجية", "zone"),
    (88, 143, "قدس<br>الأقداس", "inner"),
    (175, 70, "القدس", "inner2"),
    (360, 200, "المدخل", "small"),
]


def plan_html():
    labels = "".join(
        f'<div class="lbl {c}" style="left:{x/400*100:.2f}%;top:{y/230*100:.2f}%">{t}</div>'
        for x, y, t, c in PLAN_LABELS)
    return f'<div class="planwrap">{PLAN_SVG}{labels}</div>'

PLAN_LEGEND = ["مذبح المحرقة", "المرحضة", "المنارة الذهبية", "مائدة خبز الوجوه",
               "مذبح البخور", "الحجاب", "تابوت العهد"]

STOPS = ["سيناء", "البرية", "الجلجال", "شيلوه", "نوب", "جبعون", "مدينة داود", "الهيكل"]


def timeline_svg():
    stops = "".join(
        f'<div class="stop"><span class="nm {"up" if i % 2 == 0 else "down"}">{E(n)}</span>'
        f'<span class="dot {"end" if i in (0, len(STOPS) - 1) else ""}"></span></div>'
        for i, n in enumerate(STOPS))
    return f'<div class="tl"><div class="tlline"></div><div class="tlrow">{stops}</div></div>'


# ---------------------------------------------------------------- renderers
def render_body(blocks, theme):
    out = []
    section_no = 0
    for b in blocks:
        k = b[0]
        if k == "h1":
            section_no += 1
            out.append(f'<h1 class="s{section_no % 4}"><span class="badge">{section_no}</span>{E(b[1])}</h1>')
        elif k == "h2":
            out.append(f'<h2>{E(b[1])}</h2>')
        elif k == "p":
            out.append(f'<p>{E(b[1])}</p>')
        elif k == "ul":
            items = "".join(f"<li>{E(x)}</li>" for x in b[1])
            out.append(f'<ul>{items}</ul>')
        elif k == "table":
            rows, hdr = b[1], b[2]
            trs = []
            for r_i, r in enumerate(rows):
                tag = "th" if (hdr and r_i == 0) else "td"
                trs.append("<tr>" + "".join(f"<{tag}>{E(c)}</{tag}>" for c in r) + "</tr>")
            out.append(f'<table>{"".join(trs)}</table>')
        elif k == "box":
            head, rest = b[1][0], b[1][1:]
            body = "".join(f"<p>{E(x)}</p>" for x in rest)
            out.append(f'<div class="quote">{TENT if False else ""}<div class="qlabel">{E(head)}</div>{body}</div>')
        elif k == "terms":
            head, rest = b[1][0], b[1][1:]
            items = "".join(f'<div class="term">{E(x)}</div>' for x in rest)
            out.append(f'<div class="terms"><div class="thead">{E(head)}</div>{items}</div>')
        elif k == "final":
            head, rest = b[1][0], b[1][1:]
            body = "".join(f"<p>{E(x)}</p>" for x in rest)
            out.append(f'<div class="final"><div class="qlabel">{E(head)}</div>{body}</div>')
        # after the 'رابعًا' table we place the diagram in theme C only
        if theme == "C" and k == "table" and any("مذبح المحرقة" in c for r in b[1] for c in r) is False:
            pass
    return "".join(out)


def page_html(theme, title, blocks):
    body = render_body(blocks, theme)
    # theme-specific insertions
    if theme == "C":
        # diagram after the 'تفاصيل الخيمة' section table, timeline after the journey table
        body = body.replace('<h1 class="s2"><span class="badge">4</span>',
                            '<h1 class="s2"><span class="badge">4</span>', 1)
    opener = {
        "A": f'<section class="opener"><div class="tentbox">{TENT}</div><h1 class="title">{E(title)}</h1>'
             '</section>',
        "B": f'<section class="opener"><div class="kick"></div><h1 class="title">{E(title)}</h1></section>',
        "C": f'<section class="opener"><div class="tentbox">{TENT}</div><h1 class="title">{E(title)}</h1>'
             '</section>',
    }[theme]
    # the verse/objectives come after the opener; body already starts with 'ربنا قال...' paragraph
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>{E(title)} — {theme}</title><style>{CSS[theme]}</style></head>
<body class="theme-{theme}">{opener}<main>{body}</main></body></html>"""


# ---------------------------------------------------------------- themes
COMMON = """
@page { size: 200mm 270mm; margin: 22mm 18mm 24mm 18mm;
  @bottom-center { content: counter(page); font-family: Tajawal; font-size: 10pt; color: #7a8590; }
}
@page :first { margin: 0; @bottom-center { content: none; } }
* { box-sizing: border-box; }
html { direction: rtl; }
body { font-family: Tajawal; font-size: 12.5pt; line-height: 1.95; margin: 0; }
p { margin: 0 0 3.2mm; text-align: justify; }
h1 { page-break-after: avoid; }
h2 { page-break-after: avoid; }
table { width: 100%; border-collapse: collapse; font-size: 10.5pt; line-height: 1.6; margin: 3mm 0 5mm;
  page-break-inside: avoid; }
th, td { padding: 2.2mm 2.4mm; text-align: right; vertical-align: top; }
ul { margin: 0 0 3mm; padding-right: 6mm; }
li { margin-bottom: 1.6mm; }
.opener { page: opener; }
main { display: block; }
"""

CSS = {}
CSS["A"] = COMMON + """
@page { @top-center { content: "خيمة الاجتماع"; font-size: 9.5pt; color: #5b6b7a; } }
@page :first { @top-center { content: none; } }
:root { --blue:#1F6FB5; --orange:#F26B38; --cream:#FFF6E5; --ink:#1B2A3A; --sky:#EAF3FB; }
body { color: var(--ink); }
.opener { height: 262mm; margin: -0mm; background: linear-gradient(160deg,#EAF3FB 0%,#fff 70%);
  padding: 20mm 18mm 0; break-after: page; position: relative; }
.opener .tentbox { color: var(--blue); text-align: center; margin: 14mm 0 6mm; }
.opener .tent { width: 64mm; height: auto; display: inline-block; }
.opener .title { background: var(--blue); color:#fff; font-size: 32pt; padding: 7mm 10mm; margin: 12mm 0 4mm;
  border-radius: 3mm; text-align: center; }
.opener .sub { text-align:center; color: var(--orange); font-weight:700; font-size: 13pt; }
h1 { display: block; background: var(--blue); color: #fff; font-size: 18pt; font-weight: 700;
  padding: 3.2mm 6mm; margin: 9mm 0 5mm; border-radius: 1.6mm; position: relative; }
h1 .badge { display:inline-block; background: var(--orange); color:#fff; border-radius: 50%; width: 8mm; height: 8mm;
  line-height: 8mm; text-align:center; font-size: 12pt; margin-left: 3mm; }
h1.s1 { background: #2C86C8; } h1.s2 { background: #1F6FB5; } h1.s3 { background:#2A5FA0; } h1.s0 { background:#1E5488; }
h2 { font-size: 14.5pt; color: var(--blue); font-weight: 700; margin: 6mm 0 3mm; padding-right: 3mm;
  border-right: 2.2mm solid var(--orange); }
ul { list-style: none; }
li { position: relative; padding-right: 5mm; }
li::before { content: ""; position: absolute; right: 0; top: .72em; width: 2.2mm; height: 2.2mm;
  border-radius: 50%; background: var(--orange); }
table { border: 0; }
th { background: var(--blue); color:#fff; font-weight:700; }
td { border-bottom: .3mm solid #D3E3F0; }
tr:nth-child(even) td { background: var(--sky); }
.quote { background: var(--cream); border: .4mm solid #F2C078; border-radius: 3mm; padding: 4mm 6mm; margin: 5mm 0;
  page-break-inside: avoid; }
.quote .qlabel { color: var(--orange); font-weight: 700; margin-bottom: 2mm; }
.quote p { font-size: 14pt; font-weight: 700; color: var(--ink); text-align: center; margin: 0; line-height: 1.9; }
.terms { background: #fff; border: .6mm dashed #8FB8DA; border-radius: 3mm; padding: 4mm 6mm; margin: 5mm 0;
  page-break-inside: avoid; }
.terms .thead { font-weight:700; color: var(--blue); font-size: 13pt; margin-bottom: 2mm; }
.terms .term { border-bottom: .3mm dotted #8FB8DA; padding: 1.5mm 0; }
.final { background: linear-gradient(90deg,#1F6FB5,#2C86C8); color:#fff; border-radius: 3mm; padding: 5mm 7mm;
  margin: 6mm 0; page-break-inside: avoid; }
.final .qlabel { font-weight:700; color:#FFD59A; margin-bottom: 2mm; }
.final p { margin:0; }
"""

CSS["B"] = COMMON + """
@page { @top-center { content: "خيمة الاجتماع"; font-size: 9pt; color: #8a8a8a; letter-spacing: .02em; } }
@page :first { @top-center { content: none; } }
:root { --ink:#222; --accent:#9C4A2F; --rule:#cfc7bb; }
body { color: var(--ink); font-size: 12pt; line-height: 2.05; }
.opener { height: 262mm; padding: 62mm 14mm 0; break-after: page; text-align: center; }
.opener .kick { width: 24mm; height: .5mm; background: var(--accent); margin: 0 auto 10mm; }
.opener .title { font-family: Amiri; font-weight: 700; font-size: 42pt; line-height: 1.5; margin: 0; }
h1 { font-family: Amiri; font-weight: 700; font-size: 22pt; margin: 14mm 0 5mm; padding-bottom: 2.5mm;
  border-bottom: .3mm solid var(--rule); line-height: 1.5; }
h1 .badge { display: none; }
h2 { font-family: Amiri; font-weight: 700; font-size: 16pt; color: var(--accent); margin: 7mm 0 2.5mm; }
ul { list-style: none; padding-right: 0; }
li { padding-right: 7mm; position: relative; }
li::before { content: "—"; position: absolute; right: 0; color: var(--accent); }
table { border-top: .8mm solid var(--ink); border-bottom: .4mm solid var(--ink); }
th { font-weight: 700; border-bottom: .3mm solid var(--ink); padding-top: 2mm; }
td { border-bottom: .2mm solid var(--rule); }
.quote { text-align: center; margin: 7mm 6mm; padding: 5mm 0; border-top: .3mm solid var(--rule);
  border-bottom: .3mm solid var(--rule); page-break-inside: avoid; }
.quote .qlabel { font-size: 10pt; color: var(--accent); letter-spacing: .04em; margin-bottom: 2mm; }
.quote p { font-family: Amiri; font-size: 16pt; line-height: 1.9; margin: 0; text-align: center; }
.terms { margin: 6mm 0; page-break-inside: avoid; }
.terms .thead { font-family: Amiri; font-weight: 700; font-size: 15pt; margin-bottom: 1.5mm; color: var(--accent); }
.terms .term { font-size: 11.5pt; line-height: 1.8; }
.final { margin: 8mm 0 0; padding-top: 4mm; border-top: .8mm solid var(--ink); page-break-inside: avoid; }
.final .qlabel { font-family: Amiri; font-weight: 700; font-size: 15pt; margin-bottom: 2mm; }
.final p { margin: 0; font-size: 12pt; }
"""

CSS["C"] = COMMON + """
@page { @top-left { content: "خيمة الاجتماع"; font-size: 9pt; color: #1F5F5B; } }
@page :first { @top-left { content: none; } }
:root { --teal:#1F5F5B; --sea:#2A8C82; --sand:#F6EBD0; --coral:#E76F51; --gold:#E9C46A; --ink:#1D2B2E; }
body { color: var(--ink); font-size: 12pt; line-height: 1.85; }
.opener { height: 262mm; background: var(--teal); color:#fff; padding: 22mm 18mm 0; break-after: page; }
.opener .tentbox { color: var(--gold); text-align: center; margin: 14mm 0 4mm; }
.opener .tent { width: 60mm; height: auto; display: inline-block; }
.opener .title { font-size: 34pt; text-align: center; margin: 10mm 0 3mm; }
.opener .sub { text-align: center; color: var(--gold); font-size: 12.5pt; }
.planwrap { position: relative; width: 100%; margin: 3mm 0 1mm; }
.planwrap .planbg { width: 100%; display: block; }
.planwrap .lbl { position: absolute; transform: translate(-50%, -50%); white-space: nowrap; font-weight: 700;
  font-size: 10.5pt; line-height: 1.25; text-align: center; color: #1F5F5B; }
.planwrap .lbl.inner { color: #fff; font-size: 9.5pt; }
.planwrap .lbl.inner2 { color: #1F5F5B; }
.planwrap .lbl.zone { font-size: 11.5pt; }
.planwrap .lbl.small { font-size: 9.5pt; font-weight: 400; }
.tl { position: relative; height: 34mm; margin: 3mm 0 2mm; }
.tl .tlline { position: absolute; top: 50%; left: 5%; right: 5%; height: 1.2mm; margin-top: -.6mm; background: #1F5F5B; }
.tl .tlrow { position: relative; display: flex; justify-content: space-between; height: 100%; }
.tl .stop { position: relative; width: 12%; height: 100%; }
.tl .dot { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: 4.4mm; height: 4.4mm;
  border-radius: 50%; background: #2A8C82; border: .8mm solid #fff; }
.tl .dot.end { background: #E76F51; }
.tl .nm { position: absolute; left: 50%; transform: translateX(-50%); white-space: nowrap; font-weight: 700;
  font-size: 10.5pt; color: #1D2B2E; }
.tl .nm.up { top: 0; } .tl .nm.down { bottom: 0; }
h1 { font-size: 19pt; font-weight: 700; color:#fff; background: var(--teal); padding: 3.5mm 6mm; margin: 10mm -2mm 5mm;
  border-radius: 0 0 0 0; position: relative; }
h1 .badge { display:inline-block; background: var(--gold); color: var(--teal); border-radius: 2mm;
  padding: 0 2.4mm; margin-left: 3mm; font-size: 14pt; line-height: 1.7; }
h1.s1 { background: var(--sea); } h1.s2 { background: #3F7FB0; } h1.s3 { background: #B5523A; } h1.s0 { background: var(--teal); }
h2 { font-size: 14pt; color: var(--teal); font-weight: 700; margin: 6mm 0 3mm; padding-right: 4mm;
  border-right: 1.6mm solid var(--coral); }
ul { list-style: square; }
li::marker { color: var(--coral); }
table { border: 0; }
th { background: var(--sea); color:#fff; font-weight: 700; }
tr:nth-child(odd) td { background: #FBF6EA; }
.quote { background: var(--coral); color:#fff; border-radius: 2mm; padding: 4mm 6mm; margin: 5mm 0;
  page-break-inside: avoid; }
.quote .qlabel { font-weight: 700; color: var(--gold); margin-bottom: 1.5mm; }
.quote p { margin: 0; font-size: 13.5pt; font-weight: 700; line-height: 1.85; }
.terms { background: var(--sand); border-radius: 2mm; padding: 4mm 6mm; margin: 5mm 0; page-break-inside: avoid; }
.terms .thead { font-weight:700; color: var(--teal); font-size: 13pt; margin-bottom: 1.5mm; }
.terms .term { padding: .8mm 0; border-bottom: .2mm solid #E4D4A8; }
.final { background: var(--gold); border-radius: 2mm; padding: 5mm 7mm; margin: 7mm 0; page-break-inside: avoid; }
.final .qlabel { font-weight:700; color: var(--teal); font-size: 13pt; margin-bottom: 1.5mm; }
.final p { margin: 0; color: var(--ink); }
"""


def build(theme):
    title, blocks = build_blocks()
    doc = page_html(theme, title, blocks)
    # Diagram + timeline placement for theme C: plan right after the section 4 'رابعًا' paragraph,
    # timeline right after the journey table in section 3.
    if theme == "C":
        doc = doc.replace("القدس بيمثل صحن الكنيسة دلوقتي، وقدس الأقداس بيمثل الهيكل.</p>",
                          "القدس بيمثل صحن الكنيسة دلوقتي، وقدس الأقداس بيمثل الهيكل.</p>"
                          f'<figure>{plan_html()}<figcaption class="legend">' +
                          " · ".join(f"<b>{i+1}</b> {E(n)}" for i, n in enumerate(PLAN_LEGEND)) +
                          "</figcaption></figure>", 1)
        doc = doc.replace('<h1 class="s2"><span class="badge">3</span>',
                          '<h1 class="s2"><span class="badge">3</span>', 1)
        marker = "رحلة الخيمة من سيناء للهيكل"  # not a heading in the source; table follows h2 with this text
        doc = doc.replace("<h2>رحلة الخيمة من سيناء للهيكل</h2>",
                          "<h2>رحلة الخيمة من سيناء للهيكل</h2>" + f'<figure>{timeline_svg()}</figure>', 1)
    out = OUT / f"proto_{theme}.html"
    out.write_text(doc, encoding="utf-8")
    pdf = OUT / f"proto_{theme}.pdf"
    HTML(string=doc, base_url=str(OUT)).write_pdf(str(pdf))
    return pdf


if __name__ == "__main__":
    themes = sys.argv[1:] or ["A", "B", "C"]
    for t in themes:
        p = build(t)
        print("built", p)
