#!/usr/bin/env python3
"""
build.py — data/<category>/*.json から静的 HTML と sitemap.xml を生成する

  python3 build.py

生成物（手で編集しない）:
  <category>/<name>.html     記事ページ（英語のみ）
  <category>.html            一覧ページ（英語）
  ja/<category>.html         一覧ページ（日本語。記事リンク先は英語記事）
  sitemap.xml                全ページ + hreflang

手書きのまま: index.html, ja/index.html
"""

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://koheiminoda.github.io"
AUTHOR = "Kohei Minoda"
SAFE_NAME = re.compile(r"^[A-Za-z0-9_-]+$")

CATEGORIES = {
    "cfd": {
        "en": {"title": "CFD",
               "intro": "Notes and results on CFD simulations",
               "desc": "CFD blog by Kohei Minoda — notes and results on CFD simulations, numerical methods and the hydrodynamics of heave plates for floating offshore wind turbines."},
        "ja": {"title": "CFD",
               "intro": "CFD シミュレーションの結果と数値計算法のメモ（記事は英語です）",
               "desc": "簑田康平の CFD ブログ。数値流体力学のシミュレーション結果、数値計算法、浮体式洋上風車のヒーブプレートの流体力学に関するメモ（記事は英語）。"},
    },
    "electronics": {
        "en": {"title": "Electronics",
               "intro": "Hobby projects — building toward instrumented floating models and an autonomous vessel.",
               "desc": "Electronics blog by Kohei Minoda — hobby projects with ESP32 and sensors, building toward instrumented floating models and an autonomous vessel."},
        "ja": {"title": "電子工作",
               "intro": "趣味の電子工作。計測機能付きの浮体模型や自律航行船を目指して（記事は英語です）",
               "desc": "簑田康平の電子工作ブログ。ESP32 やセンサを使った趣味のプロジェクトの記録（記事は英語）。"},
    },
    "math": {
        "en": {"title": "Math",
               "intro": "Step-by-step derivations of the mathematics behind fluid mechanics and CFD.",
               "desc": "Math notes by Kohei Minoda — step-by-step derivations of vector calculus in curvilinear coordinates and the governing equations of fluid mechanics."},
        "ja": {"title": "数学",
               "intro": "流体力学・CFD の背景にある数学を一つずつ導出するノート（記事は英語です）",
               "desc": "簑田康平の数学ノート。曲線座標でのベクトル解析や流体力学の支配方程式の導出（記事は英語）。"},
    },
}

NAV = {
    "en": [("About", "index.html"), ("CFD", "cfd.html"), ("Electronics", "electronics.html"), ("Math", "math.html")],
    "ja": [("プロフィール", "index.html"), ("CFD", "cfd.html"), ("電子工作", "electronics.html"), ("数学", "math.html")],
}

GENERATED = "<!-- build.py で生成。直接編集しないでください（data/*.json を編集して python3 build.py） -->"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def fmt_date(s, lang="en"):
    """"2026-10-02" → "02 Oct 2026"（ja: "2026年10月2日"）"""
    m = re.match(r"^(\d{4})-(\d{1,2})(?:-(\d{1,2}))?$", str(s or "").strip())
    if not m:
        return str(s or "")
    y, mo, d = m.group(1), int(m.group(2)), m.group(3)
    if lang == "ja":
        return f"{y}年{mo}月{int(d)}日" if d else f"{y}年{mo}月"
    return f"{d.zfill(2)} {MONTHS[mo - 1]} {y}" if d else f"{MONTHS[mo - 1]} {y}"


def url_of(rel):
    """出力ファイルの相対パス → 公開 URL（index.html はディレクトリ URL にする）"""
    if rel == "index.html":
        return SITE + "/"
    if rel.endswith("/index.html"):
        return f"{SITE}/{rel[:-len('index.html')]}"
    return f"{SITE}/{rel}"


def prefix_of(rel):
    """出力ファイルからサイトルートへの相対プレフィックス（"" / "../"）"""
    return "../" * rel.count("/")


