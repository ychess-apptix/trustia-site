"""Build the Trustia Partners site.

Reads the homepage content draft (content/source.txt, extracted from the
client's Word file) and the approved top page (content/top.html, design v3
built from wireframe B), and writes every page of the static site to the
repository root.

    python tools/build.py

Facts still to be confirmed in the draft (●●) are kept and highlighted.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
BASE_URL = "https://ychess-apptix.github.io/trustia-site/"
# Preview site: keep search engines out until the facts (●●) are confirmed.
NOINDEX = True
# Form endpoint (e.g. Formspree). Empty = preview mode, no data is sent.
FORM_ENDPOINT = ""

COMPANY = "トラスティアパートナーズ株式会社"
ADDRESS = "〒000-0000 ●●県●●市●●町0-0 ●●ビル0階"
TEL = "00-0000-0000"

ARROW = '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M1 7h12M8 2l5 5-5 5"/></svg>'

SERVICES = [
    # slug, heading key in the draft, short name, English name, concept pair, top-page sub line
    ("accounting", "経理・会計代行サービス", "経理・会計代行", "Accounting Outsourcing", "Bookkeeping < Management Support",
     "記帳代行・月次決算・クラウド会計導入 ／ 申告は提携税理士と連携"),
    ("startup", "創業支援・会社設立サポート", "創業支援・会社設立", "Startup Support", "Start-up < Start-line",
     "設立手続き・創業融資・補助金 ／ 登記は提携司法書士と連携"),
    ("advisory", "財務・経営コンサルティング", "財務・経営コンサルティング", "Financial & Management Advisory", "Data < Decision",
     "資金繰り改善・財務分析・事業承継 ／ 社外CFO"),
    ("online", "オンライン経理・財務顧問サービス", "オンライン経理・財務顧問", "Online Advisory", "Anywhere, Anytime",
     "ライト／スタンダード／プレミアム ／ 財務健康診断"),
    ("permits", "許認可申請・法務書類サポート", "許認可申請・法務書類", "Licensing & Legal Documents", "Compliance = Foundation",
     "建設業・飲食業・古物商など ／ 申請は提携行政書士と連携"),
]
DIVISION_TO_SERVICE = {
    "経理・会計サポート事業部": "accounting", "創業支援事業部": "startup", "コンサルティング事業部": "advisory",
    "オンラインサービス事業部": "online", "法務サポート事業部": "permits",
}

# ---------------------------------------------------------------- content


def load() -> list[tuple[str, str]]:
    kinds = {"Heading1": "h1", "Heading2": "h2", "Heading3": "h3", "ListParagraph": "li"}
    out = []
    for raw in (CONTENT / "source.txt").read_text("utf-8").splitlines():
        m = re.match(r"\[(\w+)\] (.*)", raw)
        kind, text = (kinds.get(m.group(1), "p"), m.group(2)) if m else ("p", raw)
        text = text.strip()
        if text and not text.startswith("【写真"):
            out.append((kind, text))
    return out


ITEMS = load()


def section(h2_prefix: str) -> list[tuple[str, str]]:
    """Items under the Heading2 that starts with h2_prefix, up to the next h1/h2."""
    start = next(i for i, (k, t) in enumerate(ITEMS) if k == "h2" and t.startswith(h2_prefix))
    out = []
    for k, t in ITEMS[start + 1:]:
        if k in ("h1", "h2"):
            break
        out.append((k, t))
    return out


def by_h3(items) -> dict[str, list[tuple[str, str]]]:
    groups: dict[str, list] = {"": []}
    cur = ""
    for k, t in items:
        if k == "h3":
            cur = t
            groups[cur] = []
        else:
            groups[cur].append((k, t))
    return groups


def find(groups: dict, prefix: str) -> list[tuple[str, str]]:
    return next(v for k, v in groups.items() if k.startswith(prefix))


def texts(items, kind=None) -> list[str]:
    return [t for k, t in items if kind is None or k == kind]


# ---------------------------------------------------------------- text helpers

NOTE = re.compile(r"\s*[(（]?※[^)）]*[)）]?")


def fmt(t: str) -> str:
    """Escape, drop the drafting notes (※…ください) and highlight ●● placeholders."""
    t = NOTE.sub("", t).strip()
    t = jp_punct(html.escape(t, quote=False))
    return re.sub(r"(●+)", r'<span class="tbd">\1</span>', t)


_JC = "\u3040-\u30ff\u3400-\u9fff"


def jp_punct(t: str) -> str:
    """Full-width brackets, ? and ! in Japanese text; English and times are left alone."""
    t = re.sub(rf"\(([^()]*[{_JC}][^()]*)\)", r"（\1）", t)
    t = re.sub(rf"(?<=[{_JC}）」])\?", "？", t)
    return re.sub(rf"(?<=[{_JC}])!", "！", t)


def plain(t: str) -> str:
    return NOTE.sub("", t).strip()


def split_dash(t: str) -> tuple[str, str]:
    a, _, b = t.partition("―")
    return a.strip(), b.strip()


def pair(t: str) -> str:
    m = re.match(r"^(.+?)\s*([<=×,])\s*(.+)$", t)
    if not m:
        return html.escape(t)
    a, op, b = m.groups()
    if op == ",":
        return f"{html.escape(a)}<i>,</i> {html.escape(b)}"
    return f"{html.escape(a)} <i>{html.escape(op)}</i> {html.escape(b)}"


def strip_num(t: str) -> str:
    return re.sub(r"^(理由|事例|職種)\d+[:：]", "", t).strip()


# ---------------------------------------------------------------- layout


def head(title: str, desc: str, path: str, rel: str, extra: str = "") -> str:
    full = f"{title}｜{COMPANY}" if title else f"{COMPANY}｜信頼を、経営の力に。"
    robots = '<meta name="robots" content="noindex">\n' if NOINDEX else ""
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full)}</title>
<meta name="description" content="{html.escape(plain(desc))}">
{robots}<link rel="canonical" href="{BASE_URL}{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{COMPANY}">
<meta property="og:title" content="{html.escape(full)}">
<meta property="og:description" content="{html.escape(plain(desc))}">
<meta property="og:url" content="{BASE_URL}{path}">
<meta name="theme-color" content="#213B70">
<link rel="icon" href="{rel}logo/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{rel}logo/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&family=Noto+Serif+JP:wght@700&family=Outfit:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel}assets/site.css">
<script>document.documentElement.classList.add('js')</script>
{extra}</head>
<body>
"""


NAV = [("お悩みから探す", "#needs"), ("サービス", "services/"), ("企業情報", "company/"), ("よくある質問", "faq/"), ("採用情報", "recruit/")]

MENU_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M3 7h18M3 12h18M3 17h18"/></svg>'


def drawer(rel: str) -> str:
    svc = "".join(f'<a href="{rel}services/{s[0]}/">{s[2]}</a>' for s in SERVICES)
    return f"""<div class="drawer" id="drawer" aria-label="サイトメニュー">
  <div class="grp"><a href="{rel}">トップ</a></div>
  <div class="grp"><a href="{rel}services/">サービス</a><div>{svc}</div></div>
  <div class="grp"><a href="{rel}company/">企業情報</a><div><a href="{rel}company/">事業部</a><a href="{rel}company/message/">トップメッセージ</a><a href="{rel}company/overview/">会社概要</a></div></div>
  <div class="grp"><a href="{rel}faq/">よくある質問</a></div>
  <div class="grp"><a href="{rel}news/">お知らせ</a></div>
  <div class="grp"><a href="{rel}recruit/">採用情報</a></div>
  <a class="btn btn-shu" href="{rel}contact/">無料相談のご予約 <span class="ar" aria-hidden="true">→</span></a>
</div>"""


