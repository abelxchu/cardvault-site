#!/usr/bin/env python3
"""
把 _src/ 裡的中英雙語原始頁，拆成兩套各自獨立的頁面：
    中文 → /、/privacy/、/support/、/changelog/
    英文 → /en/、/en/privacy/、/en/support/、/en/changelog/
並補上 canonical、hreflang、分享縮圖、結構化資料、sitemap.xml、robots.txt、404.html。

只改 _src/，不要直接改產出的頁面。執行：python3 build.py（會先重新產生更新紀錄）
為什麼要拆：以前同一頁用瀏覽器語言切換，Google 爬蟲的瀏覽器語言是英文，中文內容會被藏起來。
"""
import html
import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://cardvault-site.pages.dev"
APP_URL = "https://apps.apple.com/app/id6790775244"
VOID = {"img", "br", "hr", "input", "meta", "link", "source", "path", "circle", "rect"}

# 頁面路徑 → 說明文字（標題取自 _src 的 <title> 與 data-title-en）
PAGES = {
    "": {
        "zh": "名片夾（CardVault）是 iPhone、iPad、Mac 的名片掃描與管理 App：拍一張就自動辨識姓名、公司、職稱、電話。離線辨識、免帳號、名片不上傳，Pro 一次買斷、不用訂閱。",
        "en": "Scan business cards on iPhone, iPad and Mac. Names, companies and phone numbers are recognized on your device — offline, no account, no subscription.",
    },
    "privacy/": {"zh": None, "en": "CardVault privacy policy: your cards stay on your device. No account, no card uploads, no tracking — recognition runs entirely on-device."},
    "support/": {"zh": None, "en": "CardVault support: scanning and recognition, Apple Intelligence, iCloud sync, backups and Pro purchases — common questions and how to get in touch."},
    "changelog/": {"zh": None, "en": "What's new in every version of CardVault, the business card scanner for iPhone, iPad and Mac."},
}