def plain(text, limit=160):
    """本文から description 用の平文を作る（$...$ の数式は除く）"""
    t = re.sub(r"\$[^$]*\$", "", text)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= limit:
        return t
    cut = t[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(",.;:") + "…"


def json_ld(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/")


# ---------------------------------------------------------------- 共通パーツ

def head(rel, lang, title, desc, *, alternates=None, og_type="website",
         og_image=None, extra=""):
    p = prefix_of(rel)
    url = url_of(rel)
    out = [
        "<!DOCTYPE html>",
        f'<html lang="{lang}">',
        "<head>",
        '  <meta charset="UTF-8">',
        "  " + GENERATED,
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"  <title>{esc(title)}</title>",
        f'  <meta name="description" content="{esc(desc)}">',
        f'  <meta name="author" content="{AUTHOR}">',
        f'  <link rel="canonical" href="{url}">',
    ]
    if alternates:                       # {"en": rel, "ja": rel}
        for l, r in alternates.items():
            out.append(f'  <link rel="alternate" hreflang="{l}" href="{url_of(r)}">')
        out.append(f'  <link rel="alternate" hreflang="x-default" href="{url_of(alternates["en"])}">')
    locale = "ja_JP" if lang == "ja" else "en_US"
    out += [
        f'  <meta property="og:type" content="{og_type}">',
        f'  <meta property="og:title" content="{esc(title)}">',
        f'  <meta property="og:description" content="{esc(desc)}">',
        f'  <meta property="og:url" content="{url}">',
        f'  <meta property="og:locale" content="{locale}">',
    ]
    if alternates:
        other = "en_US" if lang == "ja" else "ja_JP"
        out.append(f'  <meta property="og:locale:alternate" content="{other}">')
    if og_image:
        out += [
            f'  <meta property="og:image" content="{SITE}/{esc(og_image)}">',
            '  <meta name="twitter:card" content="summary_large_image">',
        ]
    else:
        out.append('  <meta name="twitter:card" content="summary">')
    out += [
        f'  <link rel="icon" href="{p}favicon.svg" type="image/svg+xml">',
        f'  <link rel="apple-touch-icon" href="{p}apple-touch-icon.png">',
        f'  <link rel="stylesheet" href="{p}style.css">',
    ]
    if extra:
        out.append(extra)
    out.append("</head>")
    return "\n".join(out)


def nav(rel, lang, current=None, switch_to=None):
    """switch_to: 言語切り替え先の出力パス（無ければ切り替えリンクを出さない）"""
    p = prefix_of(rel)
    base = p + ("ja/" if lang == "ja" else "")
    links = []
    for label, href in NAV[lang]:
        cur = ' aria-current="page"' if href == current else ""
        links.append(f'        <a href="{base}{href}"{cur}>{esc(label)}</a>')
    if switch_to:
        if lang == "en":
            links.append(f'        <a class="lang-switch" href="{p}{switch_to}" hreflang="ja" lang="ja">日本語</a>')
        else:
            links.append(f'        <a class="lang-switch" href="{p}{switch_to}" hreflang="en" lang="en">English</a>')
    return "\n".join([
        "<body>",
        '  <nav class="nav">',
        '    <div class="nav-inner">',
        f'      <a class="nav-name" href="{base}index.html">Kohei MINODA</a>',
        '      <div class="nav-links">',
        *links,
        "      </div>",
        "    </div>",
        "  </nav>",
    ])


def footer(rel, lang):
    base = prefix_of(rel) + ("ja/" if lang == "ja" else "")
    home = "ホーム" if lang == "ja" else "Home"
    return "\n".join([
        "  <footer>",
        f'    <div class="container">© <span id="y"></span> Kohei MINODA · <a href="{base}index.html">{home}</a></div>',
        "  </footer>",
        "  <script>document.getElementById('y').textContent = new Date().getFullYear();</script>",
        "</body>",
        "</html>",
        "",
    ])



# ---------------------------------------------------------------- 記事本文

def render_block(b, p):
    t = b.get("type")
    if t == "h":
        return f"<h2>{esc(b.get('text'))}</h2>"
    if t == "h3":                                        # 小見出し
        return f"<h3>{esc(b.get('text'))}</h3>"
    if t == "p":                                         # 数式は $...$ で書ける
        return f"<p>{esc(b.get('text'))}</p>"
    if t == "tex":                                       # ディスプレイ数式（TeX）
        return f'<div class="tex">\\[{esc(b.get("text"))}\\]</div>'
    if t == "code":
        return f"<pre><code>{esc(b.get('text'))}</code></pre>"
    if t == "table":                                     # head: 見出し配列, rows: 2 次元配列
        def row(cells, tag):
            return "<tr>" + "".join(f"<{tag}>{esc(c)}</{tag}>" for c in cells or []) + "</tr>"
        s = '<div class="table-wrap"><table>'
        if b.get("caption"):
            s += f"<caption>{esc(b['caption'])}</caption>"
        if b.get("head"):
            s += f"<thead>{row(b['head'], 'th')}</thead>"
        s += "<tbody>" + "".join(row(r, "td") for r in b.get("rows") or []) + "</tbody></table></div>"
        return s
    if t == "img":
        s = f'<figure><img src="{p}{esc(b.get("src"))}" alt="{esc(b.get("alt", ""))}" loading="lazy">'
        if b.get("caption"):
            s += f"<figcaption>{esc(b['caption'])}</figcaption>"
        return s + "</figure>"
    if t == "url":                                       # 外部リンク（別タブで開く）
        href = b.get("href") or ""
        if not re.match(r"^https?://", href, re.I):
            return ""
        host = re.sub(r"^https?://([^/:]+).*$", r"\1", href, flags=re.I)
        s = (f'<a class="link-card" href="{esc(href)}" target="_blank" rel="noopener noreferrer">'
             f'<span class="link-title">{esc(b.get("text") or href)} ↗</span>')
        if b.get("desc"):
            s += f'<span class="link-desc">{esc(b["desc"])}</span>'
        return s + f'<span class="link-host">{esc(host)}</span></a>'
    return ""


def description_of(post):
    if post.get("description"):
        return post["description"]
    for b in post.get("body", []):
        if b.get("type") == "p" and b.get("text", "").strip():
            return plain(b["text"])
    return post.get("title", "")


MATHJAX = """  <!-- 数式サポート（本文の $...$ や \\( \\) を描画） -->
  <script>window.MathJax = { tex: { inlineMath: [["$", "$"], ["\\\\(", "\\\\)"]] } };</script>
  <script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>"""


def build_post(cat, post):
    rel = f"{cat}/{post['file']}.html"
    p = prefix_of(rel)
    title = post.get("title") or "Untitled"
    desc = description_of(post)
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": title,
        "description": desc,
        "inLanguage": "en",
        "url": url_of(rel),
        "mainEntityOfPage": url_of(rel),
        "author": {"@type": "Person", "name": AUTHOR, "url": SITE + "/"},
    }
    if post.get("date"):
        ld["datePublished"] = post["date"]
    if post.get("thumb"):
        ld["image"] = f"{SITE}/{post['thumb']}"
    if post.get("tags"):
        ld["keywords"] = ", ".join(post["tags"])
    extra = MATHJAX + f'\n  <script type="application/ld+json">\n{json_ld(ld)}\n  </script>'

    out = [head(rel, "en", f"{title} — Kohei MINODA", desc, og_type="article",
                og_image=post.get("thumb"), extra=extra),
           nav(rel, "en"),
           '  <main class="container">',
           "    <article>",
           f'      <a class="back-link" href="{p}{cat}.html">← {esc(CATEGORIES[cat]["en"]["title"].upper())}</a>',
           f"      <h1>{esc(title)}</h1>"]
    if post.get("date"):
        out.append(f'      <p class="post-date"><time datetime="{esc(post["date"])}">{esc(fmt_date(post["date"]))}</time></p>')
    if post.get("tags"):
        out.append('      <ul class="tags">' + "".join(f"<li>{esc(t)}</li>" for t in post["tags"]) + "</ul>")
    out.append('      <div class="post-body">')
    out += ["        " + render_block(b, p) for b in post.get("body", [])]
    out += ["      </div>", "    </article>", "  </main>", "", footer(rel, "en")]
    write(rel, "\n".join(out))
    return rel


# ---------------------------------------------------------------- 一覧ページ

def build_index(cat, lang, posts):
    rel = f"{cat}.html" if lang == "en" else f"ja/{cat}.html"
    other = f"ja/{cat}.html" if lang == "en" else f"{cat}.html"
    p = prefix_of(rel)
    c = CATEGORIES[cat][lang]
    thumb = next((x["thumb"] for x in posts if x.get("thumb")), None)

    cards = []
    for x in posts:
        href = x["url"] if x.get("url") else f"{p}{cat}/{x['file']}.html"
        title = x.get("title") or "Untitled"
        if x.get("thumb"):
            th = f'<div class="post-thumb"><img src="{p}{esc(x["thumb"])}" alt="{esc(title)}" loading="lazy"></div>'
        else:
            label = (x.get("tags") or [cat.upper()])[0]
            th = f'<div class="post-thumb thumb-empty"><span>{esc(label)}</span></div>'
        date = (f'<time class="post-date" datetime="{esc(x["date"])}">{esc(fmt_date(x["date"], lang))}</time>'
                if x.get("date") else "")
        cards.append("\n".join([
            f'      <a class="post-card" href="{esc(href)}" hreflang="en">',
            f"        {th}",
            '        <div class="info">',
            f"          {date}",
            f'          <h3 lang="en">{esc(title)}</h3>',
            "        </div>",
            "      </a>",
        ]))
    empty = "まだ投稿がありません。" if lang == "ja" else "No posts yet."
    grid = "\n".join(cards) if cards else f'      <p class="grid-status">{empty}</p>'

    out = [head(rel, lang, f"{c['title']} — Kohei MINODA", c["desc"],
                alternates={"en": f"{cat}.html", "ja": f"ja/{cat}.html"}, og_image=thumb),
           nav(rel, lang, current=f"{cat}.html", switch_to=other),
           '  <main class="container">',
           f"    <h1>{esc(c['title'])}</h1>",
           f'    <p class="page-intro">{esc(c["intro"])}</p>',
           "",
           '    <div class="post-grid">',
           grid,
           "    </div>",
           "  </main>",
           "",
           footer(rel, lang)]
    write(rel, "\n".join(out))
    return rel


# ---------------------------------------------------------------- sitemap

def build_sitemap(entries):
    """entries: [(rel, lastmod or None, {"en": rel, "ja": rel} or None)]"""
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
           '        xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for rel, lastmod, alts in entries:
        out.append("  <url>")
        out.append(f"    <loc>{esc(url_of(rel))}</loc>")
        if lastmod:
            out.append(f"    <lastmod>{lastmod}</lastmod>")
        if alts:
            for l, r in alts.items():
                out.append(f'    <xhtml:link rel="alternate" hreflang="{l}" href="{esc(url_of(r))}"/>')
            out.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{esc(url_of(alts["en"]))}"/>')
        out.append("  </url>")
    out.append("</urlset>")
    write("sitemap.xml", "\n".join(out) + "\n")


# ---------------------------------------------------------------- main

def write(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_posts(cat):
    files = json.loads((ROOT / "data" / cat / "index.json").read_text(encoding="utf-8"))
    posts = []
    for f in files:
        name = re.sub(r"\.json$", "", str(f))
        if not SAFE_NAME.match(name):
            raise SystemExit(f"data/{cat}/index.json: invalid name {f!r}")
        post = json.loads((ROOT / "data" / cat / f"{name}.json").read_text(encoding="utf-8"))
        post["file"] = name
        posts.append(post)
    posts.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
    return posts


def main():
    home_alts = {"en": "index.html", "ja": "ja/index.html"}
    entries = [("index.html", None, home_alts), ("ja/index.html", None, home_alts)]

    for cat in CATEGORIES:
        posts = load_posts(cat)
        latest = posts[0].get("date") if posts else None
        alts = {"en": f"{cat}.html", "ja": f"ja/{cat}.html"}
        for lang in ("en", "ja"):
            entries.append((build_index(cat, lang, posts), latest, alts))
        for post in posts:
            if not post.get("url"):
                entries.append((build_post(cat, post), post.get("date"), None))
        print(f"{cat}: {len(posts)} posts")

    build_sitemap(entries)
    print(f"sitemap.xml: {len(entries)} URLs")


if __name__ == "__main__":
    main()