def header(rel: str, current: str = "") -> str:
    links = []
    for label, href in NAV:
        url = rel + href if not href.startswith("#") else (rel or "./") + href
        cur = ' aria-current="page"' if current and href.startswith(current) else ""
        links.append(f'<a href="{url}"{cur}>{label}</a>')
    return f"""<a class="vh" href="#main">本文へ移動</a>
<header class="site" id="top">
  <div class="in">
    <a href="{rel or './'}" class="logo" aria-label="トラスティアパートナーズ トップ">
      <img class="lt" src="{rel}logo/trustia-white.svg" alt="Trustia" width="1134" height="294">
      <img class="dk" src="{rel}logo/trustia.svg" alt="Trustia" width="1134" height="294">
    </a>
    <nav aria-label="メイン">
      {''.join(links)}
    </nav>
    <div class="lang" role="group" aria-label="言語">
      <button type="button" data-lang="ja" aria-pressed="true" lang="ja">JP</button>
      <button type="button" data-lang="en" aria-pressed="false" lang="en">EN</button>
    </div>
    <a class="btn btn-shu" href="{rel}contact/">無料相談</a>
    <button type="button" class="menu-btn" aria-expanded="false" aria-controls="drawer" aria-label="メニューを開く">{MENU_ICON}</button>
  </div>
</header>
{drawer(rel)}
"""


def footer(rel: str, sticky: bool = True) -> str:
    svc = "".join(f'<a href="{rel}services/{s[0]}/">{s[2]}</a>' for s in SERVICES)
    st = f"""
<div class="stickycta" aria-label="無料相談">
  <a class="btn btn-shu" href="{rel}contact/">無料相談のご予約</a>
  <a class="btn btn-line" href="tel:{TEL.replace('-', '')}">電話</a>
</div>""" if sticky else ""
    return f"""<footer class="foot">
  <div class="in">
    <img class="logo" src="{rel}logo/trustia-white.svg" alt="Trustia" width="1134" height="294">
    <nav aria-label="フッター">
      <a href="{rel}company/">事業部</a><a href="{rel}company/message/">トップメッセージ</a><a href="{rel}company/overview/">会社概要</a>
      <a href="{rel}services/">サービス一覧</a>{svc}
      <a href="{rel}faq/">よくある質問</a><a href="{rel}news/">お知らせ</a><a href="{rel}recruit/">採用情報</a>
      <a href="{rel}contact/">お問い合わせ</a><a href="{rel}privacy/">プライバシーポリシー</a>
    </nav>
    <div class="end">
      <p>{COMPANY} ／ {fmt(ADDRESS)}</p>
      <p>©Trustia Partners Co., Ltd.</p>
    </div>
  </div>
</footer>{st}
<script src="{rel}assets/site.js"></script>
</body>
</html>
"""


def grid_motif() -> str:
    # 8 x 4 outline squares; a few filled, one vermilion cornerstone
    cells = []
    filled = {12, 13, 19, 20, 21, 22, 26, 27, 28, 29, 30, 31}
    for i in range(32):
        cls = ' class="cs"' if i == 18 else (' class="f"' if i in filled else "")
        cells.append(f"<i{cls}></i>")
    return f'<div class="phero-grid" aria-hidden="true">{"".join(cells)}</div>'


PHOTO_ALT = {
    "accounting": "領収書を仕分ける手元と、帳簿・電卓・ノートパソコンが並ぶ机",
    "startup": "開業したばかりの明るい事務所で、窓際の机を整える人の後ろ姿",
    "advisory": "グラフの資料を前に、ペンで指し示しながら打ち合わせをする手元",
    "online": "自宅の机で、ノートパソコンのオンライン面談に参加する人の肩越しの様子",
    "permits": "申請書類に印鑑を押す手元と、ファイル・朱肉・万年筆",
    "office": "窓から街が見える、明るい木のテーブルの打ち合わせスペース",
    "recruit": "明るい廊下を並んで歩く2人の社員の後ろ姿",
}
ILLUST_ALT = {
    "accounting": "散らばった領収書が1冊の帳簿にまとまり、月次のレポートになる流れの図",
    "startup": "机から新しいお店まで続く飛び石を、2人で並んで歩く図",
    "advisory": "決算書のグラフが、上へ続く階段の設計図に変わる図",
    "online": "ノートパソコンとスマートフォンが、点線で事務所とつながっている図",
    "permits": "書類の束が3つのチェックを通って、許可証に届く図",
}


def img(rel: str, name: str, alt: str, sizes: str, lazy: bool = True) -> str:
    """A responsive WebP image from assets/img (see tools/images.py)."""
    w = (800, 1600) if name.startswith("p-") else (640, 1200)
    h = round(w[0] * (9 / 16 if name.startswith("p-") else 3 / 4))
    load = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    return (f'<img src="{rel}assets/img/{name}-{w[0]}.webp" srcset="{rel}assets/img/{name}-{w[0]}.webp {w[0]}w, '
            f'{rel}assets/img/{name}-{w[1]}.webp {w[1]}w" sizes="{sizes}" width="{w[0]}" height="{h}" alt="{alt}"{load}>')


def photo_strip(rel: str) -> str:
    items = "".join(f'<li><a href="{rel}services/{s[0]}/">{img(rel, "p-" + s[0], PHOTO_ALT[s[0]], "(max-width: 48rem) 50vw, 20vw")}<span>{s[2]}</span></a></li>'
                    for s in SERVICES)
    return f'<div class="strip rv"><ul>{items}</ul><p class="imgnote">写真はイメージです</p></div>'


def phero(rel: str, crumbs: list[tuple[str, str]], eyebrow: str, title: str, sub: str = "", pair_text: str = "",
          photo: str = "") -> str:
    trail = [f'<a href="{rel or "./"}">トップ</a>']
    for label, href in crumbs[:-1]:
        trail.append(f'<span aria-hidden="true">/</span><a href="{rel}{href}">{label}</a>')
    trail.append(f'<span aria-hidden="true">/</span><span aria-current="page">{crumbs[-1][0]}</span>')
    p = f'<p class="pair">{pair(pair_text)}</p>' if pair_text else ""
    s = f'<p class="sub">{sub}</p>' if sub else ""
    fig = ""
    if photo:
        fig = f'<figure class="phero-photo">{img(rel, "p-" + photo, PHOTO_ALT[photo], "(max-width: 48rem) 100vw, 58vw", lazy=False)}<figcaption>写真はイメージ</figcaption></figure>'
    return f"""<section class="phero{' has-photo' if photo else ''}" aria-labelledby="page-title">
  {'' if photo else grid_motif()}
  <div class="in">
    <nav class="crumbs" aria-label="パンくずリスト">{''.join(trail)}</nav>
    <span class="eyebrow">{eyebrow}</span>
    {p}
    <h1 id="page-title">{title}<span class="sq" aria-hidden="true"></span></h1>
    {s}
  </div>
  {fig}
</section>
"""


def contact_band(rel: str, lead: str = "「何から相談すればいいか分からない」というご相談からで構いません。",
                 title: str = "お悩みをそのまま、<br>お聞かせください。") -> str:
    return f"""<section class="dark contact" aria-labelledby="contact-title">
  <div class="in pad">
    <div class="head rv" style="margin:0">
      <span class="eyebrow">Contact</span>
      <h2 id="contact-title">{title}</h2>
      <p class="lead">{lead}</p>
    </div>
    <div class="contact-box rv" style="--d:1">
      <a class="btn btn-shu" href="{rel}contact/"><span>無料相談のご予約</span><span class="ar" aria-hidden="true">→</span></a>
      <ul>
        <li>無理な勧誘は一切行いません</li>
        <li>2営業日以内にご返信します</li>
        <li>オンライン・訪問どちらも可</li>
      </ul>
      <p class="tel">TEL {fmt(TEL)}<small>受付時間 <span class="tbd">●●</span>（確定後に掲載）</small></p>
    </div>
  </div>
</section>
"""


def breadcrumb_ld(crumbs: list[tuple[str, str]]) -> str:
    items = [{"@type": "ListItem", "position": 1, "name": "トップ", "item": BASE_URL}]
    for i, (label, href) in enumerate(crumbs, start=2):
        items.append({"@type": "ListItem", "position": i, "name": label, "item": BASE_URL + href})
    return ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items})


