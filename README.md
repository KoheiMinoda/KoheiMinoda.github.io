# KoheiMinoda.github.io

├─ index.html  ja/index.html   ← トップページ（英語 / 日本語）。手書き
├─ build.py                    ← data/*.json から下記の「生成物」を作る
├─ style.css
├─ data/
│   ├─ cfd/
│   │   ├─ index.json      ← 記事ファイル名の一覧（ここに追記すると公開される）
│   │   └─ cfd-01.json     ← 1 ファイル 1 記事（英語）
│   └─ electronics/
│       ├─ index.json
│       └─ ele-01.json …
├─ results/                ← 画像など
│
│  ── 生成物（直接編集しない）──
├─ cfd.html  electronics.html          一覧（英語）
├─ ja/cfd.html  ja/electronics.html    一覧（日本語。記事は英語版へリンク）
├─ cfd/<name>.html  electronics/<name>.html   記事ページ
├─ sitemap.xml                          hreflang 付き。Google Search Console に送信する
│
├─ post.html               ← 旧 URL（post.html?cat=..&id=..）の転送用
└─ robots.txt

## 記事を追加する

1. `data/<category>/<name>.json` を書く（任意で `"description"` を指定。無ければ本文の最初の段落から作る）
2. `data/<category>/index.json` にファイル名を追加
3. `python3 build.py`
4. 生成されたファイルごと commit / push

ローカル確認: `python3 -m http.server` → http://localhost:8000/