class Splitter(HTMLParser):
    """只保留一種語言的元素；其餘原始碼一字不動。"""

    def __init__(self, src, keep):
        super().__init__(convert_charrefs=False)
        self.src, self.drop_attr, self.keep_attr = src, "data-lang-" + ("en" if keep == "zh" else "zh"), "data-lang-" + keep
        self.lines = [0]
        for m in re.finditer("\n", src):
            self.lines.append(m.end())
        self.out, self.pos, self.skip_tag, self.depth = [], 0, None, 0
        self.feed(src)
        self.close()
        if self.skip_tag:
            sys.exit(f"沒有關閉的 <{self.skip_tag}>")
        self.out.append(src[self.pos:])

    def here(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        start, text = self.here(), self.get_starttag_text()
        end = start + len(text)
        names = {k for k, _ in attrs}
        if self.skip_tag:
            if tag == self.skip_tag and tag not in VOID:
                self.depth += 1
            return
        if self.drop_attr in names:
            self.out.append(self.src[self.pos:start])
            self.pos = end
            if tag not in VOID:
                self.skip_tag, self.depth = tag, 1
        elif self.keep_attr in names:
            self.out.append(self.src[self.pos:start] + re.sub(r"\s" + self.keep_attr + r"(?=[\s>])", "", text, count=1))
            self.pos = end

    def handle_startendtag(self, tag, attrs):
        if not self.skip_tag and self.drop_attr in {k for k, _ in attrs}:
            sys.exit(f"自閉合元素帶語言屬性：{self.get_starttag_text()[:80]}")

    def handle_endtag(self, tag):
        if self.skip_tag and tag == self.skip_tag:
            self.depth -= 1
            if self.depth == 0:
                self.pos = self.src.index(">", self.here()) + 1
                self.skip_tag = None


def text_of(fragment):
    t = re.sub(r"<svg.*?</svg>", "", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()


def json_ld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def structured(path, lang, page, desc):
    if path != "":
        return ""
    url = f"{SITE}/" + ("en/" if lang == "en" else "")
    app = {
        "@context": "https://schema.org", "@type": "SoftwareApplication",
        "name": "名片夾 CardVault" if lang == "zh" else "CardVault",
        "alternateName": ["CardVault", "名片夾", "名片夾 App"] if lang == "zh" else ["CardVault: Business Card Scan"],
        "description": desc, "url": url, "image": f"{SITE}/icon.png",
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "iOS 17, iPadOS 17, macOS 14",
        "downloadUrl": APP_URL, "installUrl": APP_URL, "sameAs": [APP_URL],
        "inLanguage": ["zh-Hant", "en", "ja"],
        "offers": [
            {"@type": "Offer", "price": "0", "priceCurrency": "TWD"},
            {"@type": "Offer", "name": "CardVault Pro", "price": "150", "priceCurrency": "TWD"},
        ],
    }
    site = {"@context": "https://schema.org", "@type": "WebSite", "name": app["name"],
            "alternateName": app["alternateName"], "url": f"{SITE}/"}
    qa = re.findall(r'<details class="qa".*?<summary>(.*?)</summary>\s*<div class="ans">(.*?)</div>', page, flags=re.S)
    if not qa:
        sys.exit("首頁找不到常見問題")
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": text_of(q), "acceptedAnswer": {"@type": "Answer", "text": text_of(a)}} for q, a in qa]}
    return "\n".join(json_ld(x) for x in ((site, app, faq) if lang == "zh" else (app, faq)))


def head_tags(path, lang, title, desc, page):
    zh, en = f"{SITE}/{path}", f"{SITE}/en/{path}"
    url = en if lang == "en" else zh
    e = lambda s: html.escape(s, quote=True)
    tags = [
        f'<link rel="canonical" href="{url}">',
        f'<link rel="alternate" hreflang="zh-Hant" href="{zh}">',
        f'<link rel="alternate" hreflang="en" href="{en}">',
        f'<link rel="alternate" hreflang="x-default" href="{en}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{"CardVault" if lang == "en" else "名片夾 CardVault"}">',
        f'<meta property="og:locale" content="{"en_US" if lang == "en" else "zh_TW"}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:image" content="{SITE}/img/og-{lang}.jpg">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    if path == "" and lang == "zh":  # Google Search Console 擁有權驗證，拿掉就會失效
        tags.append('<meta name="google-site-verification" content="KJQFpKAH4mxOaQsmFEOWBfuGCBeICUiyZbMmYFCYiHk">')
    s = structured(path, lang, page, desc)
    return "\n".join(tags + ([s] if s else []))


def build(path, lang):
    src = open(os.path.join(HERE, "_src", path, "index.html"), encoding="utf-8").read()
    title_en = html.unescape(re.search(r'data-title-en="([^"]*)"', src).group(1))
    title_zh = html.unescape(re.search(r"<title>([^<]*)</title>", src).group(1))
    desc_zh = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', src).group(1))
    title = title_en if lang == "en" else title_zh
    desc = PAGES[path][lang] or desc_zh

    page = "".join(Splitter(src, lang).out)
    if "data-lang-" in page:
        sys.exit(f"{path}（{lang}）還有殘留的語言屬性")
    page = re.sub(r"<html[^>]*>", f'<html lang="{"en" if lang == "en" else "zh-Hant"}">', page, count=1)
    page = re.sub(r"<title>[^<]*</title>", lambda _: f"<title>{html.escape(title, quote=False)}</title>", page, count=1)
    page = re.sub(r'<meta name="description" content="[^"]*">',
                  lambda _: f'<meta name="description" content="{html.escape(desc, quote=True)}">\n' + head_tags(path, lang, title, desc, page), page, count=1)

    if lang == "zh":  # 只給螢幕報讀聽的標籤（畫面上看不到），原始檔寫英文
        for a, b in (("Menu", "選單"), ("Close", "關閉")):
            page = page.replace(f'aria-label="{a}"', f'aria-label="{b}"')

    # 語言切換：連到另一種語言的同一頁
    up = "../" * path.count("/")
    other = (up + "../" + path) if lang == "en" else (up + "en/" + path)
    code, label = ("zh", "中文") if lang == "en" else ("en", "English")
    page, n = re.subn(r'<button class="lang"[^>]*>[^<]*</button>',
                      f'<a class="lang" data-set-lang="{code}" hreflang="{"zh-Hant" if code == "zh" else "en"}" href="{other}">{label}</a>', page)
    if n != 2:
        sys.exit(f"{path}（{lang}）語言切換應有 2 個，找到 {n} 個")

    # 英文頁多一層 en/，共用的圖片與樣式要往上多一層
    if lang == "en":
        page = re.sub(r'((?:src|href)=")((?:\.\./)*)(icon\.png|img/|assets/)', r"\1../\2\3", page)
    dest = os.path.join(HERE, "en" if lang == "en" else "", path)
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)


def not_found():
    body = """<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>找不到這一頁 · 名片夾 CardVault</title>
<link rel="icon" href="/icon.png" type="image/png">
<link rel="stylesheet" href="/assets/chrome.css">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
<main class="wrap doc-head" style="text-align:center;padding-top:120px;padding-bottom:120px;">
  <h1>找不到這一頁</h1>
  <p>網址可能打錯了，或頁面已經搬走。<br><span lang="en">This page doesn't exist.</span></p>
  <p><a href="/">回首頁</a> · <a href="/en/" lang="en">English home</a></p>
</main>
</body>
</html>
"""
    open(os.path.join(HERE, "404.html"), "w", encoding="utf-8").write(body)


def sitemap():
    rows = []
    for path in PAGES:
        alt = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{h}" href="{u}"/>' for h, u in
                      (("zh-Hant", f"{SITE}/{path}"), ("en", f"{SITE}/en/{path}"), ("x-default", f"{SITE}/en/{path}")))
        for u in (f"{SITE}/{path}", f"{SITE}/en/{path}"):
            rows.append(f"  <url>\n    <loc>{u}</loc>{alt}\n  </url>")
    open(os.path.join(HERE, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(rows) + "\n</urlset>\n")
    open(os.path.join(HERE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")


if __name__ == "__main__":
    subprocess.run([sys.executable, os.path.join(HERE, "build-changelog.py")], check=True)
    for p in PAGES:
        for l in ("zh", "en"):
            build(p, l)
    not_found()
    sitemap()
    print(f"完成：{len(PAGES) * 2} 頁、sitemap.xml、robots.txt、404.html")