def ld(obj) -> str:
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>\n'


def faq_ld(qas: list[tuple[str, str]]) -> str:
    return ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in qas]})


def page(path: str, title: str, desc: str, body: str, crumbs, current: str = "", extra_ld: str = "") -> None:
    depth = path.count("/")
    rel = "../" * depth
    out = head(title, desc, path, rel, breadcrumb_ld(crumbs) + extra_ld) + header(rel, current) + body + footer(rel, sticky=not path.startswith("contact/"))
    dest = ROOT / path / "index.html" if path else ROOT / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(i18n(out.replace("{rel}", rel)), "utf-8")
    PAGES.append(path)


PAGES: list[str] = []


# ---------------------------------------------------------------- English (i18n)
# Pages are written in Japanese. This pass finds every element whose own text
# is Japanese and adds data-en="…" from content/en.json, the same mechanism the
# top page uses; assets/site.js swaps the text when EN is chosen.
from html.parser import HTMLParser

EN_FILE = CONTENT / "en.json"
EN: dict[str, str] = json.loads(EN_FILE.read_text("utf-8")) if EN_FILE.exists() else {}
MISSING: dict[str, None] = {}
JA = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff01-\uff60●〒「」、。]")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
I18N_ATTRS = ("aria-label", "alt", "content", "title", "placeholder")
REL = re.compile(r'(href|src)="(?:\.\./)*(?=[a-z#?]|")')


class _Node:
    __slots__ = ("tag", "attrs", "s", "se", "e", "kids", "ja")

    def __init__(self, tag, attrs, s, se):
        self.tag, self.attrs, self.s, self.se, self.e, self.kids, self.ja = tag, attrs, s, se, None, [], False


class _Tree(HTMLParser):
    def __init__(self, src):
        super().__init__(convert_charrefs=False)
        self.src = src
        self.lines = [0]
        for line in src.splitlines(keepends=True):
            self.lines.append(self.lines[-1] + len(line))
        self.root = _Node("#root", {}, 0, 0)
        self.stack = [self.root]
        self.feed(src)
        self.close()

    def off(self):
        ln, col = self.getpos()
        return self.lines[ln - 1] + col

    def handle_starttag(self, tag, attrs):
        s = self.off()
        n = _Node(tag, dict(attrs), s, s + len(self.get_starttag_text()))
        self.stack[-1].kids.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        s = self.off()
        self.stack[-1].kids.append(_Node(tag, dict(attrs), s, s + len(self.get_starttag_text())))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                for n in self.stack[i:]:
                    n.e = self.off()
                del self.stack[i:]
                return

    def handle_data(self, data):
        cur = self.stack[-1]
        if cur.tag not in ("script", "style") and JA.search(data):
            cur.ja = True

    handle_entityref = handle_charref = lambda self, name: None


def _has_en(n) -> bool:
    return "data-en" in n.attrs or any(_has_en(k) for k in n.kids)


def _key(text: str) -> str:
    return REL.sub(r'\1="{rel}', text.strip())


def _lookup(key: str, rel: str) -> str | None:
    if key in EN and EN[key]:
        return EN[key].replace("{rel}", rel)
    MISSING[key] = None
    return None


def i18n(src: str) -> str:
    tree = _Tree(src)
    m = re.search(r'href="((?:\.\./)*)assets/site\.css"', src)
    rel = m.group(1) if m else ""
    inserts = []

    def attr(n, name, value):
        # insert before the end of the start tag ("/>" or ">")
        end = n.se - 2 if src[n.se - 2] == "/" else n.se - 1
        inserts.append((end, f' {name}="{html.escape(value, quote=True)}"'))

    def visit(n):
        if n.tag in ("script", "style"):
            return
        for a in I18N_ATTRS:
            v = n.attrs.get(a)
            if v and JA.search(v) and f"data-en-{a}" not in n.attrs:
                en = _lookup(html.unescape(v), rel)
                if en:
                    attr(n, f"data-en-{a}", en)
        if "data-en" in n.attrs:
            return
        if n.ja and n.e is not None and not any(_has_en(k) for k in n.kids):
            en = _lookup(_key(src[n.se:n.e]), rel)
            if en:
                attr(n, "data-en", en)
            return
        for k in n.kids:
            visit(k)

    visit(tree.root)
    for pos, text in sorted(inserts, reverse=True):
        src = src[:pos] + text + src[pos:]
    return src

# ---------------------------------------------------------------- shared blocks


def faq_block(qas, sticky_head: str = "") -> str:
    rows = "".join(f'<details><summary>{fmt(q)}</summary><p class="a">{fmt(a)}</p></details>' for q, a in qas)
    return f'<div class="faq rv" style="--d:1">{rows}</div>'


def parse_qas(items) -> list[tuple[str, str]]:
    out = []
    for t in texts(items, "li"):
        q, _, a = t.partition(" ― A. ")
        out.append((q.removeprefix("Q. ").strip(), a.strip()))
    return out


def steps_block(items) -> str:
    out = []
    for i, t in enumerate(texts(items, "li"), start=1):
        name, desc = split_dash(re.sub(r"^STEP\d+\s*", "", t))
        out.append(f'<div class="step rv" style="--d:{(i - 1) % 3}"><span class="dot">{i}</span><small>STEP {i}</small><b>{fmt(name)}</b><p>{fmt(desc)}</p></div>')
    return f'<div class="steps six">{"".join(out)}</div>'


def ini_box(name: str, cls: str = "") -> str:
    long = "" if re.fullmatch(r"[A-Z]\.[A-Z]", name) else " long"
    return f'<span class="ini{long}{cls}" aria-hidden="true">{html.escape(name)}</span>'


# ---------------------------------------------------------------- service pages


def service_page(slug, key, short, en, pair_text, subline) -> None:
    g = by_h3(section(key))
    rel = "{rel}"

    # policy, pains, concept
    pol = texts(find(g, "Our Policy"))
    _, tagline = split_dash(pol[0])
    body = pol[1]
    i_pain = pol.index("こんなお悩みはありませんか?")
    i_con = pol.index("Service Concept")
    pain_items = texts(find(g, "Our Policy")[i_pain + 1:], "li")
    pain_note = [t for t in pol[i_pain + 1:i_con] if t not in pain_items][0]
    con_title, con_body = pol[i_con + 1], pol[i_con + 2]

    # members and menu
    mm = find(g, "Member")
    mm_t = [t for _, t in mm]
    i_menu = mm_t.index("Service Menu")
    mem_part, menu_part = mm[1:i_menu], mm[i_menu + 1:]
    mem_title = mem_part[0][1]
    mem_body = [t for k, t in mem_part[1:] if k == "p"]
    members = texts(mem_part, "li")
    menu_title = menu_part[0][1]
    menu = texts(menu_part, "li")

    # strengths and cases: title/body pairs
    st = texts(find(g, "選ばれる4つの理由"))
    reasons = list(zip(st[0::2], st[1::2]))
    cs = texts(find(g, "Project Work"))
    cases = list(zip(cs[0::2], cs[1::2]))
    flow = find(g, "Service Flow")
    qas = parse_qas(find(g, "Q&A"))
    vo = texts(find(g, "Expert Voice"))
    voices = list(zip(vo[0::2], vo[1::2]))
    cta = texts(find(g, "お問い合わせ"))[0]

    member_html = []
    for t in members:
        name, rest = split_dash(t)
        role, _, desc = rest.partition("(")
        member_html.append(f'<div class="member rv">{ini_box(name)}<div><b>{fmt(role.strip())}</b><span>{fmt(desc.rstrip(")"))}</span></div></div>')
    menu_html = "".join(f'<li class="rv"><b>{fmt(a)}</b><p>{fmt(b)}</p></li>' for a, b in map(split_dash, menu))
    reason_html = "".join(f'<div class="rv" style="--d:{i % 2}"><span class="k">Reason {i + 1:02d}</span><b>{fmt(strip_num(a))}</b><p>{fmt(b)}</p></div>' for i, (a, b) in enumerate(reasons))
    case_html = "".join(f'<article class="case rv" style="--d:{i % 2}"><span class="k">CASE {i + 1:02d}</span><h3>{fmt(strip_num(a))}</h3><p>{fmt(b)}</p></article>' for i, (a, b) in enumerate(cases))
    voice_html = []
    for i, (a, b) in enumerate(voices):
        quote, _, who = a.partition("」")
        name, role = split_dash(who)
        voice_html.append(f'<figure class="voice rv" style="--d:{i}"><blockquote>{fmt(quote.lstrip("「"))}</blockquote><p>{fmt(b)}</p><figcaption>{ini_box(name)}<div><b>{html.escape(name)}</b><span>{fmt(role)}</span></div></figcaption></figure>')
    related = "".join(f'<a href="{rel}services/{s[0]}/"><span class="pair">{pair(s[4])}</span><b>{s[2]}</b></a>' for s in SERVICES if s[0] != slug)

    pnav = [("policy", "方針"), ("pains", "お悩み"), ("concept", "コンセプト"), ("members", "メンバー"), ("menu", "メニュー"),
            ("strengths", "選ばれる理由"), ("cases", "支援事例"), ("flow", "ご利用の流れ"), ("qa", "Q&amp;A"), ("voice", "エキスパートの声")]
    pnav_html = "".join(f'<a href="#{i}">{l}</a>' for i, l in pnav)

    body_html = f"""<main id="main">
{phero(rel, [("サービス", "services/"), (short, f"services/{slug}/")], en, html.escape(key), fmt(tagline), pair_text, photo=slug)}
<nav class="pnav" aria-label="ページ内"><div class="in">{pnav_html}</div></nav>

<section class="in pad" id="policy" aria-labelledby="policy-title">
  <div class="split">
    <div class="head rv"><span class="eyebrow">Our Policy</span><p class="pair">{pair(pair_text)}</p><h2 id="policy-title" class="h2s">{fmt(tagline)}</h2></div>
    <div class="prose rv" style="--d:1"><p>{fmt(body)}</p></div>
  </div>
</section>

<section class="paper" id="pains" aria-labelledby="pains-title">
  <div class="in pad">
    <div class="head rv"><span class="eyebrow">Pain points</span><h2 id="pains-title">こんなお悩みはありませんか？</h2></div>
    <ul class="pains">{''.join(f'<li class="rv" style="--d:{i % 3}">{fmt(t)}</li>' for i, t in enumerate(pain_items))}</ul>
    <p class="pains-note rv">{fmt(pain_note)}</p>
  </div>
</section>

<section class="dark concept-sec" id="concept" aria-labelledby="concept-title">
  <div class="in pad">
    <div class="split">
      <div class="head rv"><span class="eyebrow">Service Concept</span><h2 id="concept-title">{fmt(con_title)}</h2></div>
      <div class="prose rv" style="--d:1"><p>{fmt(con_body)}</p><figure class="concept-fig">{img(rel, "i-" + slug, ILLUST_ALT[slug], "(max-width: 48rem) 100vw, 640px")}</figure></div>
    </div>
  </div>
</section>

<section class="in pad" id="members" aria-labelledby="members-title">
  <div class="head rv"><span class="eyebrow">Members With a Mission</span><h2 id="members-title" class="h2s">{fmt(mem_title)}</h2>{''.join(f'<p class="lead">{fmt(t)}</p>' for t in mem_body)}</div>
  <div class="members">{''.join(member_html)}</div>
</section>

<section class="paper" id="menu" aria-labelledby="menu-title">
  <div class="in pad">
    <div class="head rv"><span class="eyebrow">Service Menu</span><h2 id="menu-title" class="h2s">{fmt(menu_title)}</h2></div>
    <ol class="menu">{menu_html}</ol>
  </div>
</section>

<section class="in pad" id="strengths" aria-labelledby="strengths-title">
  <div class="head rv"><span class="eyebrow">Our Strengths</span><h2 id="strengths-title">選ばれる4つの理由</h2></div>
  <div class="reasons">{reason_html}</div>
</section>

<section class="paper" id="cases" aria-labelledby="cases-title">
  <div class="in pad">
    <div class="head rv"><span class="eyebrow">Project Work</span><h2 id="cases-title">支援事例</h2></div>
    <div class="cases">{case_html}</div>
  </div>
</section>

<section class="in pad" id="flow" aria-labelledby="flow-title">
  <div class="head rv"><span class="eyebrow">Service Flow</span><h2 id="flow-title">ご利用の流れ</h2></div>
  {steps_block(flow)}
</section>

<section class="paper" id="qa" aria-labelledby="qa-title">
  <div class="in pad">
    <div class="faq-grid">
      <div class="head rv" style="position:sticky;top:150px">
        <span class="eyebrow">Q&amp;A</span>
        <h2 id="qa-title">よくあるご質問</h2>
        <p class="lead">{short}について、よくいただくご質問です。</p>
        <div class="more"><a href="{rel}faq/">よくある質問をすべて見る →</a></div>
      </div>
      {faq_block(qas)}
    </div>
  </div>
</section>

<section class="in pad" id="voice" aria-labelledby="voice-title">
  <div class="head rv"><span class="eyebrow">Expert Voice</span><h2 id="voice-title">エキスパートの声</h2></div>
  <div class="voices">{''.join(voice_html)}</div>
</section>

{contact_band(rel, fmt(cta), f"{short}の<br>ご相談・お見積り")}

<section class="paper" aria-labelledby="rel-title">
  <div class="in pad" style="padding-block:clamp(56px,7vw,88px)">
    <div class="head rv"><span class="eyebrow">Other services</span><h2 id="rel-title" class="h2s">そのほかのサービス</h2></div>
    <div class="related rv">{related}</div>
  </div>
</section>
</main>
"""
    svc_ld = ld({"@context": "https://schema.org", "@type": "Service", "name": key, "serviceType": short,
                 "provider": {"@type": "Organization", "name": COMPANY, "url": BASE_URL}, "areaServed": "JP",
                 "description": plain(con_body)})
    page(f"services/{slug}/", key, f"{plain(tagline)} {short}のご相談はトラスティアパートナーズへ。{subline}", body_html,
         [("サービス", "services/"), (short, f"services/{slug}/")], "services/", svc_ld + faq_ld(qas))


def services_index() -> None:
    items = section("サービス一覧")
    intro = texts(items, "p")[0]
    rows = []
    for s in SERVICES:
        rows.append(f'<a href="{{rel}}services/{s[0]}/" class="rv"><p class="pair">{pair(s[4])}</p><div><b>{s[1]}</b><small>{s[5]}</small></div><span class="price"><span>詳しく見る</span>{ARROW}</span></a>')
    menus = {split_dash(t)[0]: split_dash(t)[1] for t in texts(items, "li")}
    cards = []
    for i, s in enumerate(SERVICES):
        tags = "".join(f"<li>{fmt(x)}</li>" for x in re.split(r"・(?![^(]*\))", menus[s[1]]) if x)
        cards.append(f'<a class="need rv" style="--d:{i % 3}" href="{{rel}}services/{s[0]}/"><span class="no">0{i + 1}</span><b>{s[1]}</b><small>{s[3]}</small><span class="go"><span>詳しく見る</span>{ARROW}</span></a>')
    body = f"""<main id="main">
{phero("{rel}", [("サービス", "services/")], "Services", "5つのサービスを、ひとつの窓口で", fmt(intro))}
<section class="dark svc-sec" aria-labelledby="svc-title">
  <div class="in pad">
    <div class="head rv">
      <span class="eyebrow">Service list</span>
      <h2 id="svc-title">サービス一覧</h2>
      <p class="lead">それぞれ独立した専門性を持つ5つの事業部が、お客様一社一社に One Team で対応します。</p>
    </div>
    {photo_strip("{rel}")}
    <div class="svc">{''.join(rows)}</div>
    <p class="svc-note">料金は月額制・定額制。ご契約前に、内容と金額を書面でご提示します。税務申告・登記・許認可申請などの独占業務は、提携する税理士・司法書士・行政書士が担当します。</p>
  </div>
</section>

<section class="paper" aria-labelledby="needs-title">
  <div class="in pad">
    <div class="head rv"><span class="eyebrow">Find by problem</span><h2 id="needs-title">お悩みから探す</h2><p class="lead">近いお悩みを選んでください。ぴったりのサービスをご案内します。</p></div>
    <div class="needs">
      <a class="need rv" href="{{rel}}services/accounting/"><span class="no">01</span><b>領収書が溜まり、毎年申告前に慌てている</b><small>申告は提携税理士が担当</small><span class="go"><span>経理・会計代行</span>{ARROW}</span></a>
      <a class="need rv" style="--d:1" href="{{rel}}services/startup/"><span class="no">02</span><b>会社を立ち上げたい。融資や補助金も相談したい</b><small>登記は提携司法書士が担当</small><span class="go"><span>創業支援・会社設立</span>{ARROW}</span></a>
      <a class="need rv" style="--d:2" href="{{rel}}services/advisory/"><span class="no">03</span><b>数字が出るのが遅く、資金繰りの判断が難しい</b><small>社外CFOとして伴走</small><span class="go"><span>財務・経営コンサルティング</span>{ARROW}</span></a>
      <a class="need rv" href="{{rel}}services/online/"><span class="no">04</span><b>近くに気軽に相談できる専門家がいない</b><small>全国どこからでもオンラインで</small><span class="go"><span>オンライン経理・財務顧問</span>{ARROW}</span></a>
      <a class="need rv" style="--d:1" href="{{rel}}services/permits/"><span class="no">05</span><b>建設業・古物商などの許可を取りたい、更新したい</b><small>申請は提携行政書士と連携</small><span class="go"><span>許認可サポート</span>{ARROW}</span></a>
      <a class="need alt rv" style="--d:2" href="{{rel}}contact/"><span class="no">?</span><b>どれに当てはまるか分からない</b><ul><li>オンライン可</li><li>2営業日以内に返信</li><li>無理な勧誘なし</li></ul><span class="go"><span>まずは状況をお聞かせください</span>{ARROW}</span></a>
    </div>
  </div>
</section>
{contact_band("{rel}")}
</main>
"""
    page("services/", "サービス一覧", intro, body, [("サービス", "services/")], "services/")


# ---------------------------------------------------------------- company pages


def tabs(active: str) -> str:
    t = [("company/", "事業部"), ("company/message/", "トップメッセージ"), ("company/overview/", "会社概要")]
    return '<nav class="tabs" aria-label="企業情報"><div class="in">' + "".join(
        f'<a href="{{rel}}{h}"{" aria-current=\"page\"" if h == active else ""}>{l}</a>' for h, l in t) + "</div></nav>"


def divisions() -> None:
    g = by_h3(section("事業部"))
    top = texts(find(g, "事業部トップメッセージ"))
    rows = []
    for i, (name, slug) in enumerate(DIVISION_TO_SERVICE.items(), start=1):
        txt = texts(g[name])[0]
        s = next(x for x in SERVICES if x[0] == slug)
        rows.append(f'<a class="div-row rv" href="{{rel}}services/{slug}/"><span class="no">0{i}</span><h3>{name}<small>{s[4].replace("<", "&lt;")}</small></h3><p>{fmt(txt)}</p><span class="go"><span>{s[2]}</span>{ARROW}</span></a>')
    body = f"""<main id="main">
{phero("{rel}", [("企業情報", "company/")], "Business Division", "5つの事業部が、One Teamで", fmt(top[0]), photo="office")}
{tabs("company/")}
<section class="in pad" aria-labelledby="div-title">
  <div class="split" style="margin-bottom:clamp(48px,6vw,72px)">
    <div class="head rv"><span class="eyebrow">One Team</span><h2 id="div-title" class="h2s">経営のバックオフィスを、ワンストップで。</h2></div>
    <div class="prose rv" style="--d:1"><p>{fmt(top[1])}</p></div>
  </div>
  {photo_strip("{rel}")}
  <div class="divs">{''.join(rows)}</div>
</section>
{contact_band("{rel}")}
</main>
"""
    page("company/", "事業部", plain(top[0]), body, [("企業情報", "company/")], "company/")


def message() -> None:
    g = by_h3(section("トップメッセージ"))
    greet = texts(find(g, "ご挨拶"))
    values = [split_dash(t) for t in texts(find(g, "私たちの4つの理念"), "li")]
    keys = ["Trust", "Quality", "Partnership", "Change"]
    vals = "".join(f'<div class="rv" style="--d:{i % 2}"><span class="k">{keys[i]}</span><b>{fmt(a)}</b><span>{fmt(b)}</span></div>' for i, (a, b) in enumerate(values))
    paras = "".join(f'<p class="{"first" if i == 0 else ""}">{fmt(t)}</p>' for i, t in enumerate(greet))
    body = f"""<main id="main">
{phero("{rel}", [("企業情報", "company/"), ("トップメッセージ", "company/message/")], "Top Message", "信頼を礎に、経営のいちばん近くへ", "代表取締役からのご挨拶と、私たちの4つの理念。", "Trust × Partnership", photo="office")}
{tabs("company/message/")}
<section class="in pad" aria-label="ご挨拶">
  <div class="letter rv">
    {paras}
    <p class="sign">{COMPANY}<b>代表取締役 <span class="tbd">●● ●●</span></b></p>
  </div>
</section>
<section class="paper" aria-labelledby="val-title">
  <div class="in pad">
    <div class="who">
      <div class="who-copy rv">
        <span class="eyebrow">Our Values</span>
        <h2 id="val-title">私たちの4つの理念</h2>
        <p class="body">社名の「Trustia」は「Trust（信頼）」を語源としています。4つの理念を柱に、経営のバックオフィスを支えます。</p>
      </div>
      <div class="values rv" style="--d:1">{vals}</div>
    </div>
  </div>
</section>
{contact_band("{rel}")}
</main>
"""
    page("company/message/", "トップメッセージ", plain(greet[1]), body, [("企業情報", "company/"), ("トップメッセージ", "company/message/")], "company/")


def overview() -> None:
    items = texts(section("会社概要"))
    rows = []
    for dt, dd in zip(items[0::2], items[1::2]):
        if dt == "事業内容":
            dd_html = "<ul>" + "".join(f"<li>{fmt(x)}</li>" for x in dd.split("、")) + "</ul>"
        else:
            dd_html = fmt(dd) or '<span class="tbd">●●</span>'
        rows.append(f"<div><dt>{fmt(dt)}</dt><dd>{dd_html}</dd></div>")
    org = ld({"@context": "https://schema.org", "@type": "Organization", "name": COMPANY, "alternateName": "Trustia Partners Co., Ltd.",
              "url": BASE_URL, "logo": BASE_URL + "logo/trustia.svg"})
    body = f"""<main id="main">
{phero("{rel}", [("企業情報", "company/"), ("会社概要", "company/overview/")], "Company Overview", "会社概要", "トラスティアパートナーズ株式会社（Trustia Partners Co., Ltd.）の会社情報です。", photo="office")}
{tabs("company/overview/")}
<section class="in pad" aria-label="会社概要">
  <dl class="dtable rv">{''.join(rows)}</dl>
</section>
{contact_band("{rel}")}
</main>
"""
    page("company/overview/", "会社概要", "トラスティアパートナーズ株式会社の会社概要。所在地、代表者、設立、事業内容、提携専門家ネットワーク。", body,
         [("企業情報", "company/"), ("会社概要", "company/overview/")], "company/", org)


# ---------------------------------------------------------------- recruit


def recruit() -> None:
    g = by_h3(section("採用情報"))
    msg = texts(find(g, "採用メッセージ"))
    req = find(g, "募集要項")
    jobs, cur = [], None
    for k, t in req:
        if k == "p":
            cur = (t, [])
            jobs.append(cur)
        elif cur:
            cur[1].append(t)
    job_html = []
    for i, (title, rows) in enumerate(jobs):
        dl = "".join(f"<div><dt>{fmt(a)}</dt><dd>{fmt(b) or '<span class=\"tbd\">●●</span>（確定後に掲載）'}</dd></div>"
                     for a, b in (r.split(":", 1) if ":" in r else r.split("：", 1) for r in rows))
        job_html.append(f'<details class="job rv"{" open" if i == 0 else ""}><summary><span class="k">JOB {i + 1:02d}</span><b>{fmt(strip_num(title))}</b></summary><dl class="dtable">{dl}</dl></details>')
    ben = find(g, "充実した福利厚生")
    ben_lead = texts(ben, "p")[0]
    perks = "".join(f'<div class="perk rv" style="--d:{i}"><b>{fmt(a)}</b><p>{fmt(b)}</p></div>' for i, (a, b) in enumerate(map(split_dash, texts(ben, "li"))))
    oth = find(g, "特長的な福利厚生")
    progs, cur = [], None
    for k, t in oth:
        if k == "p" and cur is not None and not cur["body"]:
            cur["body"] = t
        elif k == "p":
            cur = {"title": t, "body": "", "li": []}
            progs.append(cur)
        else:
            cur["li"].append(t)
    prog_html = []
    for i, p in enumerate(progs):
        m = re.match(r"^(.*?)\s+([A-Za-z&].*)$", p["title"])
        ja, en = (m.group(1), m.group(2)) if m else (p["title"], "")
        lis = "".join(f"<li><em>{fmt(a)}</em><span>{fmt(b)}</span></li>" for a, b in (x.split(":", 1) for x in p["li"]))
        prog_html.append(f'<div class="program rv" style="--d:{i}"><span class="k">{html.escape(en)}</span><b>{fmt(ja)}</b><p>{fmt(p["body"])}</p><ul>{lis}</ul></div>')
    entry = texts(find(g, "Entry"))[0]
    body = f"""<main id="main">
{phero("{rel}", [("採用情報", "recruit/")], "Recruit", "信頼される専門家へ", fmt(msg[0]), photo="recruit")}
<section class="in pad" aria-labelledby="msg-title">
  <div class="split">
    <div class="head rv"><span class="eyebrow">Message</span><h2 id="msg-title" class="h2s">{fmt(msg[0])}</h2></div>
    <div class="prose rv" style="--d:1"><p>{fmt(msg[1])}</p></div>
  </div>
</section>
<section class="paper" aria-labelledby="req-title">
  <div class="in pad">
    <div class="head rv"><span class="eyebrow">Requirements</span><h2 id="req-title">募集要項</h2></div>
    <div class="jobs">{''.join(job_html)}</div>
  </div>
</section>
<section class="in pad" aria-labelledby="ben-title">
  <div class="head rv"><span class="eyebrow">Benefit</span><h2 id="ben-title">充実した福利厚生・制度</h2><p class="lead">{fmt(ben_lead)}</p></div>
  <div class="perks">{perks}</div>
</section>
<section class="paper" aria-labelledby="oth-title">
  <div class="in pad">
    <div class="head rv"><span class="eyebrow">Others Benefit</span><h2 id="oth-title">特長的な福利厚生・制度</h2></div>
    <div class="programs">{''.join(prog_html)}</div>
  </div>
</section>
{contact_band("{rel}", fmt(entry), "まずは、話を聞きに<br>来てください。")}
</main>
"""
    body = body.replace('<a class="btn btn-shu" href="{rel}contact/"><span>無料相談のご予約</span>', '<a class="btn btn-shu" href="{rel}contact/?type=recruit"><span>エントリー・カジュアル面談</span>')
    page("recruit/", "採用情報", plain(msg[0]) + " 募集要項・福利厚生・エントリー。", body, [("採用情報", "recruit/")], "recruit/")


# ---------------------------------------------------------------- contact


def policy_sections(items) -> str:
    out = []
    for title, rows in by_h3(items).items():
        if not title or not rows:
            continue
        ps = "".join(f"<p>{fmt(t)}</p>" for k, t in rows if k == "p")
        lis = "".join(f"<li>{fmt(t)}</li>" for k, t in rows if k == "li")
        out.append(f"<h3>{fmt(title)}</h3>{ps}{'<ul>' + lis + '</ul>' if lis else ''}")
    return "".join(out)


def contact() -> None:
    items = section("お問い合わせ Contact")
    intro = texts(items, "p")[0]
    g = by_h3(items)
    fields = texts(find(g, "お問い合わせフォーム項目"), "li")
    kinds = fields[0].split(":", 1)[1].split("/")
    topics = fields[6].split(":", 1)[1].split("/")
    priv = policy_sections([x for x in items if not (x[0] == "li")])

    def radio(name, opts):
        return "".join(f'<label><input type="radio" name="{name}" value="{html.escape(o)}" required{" checked" if i == 0 else ""}><span>{html.escape(o)}</span></label>' for i, o in enumerate(opts))

    topic_html = "".join(f'<label><input type="checkbox" name="topic" value="{html.escape(o)}"><span>{html.escape(o)}</span></label>' for o in topics)
    body = f"""<main id="main">
{phero("{rel}", [("お問い合わせ", "contact/")], "Contact", "お問い合わせ・無料相談", fmt(intro))}
<section class="in pad" aria-label="お問い合わせフォーム">
  <div class="form-wrap">
    <aside class="aside-box rv">
      <span class="eyebrow">Free consultation</span>
      <h2 class="h2s">ご相談・お見積りは無料です</h2>
      <ul>
        <li>無理な勧誘は一切行いません</li>
        <li>原則2営業日以内にご返信します</li>
        <li>オンライン・訪問どちらも可</li>
        <li>「何から相談すればいいか分からない」でも大丈夫です</li>
      </ul>
      <p class="tel">TEL {fmt(TEL)}<small>受付時間 <span class="tbd">●●</span>（確定後に掲載）</small></p>
    </aside>
    <form class="form rv" style="--d:1" novalidate data-endpoint="{FORM_ENDPOINT}" data-next="{{rel}}contact/thanks/" method="post">
      <fieldset class="field"><legend>お問い合わせ種類 <span class="req">必須</span></legend><div class="choices" id="kind">{radio("kind", kinds)}</div><p class="err" aria-live="polite"></p></fieldset>
      <div class="field"><label for="f-name">お名前 <span class="req">必須</span></label><input id="f-name" name="name" type="text" autocomplete="name" required><p class="err" aria-live="polite"></p></div>
      <div class="field"><label for="f-company">会社名・屋号 <span class="opt">任意</span></label><input id="f-company" name="company" type="text" autocomplete="organization"></div>
      <div class="field"><label for="f-dept">部署・役職 <span class="opt">任意</span></label><input id="f-dept" name="department" type="text" autocomplete="organization-title"></div>
      <div class="field"><label for="f-tel">電話番号 <span class="req">必須</span></label><input id="f-tel" name="tel" type="tel" autocomplete="tel" inputmode="tel" required><p class="err" aria-live="polite"></p></div>
      <div class="field"><label for="f-mail">メールアドレス <span class="req">必須</span></label><input id="f-mail" name="email" type="email" autocomplete="email" required><p class="err" aria-live="polite"></p></div>
      <fieldset class="field"><legend>ご相談のサービス <span class="opt">複数選択可</span></legend><div class="choices">{topic_html}</div></fieldset>
      <div class="field"><label for="f-body">お問い合わせ内容 <span class="opt">任意</span></label><textarea id="f-body" name="message" placeholder="現在の状況やご希望を、わかる範囲でご記入ください。"></textarea></div>
      <div class="field"><span style="font-weight:700;font-size:15px">個人情報の取り扱いについて</span><div class="policy-box" tabindex="0" aria-label="個人情報の取り扱い">{priv}</div></div>
      <div class="agree-wrap"><label class="agree"><input type="checkbox" name="agree" required><span>個人情報の取り扱いに同意する</span></label><p class="err" aria-live="polite"></p></div>
      <p class="notice send-err" hidden>送信できませんでした。時間をおいて再度お試しいただくか、お電話でお問い合わせください。</p>
      <button type="submit" class="btn btn-shu">送信する</button>
      <p class="form-note">詳しくは<a href="{{rel}}privacy/" style="text-decoration:underline">プライバシーポリシー</a>をご覧ください。</p>
    </form>
  </div>
</section>
</main>
<script>
/* ?type=recruit preselects the job-application option */
if (new URLSearchParams(location.search).get('type') === 'recruit') {{
  const r = document.querySelectorAll('#kind input'); if (r[1]) r[1].checked = true;
}}
</script>
"""
    page("contact/", "お問い合わせ", plain(intro), body, [("お問い合わせ", "contact/")], "")

    thanks = f"""<main id="main">
{phero("{rel}", [("お問い合わせ", "contact/"), ("送信完了", "contact/thanks/")], "Thank you", "送信が完了しました")}
<section class="in pad">
  <div class="done rv">
    <span class="mark"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M4 12.5l5 5L20 6.5"/></svg></span>
    <h2>お問い合わせありがとうございます</h2>
    <p class="lead">内容を確認のうえ、担当者より原則2営業日以内にご連絡いたします。<br>お急ぎの場合は、お電話（TEL {fmt(TEL)}）でもお受けしています。</p>
    <p class="notice demo-note" hidden>プレビュー表示です。フォームの送信先は公開前に設定するため、現在は送信されていません。</p>
    <div class="btns"><a class="btn btn-line" href="{{rel}}">トップへ戻る</a><a class="btn btn-line" href="{{rel}}services/">サービス一覧</a></div>
  </div>
</section>
</main>
"""
    page("contact/thanks/", "送信完了", "お問い合わせを受け付けました。", thanks, [("お問い合わせ", "contact/"), ("送信完了", "contact/thanks/")])


# ---------------------------------------------------------------- privacy, faq, news, 404


def privacy() -> None:
    items = section("プライバシーポリシー")
    g = by_h3(items)
    intro = texts(g[""])[0]
    secs = []
    for title, rows in list(g.items())[1:]:
        ps = "".join(f"<p>{fmt(t)}</p>" for k, t in rows if k == "p")
        lis = "".join(f"<li>{fmt(t)}</li>" for k, t in rows if k == "li")
        lead = [t for k, t in rows if k == "p"]
        if lis:  # paragraph, then list, then any trailing paragraphs
            ps = f"<p>{fmt(lead[0])}</p><ul>{lis}</ul>" + "".join(f"<p>{fmt(t)}</p>" for t in lead[1:])
        secs.append(f'<section class="rv"><h2>{fmt(title)}</h2>{ps}</section>')
    body = f"""<main id="main">
{phero("{rel}", [("プライバシーポリシー", "privacy/")], "Privacy Policy", "プライバシーポリシー")}
<section class="in pad">
  <div class="policy">
    <p class="rv">{fmt(intro)}</p>
    {''.join(secs)}
  </div>
</section>
</main>
"""
    page("privacy/", "プライバシーポリシー", "トラスティアパートナーズ株式会社の個人情報保護方針。", body, [("プライバシーポリシー", "privacy/")])


def faq_hub() -> None:
    groups, all_qas = [], []
    for s in SERVICES:
        qas = parse_qas(find(by_h3(section(s[1])), "Q&A"))
        all_qas += qas
        groups.append(f"""<div class="faq-group" id="{s[0]}">
  <div class="head rv"><span class="eyebrow">{s[3]}</span><h2>{s[1]}</h2></div>
  {faq_block(qas)}
  <div class="more"><a href="{{rel}}services/{s[0]}/">{s[2]}の詳細を見る →</a></div>
</div>""")
    side = "".join(f'<a href="#{s[0]}">{s[2]}</a>' for s in SERVICES)
    body = f"""<main id="main">
{phero("{rel}", [("よくある質問", "faq/")], "FAQ", "よくある質問", f"5つのサービスについて、よくいただく{len(all_qas)}のご質問をまとめました。ここにないご質問も、お気軽にお問い合わせください。")}
<section class="in pad">
  <div class="faq-hub">
    <nav class="faq-side" aria-label="サービス別">{side}</nav>
    <div>{''.join(groups)}</div>
  </div>
</section>
{contact_band("{rel}")}
</main>
"""
    page("faq/", "よくある質問", "経理・会計代行、創業支援、財務コンサルティング、オンライン顧問、許認可サポートのよくある質問。", body,
         [("よくある質問", "faq/")], "faq/", faq_ld(all_qas))


def news() -> None:
    body = f"""<main id="main">
{phero("{rel}", [("お知らせ", "news/")], "News", "お知らせ", "セミナー・補助金の公募情報・営業日のご案内などをお知らせします。")}
<section class="in pad">
  <ul class="news rv">
    <li><div><time><span class="tbd">●●●●.●●.●●</span></time><span class="tag">お知らせ</span><span>ホームページを公開しました。</span></div></li>
  </ul>
  <p class="form-note" style="margin-top:20px">掲載記事は公開時に追加します。</p>
</section>
{contact_band("{rel}")}
</main>
"""
    page("news/", "お知らせ", "トラスティアパートナーズからのお知らせ。", body, [("お知らせ", "news/")])


def not_found() -> None:
    rel = BASE_URL  # 404 can be served at any depth: use absolute links
    out = head("ページが見つかりません", "お探しのページは見つかりませんでした。", "404.html", rel) + header(rel) + f"""<main id="main">
{phero(rel, [("ページが見つかりません", "404.html")], "404 Not found", "ページが見つかりません")}
<section class="in pad"><div class="done">
  <p class="lead">お探しのページは移動または削除された可能性があります。</p>
  <div class="btns"><a class="btn btn-shu" href="{rel}">トップへ戻る</a><a class="btn btn-line" href="{rel}services/">サービス一覧</a><a class="btn btn-line" href="{rel}contact/">お問い合わせ</a></div>
</div></section>
</main>
""" + footer(rel, sticky=False)
    (ROOT / "404.html").write_text(i18n(out).replace('<meta name="robots" content="noindex">\n', "") .replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1), "utf-8")


# ---------------------------------------------------------------- top page


def top_page() -> None:
    """The approved v3 top page, with its links pointed at the real pages and a mobile menu added."""
    t = (CONTENT / "top.html").read_text("utf-8")
    svc_url = {s[1][:4]: f"services/{s[0]}/" for s in SERVICES}
    reps = [
        ('<a href="#more" data-en="Recruit">採用情報</a>\n      <a href="#contact" data-en="Contact">',
         '<a href="faq/" data-en="FAQ">よくある質問</a><a href="news/" data-en="News">お知らせ</a><a href="recruit/" data-en="Recruit">採用情報</a>\n      <a href="contact/" data-en="Contact">'),
        ('<a href="#services" data-en="Services">サービス</a>', '<a href="services/" data-en="Services">サービス</a>'),
        ('<a href="#about" data-en="Company">企業情報</a>', '<a href="company/" data-en="Company">企業情報</a>'),
        ('<a href="#faq" data-en="FAQ">よくある質問</a>', '<a href="faq/" data-en="FAQ">よくある質問</a>'),
        ('<a href="#more" data-en="Recruit">採用情報</a>', '<a href="recruit/" data-en="Recruit">採用情報</a>'),
        ('<a class="btn btn-shu" href="#contact" data-en="Free consultation">無料相談</a>',
         '<a class="btn btn-shu" href="contact/" data-en="Free consultation">無料相談</a>\n'
         f'    <button type="button" class="menu-btn" aria-expanded="false" aria-controls="drawer" aria-label="メニューを開く" data-en-aria-label="Open menu">{MENU_ICON}</button>'),
        ('<a class="btn btn-ghost" href="#services" data-en="All services">', '<a class="btn btn-ghost" href="services/" data-en="All services">'),
        ('<a href="#" data-en="All questions →">', '<a href="faq/" data-en="All questions →">'),
        ('<a href="#" data-en="News →">', '<a href="news/" data-en="News →">'),
        ('<a href="#" data-en="Recruit: become a trusted expert →">', '<a href="recruit/" data-en="Recruit: become a trusted expert →">'),
        ('<a class="btn btn-line" href="#" data-en="Top message">', '<a class="btn btn-line" href="company/message/" data-en="Top message">'),
        ('<a class="btn btn-line" href="#" data-en="Company overview">', '<a class="btn btn-line" href="company/overview/" data-en="Company overview">'),
        ('<div class="contact-box rv" style="--d:1">\n      <a class="btn btn-shu" href="#">', '<div class="contact-box rv" style="--d:1">\n      <a class="btn btn-shu" href="contact/">'),
        # stand-in photos (content/images.md): service strip and an office photo for Who we are
        ('    <div class="svc">', '    ' + photo_strip("") + '\n    <div class="svc">'),
        ('  <div class="who">', '  <figure class="who-photo rv">' + img("", "p-office", PHOTO_ALT["office"], "(max-width: 75rem) 100vw, 1200px")
         + '<figcaption>写真はイメージ</figcaption></figure>\n  <div class="who">'),
        ('<a class="btn btn-shu" href="#contact" data-en="Book a free consultation">無料相談のご予約</a>\n  <a class="btn btn-line" href="tel:',
         '<a class="btn btn-shu" href="contact/" data-en="Book a free consultation">無料相談のご予約</a>\n  <a class="btn btn-line" href="tel:'),
        ('<a href="#" data-en="Business divisions">', '<a href="company/" data-en="Business divisions">'),
        ('<a href="#" data-en="Top message">', '<a href="company/message/" data-en="Top message">'),
        ('<a href="#" data-en="Company overview">', '<a href="company/overview/" data-en="Company overview">'),
        ('<a href="#" data-en="Privacy policy">', '<a href="privacy/" data-en="Privacy policy">'),
    ]
    for a, b in reps:
        assert t.count(a) >= 1, a
        t = t.replace(a, b)
    # find-by-problem cards and service rows → each service page
    order = [s[0] for s in SERVICES]
    i = 0

    def need(m):
        nonlocal i
        i += 1
        return f'<a class="need rv" style="--d:{m.group(1)}" href="services/{order[i - 1]}/">'
    t = re.sub(r'<a class="need rv" style="--d:(\d)" href="#services">', need, t)
    i = 0

    def svc(m):
        nonlocal i
        i += 1
        return f'<a href="services/{order[i - 1]}/" class="rv">'
    t = re.sub(r'<a href="#contact" class="rv">', svc, t)
    t = t.replace('<a class="need alt rv" style="--d:3" href="#contact">', '<a class="need alt rv" style="--d:3" href="contact/">')
    t = t.replace(' href="#services" data-en="Accounting outsourcing">', ' href="services/accounting/" data-en="Accounting outsourcing">')
    for slug, en in [("startup", "Startup support"), ("advisory", "Financial consulting"), ("online", "Online advisory"), ("permits", "Permits and legal")]:
        t = t.replace(f' href="#services" data-en="{en}">', f' href="services/{slug}/" data-en="{en}">')
    t = t.replace('<span data-en="Free quote">お見積り無料</span>', '<span data-en="Details">詳しく見る</span>')
    # footer: add the service index link
    t = t.replace('<a href="services/accounting/" data-en="Accounting outsourcing">', '<a href="services/" data-en="All services">サービス一覧</a><a href="services/accounting/" data-en="Accounting outsourcing">', 1)
    # mobile menu: styles, drawer and behaviour shared with the subpages
    css = (CONTENT / "pages.css").read_text("utf-8")
    menu_css = css[css.index("/* mobile menu (all pages) */"):css.index("/* subpage header band */")]
    tbd_css = ".tbd { background: #FFF1CC; color: #6B4A00; border-radius: 3px; padding: 0 .2em; }\n"
    fix_css = css[css.index("/* evaluation fixes"):]
    t = t.replace("</style>", menu_css + tbd_css + fix_css + "</style>", 1)
    t = t.replace("<main>", drawer("").replace('href=""', 'href="./"') + "\n\n<main id=\"main\">", 1)
    t = t.replace("<header class=\"site\" id=\"top\">", "<a class=\"vh\" href=\"#main\">本文へ移動</a>\n<header class=\"site\" id=\"top\">", 1)
    menu_js = """
/* Mobile menu */
(function () {
  const btn = document.querySelector('.menu-btn'), drawer = document.getElementById('drawer'), header = document.querySelector('.site');
  if (!btn || !drawer) return;
  const set = (open) => {
    btn.setAttribute('aria-expanded', String(open));
    drawer.classList.toggle('on', open); header.classList.toggle('open', open);
    document.documentElement.style.overflow = open ? 'hidden' : ''; drawer.inert = !open;
  };
  drawer.inert = true;
  btn.addEventListener('click', () => set(btn.getAttribute('aria-expanded') !== 'true'));
  drawer.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && drawer.classList.contains('on')) { set(false); btn.focus(); } });
})();
"""
    t = t.replace("/* Header state, sticky CTA, reveals, count-up */", menu_js + "\n/* Header state, sticky CTA, reveals, count-up */", 1)
    # SEO
    robots = '<meta name="robots" content="noindex">\n' if NOINDEX else ""
    org = ld({"@context": "https://schema.org", "@type": "Organization", "name": COMPANY, "alternateName": "Trustia Partners Co., Ltd.",
              "url": BASE_URL, "logo": BASE_URL + "logo/trustia.svg", "slogan": "信頼を、経営の力に。"})
    t = t.replace('<meta name="theme-color" content="#213B70">',
                  f'{robots}<link rel="canonical" href="{BASE_URL}">\n<meta property="og:type" content="website">\n'
                  f'<meta property="og:title" content="{COMPANY}｜信頼を、経営の力に。">\n<meta property="og:url" content="{BASE_URL}">\n'
                  f'<meta name="theme-color" content="#213B70">\n{org}', 1)
    t = re.sub(r'<meta name="claude:search"[^>]*>\n', "", t)
    (ROOT / "index.html").write_text(i18n(t), "utf-8")
    PAGES.insert(0, "")


# ---------------------------------------------------------------- assets


def stylesheet() -> None:
    top = (CONTENT / "top.html").read_text("utf-8")
    base = top[top.index("<style>") + 7:top.index("</style>")]
    # keep the shared system; the opening animation and hero canvas stay on the top page only
    base = base[:base.index("/* opening:")] + base[base.index("@media (max-width: 64rem)"):]
    out = "/* Trustia Partners site styles. Generated by tools/build.py from content/top.html + content/pages.css. */\n"
    (ROOT / "assets" / "site.css").write_text(out + base.strip() + "\n\n" + (CONTENT / "pages.css").read_text("utf-8"), "utf-8")


def seo_files() -> None:
    urls = "".join(f"  <url><loc>{BASE_URL}{p}</loc></url>\n" for p in PAGES if "thanks" not in p)
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', "utf-8")
    rules = "Disallow: /\n" if NOINDEX else "Allow: /\n"
    (ROOT / "robots.txt").write_text(f"User-agent: *\n{rules}Sitemap: {BASE_URL}sitemap.xml\n", "utf-8")
    (ROOT / ".nojekyll").write_text("", "utf-8")


def main() -> None:
    stylesheet()
    top_page()
    services_index()
    for s in SERVICES:
        service_page(*s)
    divisions()
    message()
    overview()
    recruit()
    contact()
    faq_hub()
    news()
    privacy()
    not_found()
    seo_files()
    todo = CONTENT / "en-missing.json"
    if MISSING:
        todo.write_text(json.dumps({k: "" for k in MISSING}, ensure_ascii=False, indent=1), "utf-8")
        print(f"{len(MISSING)} strings have no English yet: see {todo.relative_to(ROOT)}")
    elif todo.exists():
        todo.unlink()
    print(f"Built {len(PAGES)} pages + 404")


if __name__ == "__main__":
    main()
