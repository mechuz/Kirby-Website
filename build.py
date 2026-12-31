#!/usr/bin/env python3
"""Static site builder for kirbygateliving.com.

Wraps each content/*.html body in templates/base.html and writes the
result into public/. Page metadata lives in an HTML comment block at the
top of each content file:

    <!--meta
    title: Page Title
    description: Meta description.
    path: /some-page/
    nav: about        (which nav item gets aria-current)
    body_attr:  data-page="thank-you"   (optional)
    sitemap: yes|no   (default yes)
    robots: noindex, follow   (optional robots meta)
    analytics: no   (optional: drop the Google tag and lock scripts to this site)
    layout: app     (optional: bare staff-app template, templates/staff-app.html)
    -->

Usage: python3 build.py
"""
import datetime
import email.utils
import hashlib
import json
import pathlib
import re
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).parent
TEMPLATE = (ROOT / "templates" / "base.html").read_text()
# Bare layout for staff web apps (layout: app): no site header, footer, chat or ads tags.
TEMPLATE_APP = (ROOT / "templates" / "staff-app.html").read_text()
CONTENT = ROOT / "content"
PUBLIC = ROOT / "public"

NAV_KEYS = ["home", "about", "al", "mc", "respite", "amenities", "cal", "rates", "reserve", "reviews", "shop", "contact", "blog", "news", "paying"]

ICONS = {
 "dining":   '<path d="M5 3v7a3 3 0 0 0 6 0V3"/><path d="M8 3v18"/><path d="M18 3c-2.2 0-3.5 2.8-3.5 6v4H18v8"/>',
 "home":     '<path d="M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
 "clock":    '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "sparkle":  '<path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/>',
 "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
 "pill":     '<path d="M10.5 3.5l10 10a4.95 4.95 0 0 1-7 7l-10-10a4.95 4.95 0 0 1 7-7z"/><path d="M8.5 8.5l7 7"/>',
 "tree":     '<path d="M12 2l6 9h-4l5 7H5l5-7H6z"/><path d="M12 18v4"/>',
 "car":      '<path d="M5 17h14M3 12l2-5h14l2 5v5H3z"/><circle cx="7.5" cy="17" r="1.5"/><circle cx="16.5" cy="17" r="1.5"/>',
 "heart":    '<path d="M12 21s-7-4.5-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.5-9 9-9 9z"/>',
 "shield":   '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
 "users":    '<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0"/><circle cx="17" cy="9" r="2.5"/><path d="M15 20a5 5 0 0 1 6-4"/>',
 "bed":      '<path d="M3 18v-8a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v8M3 14h18M7 8V6"/>',
 "phone":    '<path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
 "map":      '<path d="M12 21s6-5.5 6-11a6 6 0 0 0-12 0c0 5.5 6 11 6 11z"/><circle cx="12" cy="10" r="2.5"/>',
 "music":    '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
 "scissors": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.1 15.9M14.5 14.5L20 20M8.1 8.1L12 12"/>',
 "book":     '<path d="M4 4h6a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H4zM20 4h-6a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h7z"/>',
 "flame":    '<path d="M12 3c1 3 4 5 4 9a4 4 0 0 1-8 0c0-1.5.5-2.5 1-3.5.5 1.5 1.5 2 2 2 0-3-1-5 1-7.5z"/>',
 "dumbbell": '<path d="M6 8v8M18 8v8M3 10v4M21 10v4M6 12h12"/>',
 "eho":      '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M9 13h6M9 16h6"/>',
 "access":   '<circle cx="12" cy="4" r="1.6"/><path d="M10 8h5l1 5h4M10 8v5h5"/><path d="M8.5 13a4.5 4.5 0 1 0 6 5"/>',
 "brain":    '<path d="M9 4a3 3 0 0 0-3 3v1a3 3 0 0 0-2 5 3 3 0 0 0 2 5v1a3 3 0 0 0 6 0V7a3 3 0 0 0-3-3zM15 4a3 3 0 0 1 3 3v1a3 3 0 0 1 2 5 3 3 0 0 1-2 5v1a3 3 0 0 1-6 0V7a3 3 0 0 1 3-3z"/>',
}
def icon(name):
    body = ICONS[name]
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round" width="26" height="26">' + body + '</svg>')

def parse(src: str, name="content file"):
    m = re.match(r"\s*<!--meta\s*(.*?)-->\s*", src, re.S)
    if not m:
        sys.exit(f"BUILD FAILED — {name} is missing its <!--meta --> block")
    meta = {}
    for line in m.group(1).strip().splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    return meta, src[m.end():]

def write_rounds_sw():
    """Service worker for the Daily Rounds app: lists exactly the versioned files its built pages load."""
    import hashlib, json
    pages = "".join((PUBLIC / d / "index.html").read_text() for d in ("rounds", "rounds/demo"))
    assets = sorted(set(re.findall(r'(?:src|href)="(/(?:assets|rounds)/[^"]+\.(?:js|css|png|webmanifest)(?:\?[^"]*)?)"', pages))
                    | {"/assets/img/mock-survey-192.png"}
                    | {f"/assets/fonts/outfit-{w}.ttf" for w in (400, 500, 600, 700)})
    src = (ROOT / "templates" / "rounds-sw.js").read_text()
    version = hashlib.sha256((src + pages).encode()).hexdigest()[:10]
    (PUBLIC / "rounds" / "sw.js").write_text(src.replace("{{version}}", version).replace("{{assets}}", json.dumps(assets)))


def fhash(path):
    return hashlib.md5(path.read_bytes()).hexdigest()[:8]

def js_hash():
    """One cache-buster for every script that templates/base.html loads with ?v={{js_v}}."""
    js = PUBLIC / "assets" / "js"
    return hashlib.md5(b"".join((js / n).read_bytes() for n in ("main.js", "chat.js", "cookie-consent.js"))).hexdigest()[:8]

def check_unique_images():
    """No photo may appear more than once across the whole site (visual slots only)."""
    import collections
    counts = collections.Counter()
    pat = re.compile(r"/assets/img/([A-Za-z0-9_-]+)\.webp")
    skip_prefixes = ("logo", "favicon", "floorplan")
    for f in CONTENT.glob("*.html"):
        if f.stem.endswith(".head"):
            continue
        for name in pat.findall(f.read_text()):
            if name.startswith(skip_prefixes):
                continue
            counts[name] += 1
    dups = {k: v for k, v in counts.items() if v > 1}
    if dups:
        sys.exit(f"BUILD FAILED — image(s) used more than once: {dups}")

def render_calendar():
    import calendar as _cal, json as _json
    f = CONTENT / "calendar.json"
    if not f.exists():
        return ""
    d = _json.loads(f.read_text())
    month_num = list(_cal.month_name).index(d["month"])
    first_wd = _cal.weekday(d["year"], month_num, 1)      # Mon=0..Sun=6
    lead = (first_wd + 1) % 7                              # Sun-first grid
    ndays = _cal.monthrange(d["year"], month_num)[1]
    out = [f'<div class="center"><p class="eyebrow">Updated Monthly</p>'
           f'<h2>{d["month"]} {d["year"]} at The Pointe</h2></div>']
    out.append('<div class="cal-wrap"><div class="cal-grid">')
    for w in ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]:
        out.append(f'<div class="cal-wd">{w}</div>')
    for _ in range(lead):
        out.append('<div class="cal-cell cal-blank"></div>')
    import html as _h
    for day in range(1, ndays + 1):
        key = str(day)
        special = d.get("special", {}).get(key)
        badge = f'<span class="cal-badge">{_h.escape(special)}</span>' if special else ""
        evs = "".join(
            f'<li><strong>{_h.escape(e.split(" ", 1)[0])}</strong> {_h.escape(e.split(" ", 1)[1])}</li>'
            if " " in e and e.split(" ", 1)[0][0].isdigit() else f"<li>{_h.escape(e)}</li>"
            for e in d["days"].get(key, []))
        wd_name = _cal.day_name[_cal.weekday(d["year"], month_num, day)]
        out.append(f'<div class="cal-cell"><div class="cal-day"><span class="cal-num">{day}</span>'
                   f'<span class="cal-wd-sm">{wd_name[:3]}</span>{badge}</div><ul>{evs}</ul></div>')
    out.append("</div></div>")
    note = d.get("note")
    if note:
        out.append(f'<p class="form-note center" style="margin-top:1.5rem">{note}</p>')
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Blog ("Family Resources")
#
# One file per post in content/blog/<slug>.html, same <!--meta --> block as a
# page plus: date (YYYY-MM-DD, required), headline, excerpt, image, image_alt,
# author, tags (comma separated), keyword, updated (YYYY-MM-DD), status
# (published|draft; drafts are skipped). An optional content/blog/<slug>.head.html
# is injected into <head> (schema, extra meta). The build writes
# /blog/<slug>/index.html, /blog/index.html, /feed.xml and sitemap entries.
# ---------------------------------------------------------------------------
BLOG = CONTENT / "blog"
SITE = "https://www.kirbygateliving.com"
BLOG_TITLE = "Guides & Resources"
BLOG_INDEX_IMAGE = "/assets/img/exterior-front.webp"
BLOG_DEFAULT_CARD_IMAGE = "/assets/img/exterior-front.webp"
ORG = {"@type": "Organization", "name": "The Pointe at Kirby Gate", "url": SITE,
       "logo": {"@type": "ImageObject", "url": SITE + "/assets/img/logo.png"}}


def _ld(data):
    """A JSON-LD <script> block. "</" is escaped inside the JSON so that text from
    a content file or Airtable can never close the tag early."""
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n")


# The tour call to action under every blog post and news page ({{phone_*}} is resolved by render_html).
TOUR_CTA = """<div class="post-cta">
      <h2>Questions about care in East Memphis?</h2>
      <p>Our team answers questions like these every day, with no pressure. Call {{phone_fmt}} or schedule a private tour. Come for the visit, stay for lunch.</p>
      <p class="cta-actions"><a href="/visit/" class="btn btn-primary">Schedule a Tour</a> <a href="tel:{{phone_tel}}" class="btn btn-secondary" data-track="phone">Call {{phone_fmt}}</a></p>
    </div>"""


# Call-back band ({{call_me:<key>}}): a two-field lead form for the pages ads land on.
# Added 2026-11-19: analytics showed ad visitors almost never reached the longer form on
# the contact page (it was started 21 times in the two weeks to Nov 2 and once in the 16
# days after). It is an ordinary lead form (data-lead-form), so main.js screens and sends
# it exactly like the contact form. The main line is written out here because build()
# fills {{phone_*}} in the page template before the body is inserted, so those tokens
# are not resolved inside a content page's body.
_CALL_MAIN = 'Prefer to talk now? Call <a href="tel:9017533449" data-track="phone">(901) 753-3449</a>.'
_CALL_RESERVATIONS = 'Prefer to talk now? Call reservations at <a href="tel:9012475835" data-track="phone">(901) 247-5835</a>.'
CALL_ME_PAGES = {
    # key: (eyebrow, sentence under the heading, hidden "interest" value, page name used in the
    # lead email, extra CSS class, "prefer to talk now" line).
    # The interest is only the page the visitor was on; the hidden message says so, because
    # this form asks for nothing else. The rates, reserve and respite pages give the
    # reservations line, which takes suite reservations and respite bookings. The rates page uses the paper background because
    # the section that follows the band there is already mint.
    "home": ("Questions First?",
             "Leave your name and number, and a member of our team will call you about care, availability and pricing.",
             "Not specified yet", "Home", "", _CALL_MAIN),
    "assisted-living": ("Questions First?",
                        "Leave your name and number, and a member of our team will call you about assisted living, availability and pricing.",
                        "Assisted Living", "Assisted Living", "", _CALL_MAIN),
    "memory-care": ("Questions First?",
                    "Leave your name and number, and a member of our team will call you about memory care, availability and pricing.",
                    "Memory Care", "Memory Care", "", _CALL_MAIN),
    "rates": ("Questions First?",
              "Leave your name and number, and a member of our team will call you to go over suites, pricing and current availability.",
              "Rates &amp; Availability", "Rates and Floor Plans", " call-me-paper", _CALL_RESERVATIONS),
    "reserve": ("Not Ready to Apply?",
                "Leave your name and number, and a member of our team will call you about suites, pricing and next steps.",
                "Questions before applying", "Reserve", "", _CALL_RESERVATIONS),
    "respite": ("Questions First?",
                "Leave your name and number, and a member of our team will call you about a respite stay, availability and pricing.",
                "Respite Care (Short-Term Stay)", "Respite Care", "", _CALL_RESERVATIONS),
}

# The consent line does not link the Terms of Service on purpose: this form asks only for a
# phone call and must not imply text messages.
CALL_ME = """<section class="call-me%(cls)s" id="call-me" aria-labelledby="call-me-h">
  <div class="container call-me-grid">
    <div>
      <p class="eyebrow">%(eyebrow)s</p>
      <h2 id="call-me-h">Have Us Call You</h2>
      <p>%(lead)s</p>
      <p class="call-me-alt">%(alt)s</p>
    </div>
    <div>
      <noscript><style>.call-me-form{display:none}</style><p class="form-note">This form needs JavaScript. Please call us at <a href="tel:9017533449">(901) 753-3449</a>.</p></noscript>
      <form class="contact-form call-me-form" action="/thank-you/" data-lead-form method="POST">
        <input type="hidden" name="_cc" value="mechuz@kirbygateliving.com,community@kirbygateliving.com,reception@kirbygateliving.com">
        <input type="hidden" name="_template" value="table">
        <input type="hidden" name="_subject" value="NEW LEAD — kirbygateliving.com call-back request (%(page)s page)">
        <input type="hidden" name="_next" value="https://www.kirbygateliving.com/thank-you/">
        <input type="hidden" name="_captcha" value="false">
        <input type="hidden" name="_blacklist" value="seeking employment, job opportunity, employment opportunities, my resume, backlinks, seo services, guest post, web design, tourist.com, bitcoin, crypto, casino">
        <input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off">
        <input type="hidden" name="interest" value="%(interest)s">
        <input type="hidden" name="message" value="Call-back request from the short form on the %(page)s page. The visitor gave only a name and phone number. The interest shown is the page they were on, not a choice they made.">
        <div class="call-me-fields">
          <div class="form-row">
            <label for="cm-name">Your name *</label>
            <input type="text" id="cm-name" name="name" required autocomplete="name">
          </div>
          <div class="form-row">
            <label for="cm-phone">Phone *</label>
            <input type="tel" id="cm-phone" name="phone" required autocomplete="tel" inputmode="tel">
          </div>
        </div>
        <p class="form-note call-me-who">Job seekers, vendors and calls for current residents: please call the main line, <a href="tel:9017533449">(901) 753-3449</a>.</p>
        <button type="submit" class="btn btn-primary">Request a Call</button>
        <p class="form-note">By sending this request you agree that our team may call you about your inquiry at the number you give. Sending it does not sign you up for text messages. See our <a href="/privacy-policy/">Privacy Policy</a>. Your information is never sold.</p>
      </form>
    </div>
  </div>
</section>"""


def render_call_me(key):
    """The call-back band for one page. An unknown key stops the build, so a typo in a
    content file can never publish a page with a raw {{call_me:...}} token."""
    if key not in CALL_ME_PAGES:
        raise ValueError("Unknown {{call_me:%s}}; known keys: %s" % (key, ", ".join(sorted(CALL_ME_PAGES))))
    eyebrow, lead, interest, page, cls, alt = CALL_ME_PAGES[key]
    return CALL_ME % {"eyebrow": eyebrow, "lead": lead, "interest": interest, "page": page, "cls": cls, "alt": alt}


def render_html(meta, body, head_extra=""):
    """Wrap a body in templates/base.html. Placeholders inside the body
    ({{phone_fmt}}, {{icon:...}}) are resolved too."""
    import html as _html
    main_phone = meta.get("phone") == "main"
    html = TEMPLATE.replace("{{content}}", body)
    repl = {
        "phone_tel": "9017533449",
        "phone_fmt": "(901) 753-3449",
        "title": _html.escape(meta["title"], quote=False),
        "description": _html.escape(meta.get("description", ""), quote=True),
        "path": meta["path"],
        "year": str(datetime.date.today().year),
        "css_v": fhash(PUBLIC / "assets" / "css" / "main.css"),
        "js_v": js_hash(),
        "head_extra": meta.get("head_extra", "") + head_extra,
        "body_attr": (" " + meta["body_attr"]) if meta.get("body_attr") else "",
    }
    for key in NAV_KEYS:
        repl[f"active_{key}"] = 'aria-current="page"' if meta.get("nav") == key else ""
    for k, v in repl.items():
        html = html.replace("{{%s}}" % k, v)
    html = re.sub(r"\{\{icon:([a-z]+)\}\}", lambda m: icon(m.group(1)), html)
    return html


def _fmt_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


# Headlines from other publishers' feeds, collected by scripts/fetch_news_feeds.py
# (GitHub Actions, every few hours) into content/news_feeds.json.
NEWS_FEEDS = CONTENT / "news_feeds.json"


def load_feed_headlines():
    import json as _json
    if not NEWS_FEEDS.exists():
        return [], ""
    try:
        data = _json.loads(NEWS_FEEDS.read_text())
    except ValueError:
        print("news feeds: content/news_feeds.json is not valid JSON; skipped")
        return [], ""
    items = [i for i in data.get("items", []) if str(i.get("link", "")).startswith(("https://", "http://"))]
    return items, data.get("fetched_at", "")


def _headline_li(i):
    import html as _h
    day = i["published"][:10]
    return (f'<li><a href="{_h.escape(i["link"])}" target="_blank" rel="noopener">{_h.escape(i["title"])}</a>'
            f'<span class="headline-meta">{_h.escape(i["source"])} &middot; <time datetime="{day}">{_fmt_date(day)}</time></span></li>')


def render_feed_headlines(items, fetched_at, limit=30):
    if not items:
        return ""
    updated = f' <span class="headlines-updated">Updated {_fmt_date(fetched_at[:10])}</span>' if fetched_at else ""
    sources = sorted({i["source"] for i in items})
    return (f'<section class="headlines" aria-labelledby="headlines-h"><h2 id="headlines-h">Headlines from across senior living{updated}</h2>'
            f'<p class="headlines-intro">The latest stories from {len(sources)} senior living, aging and benefits publishers. Each headline opens the original article.</p>'
            '<ol class="headline-list">' + "".join(_headline_li(i) for i in items[:limit]) + "</ol></section>")


def render_home_headlines(items, limit=4):
    if not items:
        return ""
    return ('<section class="section section-alt home-news"><div class="container"><p class="eyebrow">Senior Living News</p>'
            '<h2>What families are reading this week</h2><ol class="headline-list headline-cards">'
            + "".join(_headline_li(i) for i in items[:limit])
            + '</ol><p class="center"><a href="/news/" class="btn btn-secondary btn-arrow">All senior living news</a></p></div></section>')


def _rfc822(iso):
    d = datetime.date.fromisoformat(iso)
    dt = datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=datetime.timezone.utc)
    return email.utils.format_datetime(dt)


def load_posts():
    posts = []
    if not BLOG.exists():
        return posts
    for f in sorted(BLOG.glob("*.html")):
        if f.stem.endswith(".head"):
            continue
        meta, body = parse(f.read_text(), f.name)
        if meta.get("status", "published").strip().lower() == "draft":
            continue
        slug = meta.get("slug", f.stem).strip()
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            sys.exit(f"BUILD FAILED — blog slug {slug!r} must be lowercase letters, digits and hyphens")
        if "date" not in meta:
            sys.exit(f"BUILD FAILED — blog post {f.name} has no date")
        datetime.date.fromisoformat(meta["date"])
        if meta.get("updated"):
            datetime.date.fromisoformat(meta["updated"])
        meta["path"] = f"/blog/{slug}/"
        meta.setdefault("nav", "blog")
        headline = meta.get("headline") or meta["title"].split(" | ")[0]
        words = len(re.sub(r"<[^>]+>", " ", body).split())
        head_file = BLOG / (f.stem + ".head.html")
        posts.append({
            "meta": meta, "body": body, "slug": slug, "path": meta["path"], "headline": headline,
            "excerpt": meta.get("excerpt") or meta.get("description", ""),
            "image": meta.get("image", ""), "image_alt": meta.get("image_alt", headline),
            "author": meta.get("author", "The Pointe at Kirby Gate"),
            "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
            "minutes": max(1, round(words / 200)),
            "head_extra": head_file.read_text() if head_file.exists() else "",
        })
    posts.sort(key=lambda p: (p["meta"]["date"], p["slug"]), reverse=True)
    return posts


def _post_card(p):
    import html as _h
    img = p["image"] or BLOG_DEFAULT_CARD_IMAGE
    return (
        f'<article class="card post-card">'
        f'<a href="{p["path"]}" tabindex="-1" aria-hidden="true"><img src="{img}" alt="" loading="lazy"></a>'
        f'<div class="card-body">'
        f'<p class="post-meta"><time datetime="{p["meta"]["date"]}">{_fmt_date(p["meta"]["date"])}</time> &middot; {p["minutes"]} min read</p>'
        f'<h2 class="post-card-title"><a href="{p["path"]}">{_h.escape(p["headline"])}</a></h2>'
        f'<p>{_h.escape(p["excerpt"])}</p>'
        f'<a href="{p["path"]}" class="btn btn-secondary">Read the article</a>'
        f'</div></article>'
    )


def render_post(p, posts):
    import html as _h
    m = p["meta"]
    hero_style = f' style="background-image:url(\'{p["image"]}\')"' if p["image"] else ""
    tags = "".join(f'<li>{_h.escape(t)}</li>' for t in p["tags"])
    tags_html = f'<ul class="post-tags" aria-label="Topics">{tags}</ul>' if tags else ""
    related = [q for q in posts if q["slug"] != p["slug"]][:3]
    related_html = ""
    if related:
        related_html = (
            '<section class="section section-alt"><div class="container">'
            '<p class="eyebrow">Keep reading</p><h2>More family resources</h2>'
            f'<div class="card-grid post-list">{"".join(_post_card(q) for q in related)}</div>'
            '<p class="post-all"><a href="/blog/">All articles</a></p></div></section>'
        )
    body = f"""<section class="hero hero-page hero-post"{hero_style}>
  <div class="container">
    <p class="eyebrow">{BLOG_TITLE}</p>
    <h1>{_h.escape(p["headline"])}</h1>
    <p class="tagline">{_h.escape(p["excerpt"])}</p>
  </div>
</section>
<section class="section">
  <article class="container narrow post">
    <p class="post-meta"><time datetime="{m["date"]}">{_fmt_date(m["date"])}</time> &middot; {_h.escape(p["author"])} &middot; {p["minutes"]} min read</p>
    <div class="post-body">
{p["body"]}
    </div>
    {tags_html}
    {TOUR_CTA}
    <p class="post-all"><a href="/blog/">All articles</a></p>
  </article>
</section>
{related_html}"""
    abs_url = SITE + p["path"]
    article = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": p["headline"], "description": m.get("description", ""),
        "datePublished": m["date"], "dateModified": m.get("updated", m["date"]),
        "author": {"@type": "Organization", "name": "The Pointe at Kirby Gate", "url": SITE},
        "publisher": ORG,
        "mainEntityOfPage": {"@type": "WebPage", "@id": abs_url},
    }
    if p["image"]:
        article["image"] = [SITE + p["image"]]
    if p["tags"]:
        article["keywords"] = ", ".join(p["tags"])
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": BLOG_TITLE, "item": SITE + "/blog/"},
        {"@type": "ListItem", "position": 3, "name": p["headline"], "item": abs_url},
    ]}
    head = (
        _ld(article) + _ld(crumbs)
        + f'<meta property="og:type" content="article">\n'
        f'<meta property="article:published_time" content="{m["date"]}">\n'
        + (f'<meta property="og:image" content="{SITE}{p["image"]}">\n' if p["image"] else "")
        + p["head_extra"]
    )
    return render_html(m, body, head)


def render_blog_index(posts):
    import html as _h
    meta = {
        "title": "Guides & Resources: Assisted Living & Memory Care Guides | The Pointe at Kirby Gate",
        "description": "Plain-language guides for families comparing assisted living and memory care in East Memphis: paying for care, what to look for on a tour, memory loss, and life at The Pointe at Kirby Gate.",
        "path": "/blog/", "nav": "blog",
    }
    cards = "".join(_post_card(p) for p in posts) or '<p>Articles are on the way. Check back soon.</p>'
    body = f"""<section class="hero hero-page" style="background-image:url('{BLOG_INDEX_IMAGE}')">
  <div class="container">
    <p class="eyebrow">{BLOG_TITLE}</p>
    <h1>Guidance for families, from people who do this every day</h1>
    <p class="tagline">Plain answers about assisted living, memory care, paying for care, and daily life in our East Memphis community.</p>
    <p class="tagline">Looking for care itself? See <a href="/memory-care/">memory care in Memphis</a> and <a href="/assisted-living/">assisted living in Memphis</a> at The Pointe at Kirby Gate.</p>
  </div>
</section>
<section class="section">
  <div class="container">
    <aside class="finance-feature"><div><p class="eyebrow">Paying for Care</p><h2>How to pay for assisted living &amp; memory care</h2><p>Savings, the family home, VA Aid &amp; Attendance, long-term care insurance, life insurance, tax breaks and free local help: every option Memphis families use, with current figures.</p></div><a href="/paying-for-senior-living/" class="btn btn-primary btn-arrow">Read the Financing Guide</a></aside>
    <div class="card-grid post-list">{cards}</div>
    <p class="post-subscribe">Get new articles by RSS: <a href="/feed.xml">feed.xml</a></p>
  </div>
</section>"""
    head = _ld({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": meta["title"],
        "url": SITE + "/blog/", "description": meta["description"], "publisher": ORG})
    return render_html(meta, body, head)


def render_feed(posts):
    import html as _h
    items = []
    for p in posts[:20]:
        url = SITE + p["path"]
        items.append(
            f"  <item>\n    <title>{_h.escape(p['headline'])}</title>\n    <link>{url}</link>\n"
            f"    <guid isPermaLink=\"true\">{url}</guid>\n    <pubDate>{_rfc822(p['meta']['date'])}</pubDate>\n"
            f"    <description>{_h.escape(p['excerpt'])}</description>\n  </item>"
        )
    last = _rfc822(posts[0]["meta"]["date"]) if posts else _rfc822(datetime.date.today().isoformat())
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
        f'  <title>The Pointe at Kirby Gate: {BLOG_TITLE}</title>\n  <link>{SITE}/blog/</link>\n'
        '  <description>Guides for families comparing assisted living and memory care in East Memphis.</description>\n'
        f'  <language>en-us</language>\n  <lastBuildDate>{last}</lastBuildDate>\n'
        f'  <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>\n'
        + "\n".join(items) + "\n</channel>\n</rss>\n"
    )


def build_blog():
    """Write the blog pages and feed. Returns [(path, lastmod)] for the sitemap."""
    posts = load_posts()
    entries = []
    for p in posts:
        out = PUBLIC / p["path"].strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_post(p, posts))
        entries.append((p["path"], p["meta"].get("updated", p["meta"]["date"])))
        print(f"built {out.relative_to(ROOT)}")
    (PUBLIC / "blog").mkdir(parents=True, exist_ok=True)
    (PUBLIC / "blog" / "index.html").write_text(render_blog_index(posts))
    (PUBLIC / "feed.xml").write_text(render_feed(posts))
    today = datetime.date.today().isoformat()
    entries.append(("/blog/", posts[0]["meta"]["date"] if posts else today))
    print(f"built blog index + feed.xml ({len(posts)} posts)")
    return entries


# ---------------------------------------------------------------------------
# Senior Living News
#
# A curated page of short summaries that link out to other publishers'
# articles, plus our own updates. One file per item in content/news/<slug>.html
# (the file name is the slug) with a <!--meta --> block: title, source,
# source_url (http(s); the community category may use a site path such as
# /blog/), date (YYYY-MM-DD, the day we posted it), published (the article's
# own date, optional), category (a NEWS_CATEGORIES key) and status
# (published|draft; drafts are skipped), then a short HTML body made of p, a,
# strong, em, ul, ol and li only. The build writes /news/index.html (the newest
# NEWS_PAGE_SIZE items under month headings), /news/archive/<year>/ for anything
# older, /news/feed.xml and sitemap entries.
# ---------------------------------------------------------------------------
NEWS = CONTENT / "news"
NEWS_TITLE = "Senior Living News"
NEWS_INDEX_IMAGE = "/assets/img/exterior-front.webp"
NEWS_INTRO = ("Senior housing, senior care and caregiving news from trusted publishers, gathered every day by our team. "
              "The summaries are ours; the full stories belong to their publishers.")
NEWS_DISCLAIMER = ("We share these links for information only. They are not medical, legal or financial "
                   "advice, and we are not responsible for the content of other websites.")
NEWS_CATEGORIES = {      # meta category -> label on the badge and the filter chip
    "finance": "Paying for care",
    "health": "Health & research",
    "caregiving": "Caregiving & family",
    "policy": "Policy & benefits",
    "industry": "Senior housing",
    "local": "Memphis & Mid-South",
    "community": "Community update",
}
NEWS_PAGE_SIZE = 60      # newest items on /news/; older ones move to /news/archive/<year>/
NEWS_FEED_SIZE = 20      # items in /news/feed.xml and in the ItemList schema
NEWS_TAGS = {"p", "a", "strong", "em", "ul", "ol", "li"}
NEWS_TAG_RE = re.compile(r"</?([a-zA-Z][a-zA-Z0-9]*)")
NEWS_UNSAFE_RE = re.compile(r"</?(script|iframe|style|object|embed|form)\b|\son[a-z]+\s*=|javascript\s*:", re.I)
# The topic filter. The chip row starts hidden, so without JavaScript every item is simply shown.
NEWS_SCRIPT = """<script>
(function () {
  var chips = document.querySelector(".news-chips");
  if (!chips) return;
  chips.hidden = false;
  chips.addEventListener("click", function (e) {
    var chip = e.target.closest("button");
    if (!chip) return;
    var cat = chip.dataset.category;
    chips.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", b === chip ? "true" : "false"); });
    document.querySelectorAll(".news-item").forEach(function (it) { it.hidden = !!cat && it.dataset.category !== cat; });
    document.querySelectorAll(".news-group").forEach(function (g) { g.hidden = !g.querySelector(".news-item:not([hidden])"); });
    var empty = document.querySelector(".news-empty");
    if (empty) empty.hidden = !!document.querySelector(".news-item:not([hidden])");
  });
})();
</script>"""


def _is_http_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def _iso_date(value, what):
    """Normalise a YYYY-MM-DD string, or stop the build with a clear message."""
    try:
        return datetime.date.fromisoformat(value).isoformat()
    except ValueError:
        sys.exit(f"BUILD FAILED — {what} must be a YYYY-MM-DD date, not {value!r}")


def _plain_text(markup):
    """Tags stripped, entities resolved, whitespace collapsed (feed descriptions)."""
    import html as _h
    text = re.sub(r"</?(?:a|strong|em)\b[^>]*>", "", markup)         # inline tags vanish...
    return " ".join(_h.unescape(re.sub(r"<[^>]+>", " ", text)).split())  # ...block tags become spaces


def load_news_items():
    items = []
    if not NEWS.exists():
        return items
    for f in sorted(NEWS.glob("*.html")):
        meta, body = parse(f.read_text(), f.name)
        if meta.get("status", "published").strip().lower() == "draft":
            continue
        slug = f.stem
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            sys.exit(f"BUILD FAILED — news file name {f.name!r} must be lowercase letters, digits and hyphens")
        for key in ("title", "source_url", "date", "category"):
            if not meta.get(key, "").strip():
                sys.exit(f"BUILD FAILED — news item {f.name} has no {key}")
        category = meta["category"].strip().lower()
        if category not in NEWS_CATEGORIES:
            sys.exit(f"BUILD FAILED — news item {f.name} has unknown category {meta['category']!r} "
                     f"(use one of: {', '.join(NEWS_CATEGORIES)})")
        url = meta["source_url"].strip()
        external = _is_http_url(url)
        site_path = category == "community" and re.fullmatch(r"/(?!/)[^\s<>\"'\\]*", url) is not None
        if not (external or site_path):
            sys.exit(f"BUILD FAILED — news item {f.name} source_url must start with http:// or https://"
                     + (" (or / for a page on this site)" if category == "community" else ""))
        if NEWS_UNSAFE_RE.search(body):
            sys.exit(f"BUILD FAILED — news item {f.name} body contains script, iframe, style, object, embed, "
                     "form or an on* attribute")
        bad_tags = {t.lower() for t in NEWS_TAG_RE.findall(body)} - NEWS_TAGS
        if bad_tags:
            sys.exit(f"BUILD FAILED — news item {f.name} body may only use {', '.join(sorted(NEWS_TAGS))} tags, "
                     f"not {', '.join(sorted(bad_tags))}")
        if external and (urllib.parse.urlsplit(url).hostname or "").lower() in ("www.kirbygateliving.com", "kirbygateliving.com"):
            # A full link to one of our own pages is an internal link (same tab, no "full story at" wording).
            parts = urllib.parse.urlsplit(url)
            url = urllib.parse.urlunsplit(("", "", parts.path or "/", parts.query, parts.fragment))
            external = False
        published = meta.get("published", "").strip()
        source = meta.get("source", "").strip()
        if not source:
            source = (urllib.parse.urlsplit(url).hostname or url) if external else "The Pointe at Kirby Gate"
        items.append({
            "meta": meta, "body": body.strip(), "slug": slug, "title": meta["title"].strip(),
            "source": source, "url": url, "external": external,
            "date": _iso_date(meta["date"].strip(), f"news item {f.name} date"),
            "published": _iso_date(published, f"news item {f.name} published") if published else "",
            "category": category, "label": NEWS_CATEGORIES[category], "text": _plain_text(body),
        })
    items.sort(key=lambda i: (i["date"], i["slug"]), reverse=True)
    return items


def _news_abs(i):
    """The item's link as an absolute URL (community items may point at this site)."""
    return i["url"] if i["external"] else SITE + i["url"]


def _news_path(i):
    """The item's own page on this site."""
    return f"/news/{i['slug']}/"


def _news_item(i):
    import html as _h
    href = _h.escape(i["url"])
    target = ' target="_blank" rel="noopener"' if i["external"] else ""
    page = _news_path(i)
    when = _h.escape(i["source"])
    if i["published"]:
        when += f' &middot; Published <time datetime="{i["published"]}">{_fmt_date(i["published"])}</time>'
    when += f' &middot; Shared <time datetime="{i["date"]}">{_fmt_date(i["date"])}</time>'
    more = f'Read the full story at {_h.escape(i["source"])}' if i["external"] else "Read more on our site"
    return (
        f'<article class="news-item news-{i["category"]}" id="{i["slug"]}" data-category="{i["category"]}">'
        f'<p class="news-badge">{_h.escape(i["label"])}</p>'
        f'<h3 class="news-title"><a href="{page}" data-track="news-headline">{_h.escape(i["title"])}</a></h3>'
        f'<p class="news-meta">{when}</p>'
        f'<div class="news-body">{i["body"]}</div>'
        f'<p class="news-more"><a href="{href}"{target}>{more}</a>'
        f' <span class="news-more-sep" aria-hidden="true">&middot;</span> '
        f'<a href="{page}" class="news-family-link" data-track="news-family">What it means for families &rarr;</a></p>'
        f'</article>'
    )


def _news_groups(items):
    """Items (already newest first) grouped under month headings: [("October 2026", [...]), ...]."""
    groups = []
    for i in items:
        d = datetime.date.fromisoformat(i["date"])
        month = f"{d.strftime('%B')} {d.year}"
        if not groups or groups[-1][0] != month:
            groups.append((month, []))
        groups[-1][1].append(i)
    return groups


NEWS_INLINE_CTA = ('<aside class="news-cta"><p class="news-cta-title">Looking at assisted living or memory care for a parent?</p>'
                   '<p>See our suites and today&rsquo;s availability, or come for a visit and stay for lunch.</p>'
                   '<p class="cta-actions"><a href="/visit/" class="btn btn-primary" data-track="news-tour">Book a Visit</a> '
                   '<a href="/rates-floor-plans/" class="btn btn-secondary" data-track="news-rates">See Rates &amp; Availability</a></p></aside>')
# The closing call to action on /news/ and on every news item page ({{phone_*}} is resolved by render_html).
NEWS_VISIT_CTA = """<div class="post-cta news-visit-cta">
      <h2>See The Pointe at Kirby Gate for yourself</h2>
      <p>Pick a day and time that suits you, meet our team and see the suites in East Memphis. Come for the visit, stay for lunch. Questions first? Call {{phone_fmt}}.</p>
      <p class="cta-actions"><a href="/visit/" class="btn btn-primary" data-track="news-visit">Book a visit</a> <a href="/rates-floor-plans/" class="btn btn-secondary" data-track="news-rates">See rates</a></p>
      <p class="news-cta-call"><a href="tel:{{phone_tel}}" data-track="phone">Call {{phone_fmt}}</a></p>
    </div>"""
NEWS_INLINE_AFTER = 3    # the inline tour card follows this many items on /news/


def _news_list(items, inline_cta=False):
    out, n = [], 0
    for month, group in _news_groups(items):
        parts = []
        for i in group:
            parts.append(_news_item(i))
            n += 1
            if inline_cta and n == NEWS_INLINE_AFTER:
                parts.append(NEWS_INLINE_CTA)
        out.append(f'<div class="news-group"><h2 class="news-month">{month}</h2>\n' + "\n".join(parts) + "\n</div>")
    return "\n".join(out)


def _news_chips():
    import html as _h
    chips = ['<button type="button" data-category="" aria-pressed="true">All</button>'] + [
        f'<button type="button" data-category="{key}" aria-pressed="false">{_h.escape(label)}</button>'
        for key, label in NEWS_CATEGORIES.items()]
    return '<div class="news-chips" role="group" aria-label="Show one topic" hidden>' + "".join(chips) + "</div>"


def _news_crumbs(*extra):
    """BreadcrumbList for /news/ and the pages below it; extra = (name, path) pairs."""
    crumbs = [("Home", "/"), (NEWS_TITLE, "/news/"), *extra]
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": name, "item": SITE + path}
        for n, (name, path) in enumerate(crumbs, 1)]}


def render_news_index(items, archive_years, archived=()):
    meta = {
        "title": "Senior Living News: Senior Housing & Senior Care News | The Pointe at Kirby Gate",
        "description": "Daily senior housing and senior care news: assisted living trends, paying for care, health research, caregiving, benefits and the Mid-South, summarized by The Pointe at Kirby Gate in East Memphis.",
        "path": "/news/", "nav": "news",
    }
    listing = _news_list(items, inline_cta=True) or "<p>News items are on the way. Check back soon.</p>"
    archive = ""
    if archive_years:
        links = " &middot; ".join(f'<a href="/news/archive/{y}/">{y}</a>' for y in archive_years)
        archive = f'<p class="news-archive">Older items: {links}</p>'
    body = f"""<section class="hero hero-page" style="background-image:url('{NEWS_INDEX_IMAGE}')">
  <div class="container">
    <p class="eyebrow">For Families</p>
    <h1>{NEWS_TITLE}</h1>
    <p class="tagline">{NEWS_INTRO}</p>
  </div>
</section>
<section class="section">
  <div class="container narrow news">
    {render_feed_headlines(*load_feed_headlines())}
    <h2 class="news-picks-h">Our picks, summarized by our team</h2>
    {_news_chips()}
    <p class="news-empty" hidden>Nothing in this topic yet. Check back soon.</p>
    {listing}
    {archive}
    {NEWS_VISIT_CTA}
    <p class="post-subscribe">Get new items by RSS: <a href="/news/feed.xml">news/feed.xml</a></p>
    <p class="news-disclaimer">{NEWS_DISCLAIMER}</p>
  </div>
</section>
{NEWS_SCRIPT}
{_news_hash_script(archived)}"""
    head = _ld({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": meta["title"],
        "url": SITE + "/news/", "description": meta["description"], "publisher": ORG,
    }) + _ld({
        "@context": "https://schema.org", "@type": "ItemList", "name": NEWS_TITLE,
        "itemListOrder": "https://schema.org/ItemListOrderDescending",
        "numberOfItems": len(items[:NEWS_FEED_SIZE]),
        "itemListElement": [{"@type": "ListItem", "position": n, "name": i["title"], "url": SITE + _news_path(i)}
                            for n, i in enumerate(items[:NEWS_FEED_SIZE], 1)],
    }) + _ld(_news_crumbs())
    return render_html(meta, body, head)


def render_news_archive(year, items, archive_years):
    meta = {
        "title": f"Senior Living News from {year} | The Pointe at Kirby Gate",
        "description": f"Older Senior Living News items from {year}: short summaries of articles about senior housing, paying for care, health research, caregiving and benefits, gathered for families by The Pointe at Kirby Gate.",
        "path": f"/news/archive/{year}/", "nav": "news",
    }
    others = " &middot; ".join(f"<strong>{y}</strong>" if y == year else f'<a href="/news/archive/{y}/">{y}</a>'
                               for y in archive_years)
    body = f"""<section class="hero hero-page" style="background-image:url('{NEWS_INDEX_IMAGE}')">
  <div class="container">
    <p class="eyebrow">{NEWS_TITLE}</p>
    <h1>News archive: {year}</h1>
    <p class="tagline">{NEWS_INTRO}</p>
  </div>
</section>
<section class="section">
  <div class="container narrow news">
    <p class="news-archive"><a href="/news/">Latest news</a> &middot; Archive: {others}</p>
    {_news_chips()}
    <p class="news-empty" hidden>Nothing in this topic for {year}.</p>
    {_news_list(items)}
    <p class="news-disclaimer">{NEWS_DISCLAIMER}</p>
    <p class="post-all"><a href="/news/">Back to the latest news</a></p>
  </div>
</section>
{NEWS_SCRIPT}"""
    head = _ld({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": meta["title"],
        "url": SITE + meta["path"], "description": meta["description"], "publisher": ORG,
    }) + _ld(_news_crumbs((f"{year} archive", meta["path"])))
    return render_html(meta, body, head)


# ---- One page per news item: /news/<slug>/ ------------------------------
# Every published item also gets its own page, so each one has a URL of its own
# in search results and the sitemap, and readers find their way to the rest of
# the site. The page shows only what is already in the item file (headline,
# dates, source and our own summary), never the publisher's text, plus a short
# "What this means for Memphis families" box chosen by topic and the visit CTA.
# Keep the family-box copy generic and factual: no medical claims, no prices, no
# suggestion that Medicaid, TennCare, VA or long-term care insurance is accepted
# (we are private pay), and never "nursing home".
NEWS_RESERVED_SLUGS = {"archive", "feed"}   # paths already used below /news/
NEWS_RELATED = 3                            # "More senior news" items on an item page
NEWS_DESC_MAX = 155                         # meta description length
NEWS_MEMORY_RE = re.compile(r"dementia|alzheimer|memory (?:care|loss)|cognitive decline", re.I)
NEWS_FAMILY = {
    "money": {
        "text": ("Changes to benefits, taxes and costs can shift a family&rsquo;s budget for care. Before a move, it helps to "
                 "add up a parent&rsquo;s income and savings and see how long they would cover the monthly cost of assisted "
                 "living or memory care. The Pointe at Kirby Gate is a private-pay community, and our guide walks through "
                 "the ways Memphis families plan for that cost."),
        "links": [("/paying-for-senior-living/", "How Memphis families pay for senior living")],
    },
    "caregiving": {
        "text": ("Caring for a parent is a big job, and family caregivers need rest too. A short respite stay gives a "
                 "caregiver time to rest, travel or recover while a parent stays in a furnished suite with meals, "
                 "activities, caregivers on site 24 hours a day, and a licensed nurse on site until 9 PM and on call overnight. Our guides cover other ways to share the load."),
        "links": [("/respite-care/", "Respite stays in East Memphis"), ("/blog/", "Guides for family caregivers")],
    },
    "memory": {
        "text": ("If a parent is living with Alzheimer&rsquo;s or another form of dementia, questions about safety and daily "
                 "routines tend to come up sooner or later. Memory care is senior living built for people with memory "
                 "loss, with a calm, secure setting and caregivers trained in dementia care. A parent&rsquo;s doctor is "
                 "the right person to talk to about a diagnosis or treatment."),
        "links": [("/memory-care/", "Memory care in Memphis")],
    },
    "health": {
        "text": ("Health research is a good starting point for a conversation with a parent&rsquo;s doctor, not a reason "
                 "to change anything on your own. If everyday tasks such as meals, medications or bathing are getting "
                 "harder at home, assisted living adds that help while a parent keeps a private suite and their own routine."),
        "links": [("/assisted-living/", "What assisted living includes"), ("/blog/", "Plain-language guides for families")],
    },
    "default": {
        "text": ("News like this is easier to weigh when you have seen a community in person. If you are comparing "
                 "assisted living or memory care in East Memphis, a visit is the quickest way to meet the team, see the "
                 "suites and ask your own questions, with no pressure."),
        "links": [("/visit/", "Book a visit to The Pointe at Kirby Gate")],
    },
}


def _news_family_key(i):
    """Which "What this means for Memphis families" box an item gets."""
    if i["category"] in ("policy", "finance"):
        return "money"
    if NEWS_MEMORY_RE.search(i["title"] + " " + i["text"]):
        return "memory"
    return {"caregiving": "caregiving", "health": "health"}.get(i["category"], "default")


def _news_summary(i):
    """The item's own summary as one line: the first paragraph, cut to NEWS_DESC_MAX at a word boundary."""
    first = re.search(r"<p\b[^>]*>(.*?)</p>", i["body"], re.S)
    text = _plain_text(first.group(1)) if first else i["text"]
    if len(text) <= NEWS_DESC_MAX:
        return text
    cut = text[:NEWS_DESC_MAX - 1].rsplit(" ", 1)[0].rstrip(",;:.-— ")
    return cut + "…"


def _news_related(i, items, n=NEWS_RELATED):
    """Up to n other items, same category first, newest first within each group."""
    others = [o for o in items if o["slug"] != i["slug"]]
    same = [o for o in others if o["category"] == i["category"]]
    rest = [o for o in others if o["category"] != i["category"]]
    return (same + rest)[:n]


def _news_related_card(o):
    import html as _h
    return (f'<li class="news-{o["category"]}"><p class="news-badge">{_h.escape(o["label"])}</p>'
            f'<a href="{_news_path(o)}" data-track="news-related">{_h.escape(o["title"])}</a>'
            f'<span class="headline-meta">{_h.escape(o["source"])} &middot; '
            f'<time datetime="{o["date"]}">{_fmt_date(o["date"])}</time></span></li>')


def render_news_page(i, items):
    import html as _h
    path = _news_path(i)
    abs_url = SITE + path
    summary = _news_summary(i)
    meta = {
        "title": f"{i['title']} | Senior News | The Pointe at Kirby Gate",
        "description": summary,
        "path": path, "nav": "news",
    }
    source = _h.escape(i["source"])
    when = f'Shared <time datetime="{i["date"]}">{_fmt_date(i["date"])}</time>'
    if i["published"]:
        when = f'Published <time datetime="{i["published"]}">{_fmt_date(i["published"])}</time> &middot; ' + when
    if i["external"]:
        attribution = f'Source: <strong>{source}</strong>'
        more = (f'<p class="news-more news-source-link"><a href="{_h.escape(i["url"])}" target="_blank" rel="noopener" '
                f'data-track="news-outbound">Read the full story at {source}</a></p>')
    else:
        attribution = f'From <strong>{source}</strong>'
        more = f'<p class="news-more news-source-link"><a href="{_h.escape(i["url"])}">Read more on our site</a></p>'
    credit = f" The summary above is written by our team; the full story belongs to {source}." if i["external"] else ""
    fam = NEWS_FAMILY[_news_family_key(i)]
    fam_links = "".join(f'<li><a href="{href}" data-track="news-family-link">{label} &rarr;</a></li>'
                        for href, label in fam["links"])
    related = _news_related(i, items)
    related_html = ""
    if related:
        related_html = ('<section class="news-related" aria-labelledby="news-related-h"><h2 id="news-related-h">More senior news</h2>'
                        '<ul class="headline-list">' + "".join(_news_related_card(o) for o in related) + "</ul></section>")
    body = f"""<section class="hero hero-page" style="background-image:url('{NEWS_INDEX_IMAGE}')">
  <div class="container">
    <p class="eyebrow">{NEWS_TITLE} &middot; {_h.escape(i["label"])}</p>
    <h1>{_h.escape(i["title"])}</h1>
  </div>
</section>
<section class="section">
  <div class="container narrow news">
    <nav class="news-crumbs" aria-label="Breadcrumb"><a href="/">Home</a> <span aria-hidden="true">&rsaquo;</span> <a href="/news/">{NEWS_TITLE}</a> <span aria-hidden="true">&rsaquo;</span> <span aria-current="page">{_h.escape(i["label"])}</span></nav>
    <article class="news-item news-article news-{i["category"]}" data-category="{i["category"]}">
      <p class="news-badge">{_h.escape(i["label"])}</p>
      <p class="news-meta">{attribution} &middot; {when}</p>
      <h2 class="news-summary-h">Our summary</h2>
      <div class="news-body">{i["body"]}</div>
      {more}
    </article>
    <aside class="news-family" aria-labelledby="news-family-h">
      <h2 id="news-family-h">What this means for Memphis families</h2>
      <p>{fam["text"]}</p>
      <ul>{fam_links}</ul>
    </aside>
    {NEWS_VISIT_CTA}
    {related_html}
    <p class="post-all"><a href="/news/" data-track="news-all">&larr; All senior living news</a></p>
    <p class="news-disclaimer">{NEWS_DISCLAIMER}{credit}</p>
  </div>
</section>"""
    article = {
        "@context": "https://schema.org", "@type": "NewsArticle",
        "headline": i["title"], "description": summary,
        "datePublished": i["date"], "dateModified": i["date"],
        "articleSection": i["label"],
        "image": [SITE + NEWS_INDEX_IMAGE],
        "author": {"@type": "Organization", "name": "The Pointe at Kirby Gate", "url": SITE},
        "publisher": ORG,
        "mainEntityOfPage": {"@type": "WebPage", "@id": abs_url},
        "url": abs_url,
    }
    if i["external"]:
        original = {"@type": "NewsArticle", "url": i["url"],
                    "publisher": {"@type": "Organization", "name": i["source"]}}
        if i["published"]:
            original["datePublished"] = i["published"]
        article["isBasedOn"] = original
        article["citation"] = original
    else:
        article["isBasedOn"] = _news_abs(i)
    head = (
        _ld(article) + _ld(_news_crumbs((i["title"], path)))
        + f'<meta property="article:published_time" content="{i["date"]}">\n'
        + f'<meta property="article:section" content="{_h.escape(i["label"], quote=True)}">\n'
    )
    html = render_html(meta, body, head)
    return html.replace('<meta property="og:type" content="website">', '<meta property="og:type" content="article">', 1)


def _news_hash_script(archived):
    """/news/#<slug> links shared before items had their own pages: an item still on
    /news/ is simply scrolled to (by the browser, with or without JavaScript) and
    highlighted; an item that has moved to the archive is sent to its own page."""
    return ("<script>\n(function () {\n"
            f"  var moved = {json.dumps(sorted(archived))};\n"
            "  function land() {\n"
            "    var slug = decodeURIComponent(location.hash.slice(1));\n"
            "    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) return;\n"
            "    var el = document.getElementById(slug);\n"
            "    if (el && el.classList.contains(\"news-item\")) {\n"
            "      document.querySelectorAll(\".news-target\").forEach(function (t) { t.classList.remove(\"news-target\"); });\n"
            "      var all = document.querySelector('.news-chips button[data-category=\"\"]');\n"
            "      if (el.hidden && all) all.click();\n"
            "      el.classList.add(\"news-target\"); el.scrollIntoView();\n"
            "    } else if (moved.indexOf(slug) !== -1) location.replace(\"/news/\" + slug + \"/\");\n"
            "  }\n"
            "  land();\n"
            "  window.addEventListener(\"hashchange\", land);\n"
            "})();\n</script>")


def render_news_feed(items):
    import html as _h
    out = []
    for i in items[:NEWS_FEED_SIZE]:
        out.append(
            f"  <item>\n    <title>{_h.escape(i['title'])}</title>\n    <link>{SITE}{_news_path(i)}</link>\n"
            f"    <guid isPermaLink=\"false\">{SITE}/news/#{i['slug']}</guid>\n    <pubDate>{_rfc822(i['date'])}</pubDate>\n"
            f"    <category>{_h.escape(i['label'])}</category>\n    <description>{_h.escape(i['text'])}</description>\n  </item>"
        )
    last = _rfc822(items[0]["date"]) if items else _rfc822(datetime.date.today().isoformat())
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
        f'  <title>The Pointe at Kirby Gate: {NEWS_TITLE}</title>\n  <link>{SITE}/news/</link>\n'
        f'  <description>{_h.escape(NEWS_INTRO)}</description>\n'
        f'  <language>en-us</language>\n  <lastBuildDate>{last}</lastBuildDate>\n'
        f'  <atom:link href="{SITE}/news/feed.xml" rel="self" type="application/rss+xml"/>\n'
        + "\n".join(out) + "\n</channel>\n</rss>\n"
    )


def build_news():
    """Write the news page, one page per item, the archive pages and feed. Returns
    [(path, lastmod)] for the sitemap. Items published from Airtable by
    scripts/publish_from_airtable.py are ordinary content/news/ files, so each gets
    its page on the next build without any extra step."""
    items = load_news_items()
    for i in items:
        if i["slug"] in NEWS_RESERVED_SLUGS:
            sys.exit(f"BUILD FAILED — news item {i['slug']}.html: the slug {i['slug']!r} is reserved; rename the file")
    by_year = {}
    for i in items[NEWS_PAGE_SIZE:]:
        by_year.setdefault(i["date"][:4], []).append(i)
    archive_years = sorted(by_year, reverse=True)
    (PUBLIC / "news").mkdir(parents=True, exist_ok=True)
    # Item pages from an earlier build whose file has since been deleted or set to draft.
    live = {i["slug"] for i in items}
    for old in (PUBLIC / "news").glob("*/index.html"):
        if old.parent.name not in live and old.parent.name not in NEWS_RESERVED_SLUGS and "news-article" in old.read_text():
            old.unlink()
            if not any(old.parent.iterdir()):
                old.parent.rmdir()
    archived = [i["slug"] for i in items[NEWS_PAGE_SIZE:]]
    (PUBLIC / "news" / "index.html").write_text(render_news_index(items[:NEWS_PAGE_SIZE], archive_years, archived))
    (PUBLIC / "news" / "feed.xml").write_text(render_news_feed(items))
    today = datetime.date.today().isoformat()
    entries = [("/news/", items[0]["date"] if items else today)]
    for i in items:
        out = PUBLIC / "news" / i["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_news_page(i, items))
        entries.append((_news_path(i), i["date"]))
    for year in archive_years:
        out = PUBLIC / "news" / "archive" / year / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_news_archive(year, by_year[year], archive_years))
        entries.append((f"/news/archive/{year}/", by_year[year][0]["date"]))
        print(f"built {out.relative_to(ROOT)}")
    print(f"built news index + {len(items)} news item pages + news/feed.xml")
    return entries



DOORLOOP_FEED = ("https://kirbygate.app.doorloop.com/api/units/listings/mits/json/no_id/1"
                 "?partnerKey=doorLoopListingSites&subdomain=kirbygate"
                 "&filter_rentalAppListed=true&filter_showPropertyList=false")
DOORLOOP_APPLY = "https://kirbygate.app.doorloop.com/tenant-portal/rental-applications/listing?source=CompanyLink"
# Stripe Payment Link for the $199 reservation deposit. Paste the
# buy.stripe.com URL here and rebuild — every deposit button appears.
STRIPE_DEPOSIT_URL = ""
STRIPE_DEPOSIT_AMOUNT = "$199"
DL_TYPES = {
    "companion": "Companion Suite", "studio": "Standard Studio",
    "lgstudio": "Large Studio", "onebed": "One Bedroom", "mc": "Memory Care Suite",
}

# Display cap per suite type, applied at build time to the live DoorLoop feed.
# The site shows at most this many open suites of a type (lowest room numbers
# first) and leaves the other open ones off the page entirely; DoorLoop itself
# is not changed. Set by ownership on 2026-10-28 ("only show 3 memory care
# units available for now"). Delete an entry to show every open suite again.
DL_SHOW_MAX = {"mc": 3}
# Suite types shown as waiting list only, with none available, whatever DoorLoop
# says. Set by ownership on 2026-10-29 for the shared (companion) suites.
# Remove a type to show its live availability again.
DL_WAITLIST_ONLY = {"companion"}


def _dl_room_no(u):
    m = re.search(r"\d+", u.get("room", ""))
    return (int(m.group()) if m else 10 ** 6, u.get("room", ""))


def _dl_apply_caps(units):
    """Keep at most DL_SHOW_MAX[type] open suites per type, in the feed's order."""
    drop = set()
    for t, cap in DL_SHOW_MAX.items():
        open_units = sorted((u for u in units if u["type"] == t and u["available"]), key=_dl_room_no)
        drop.update((u["type"], u["room"]) for u in open_units[cap:])
        if len(open_units) > cap:
            print(f"doorloop: showing {cap} of {len(open_units)} open {t} suites (DL_SHOW_MAX)")
    kept = [u for u in units if (u["type"], u["room"]) not in drop]
    return [dict(u, available=False) if u["type"] in DL_WAITLIST_ONLY else u for u in kept]


def _dl_classify(rent, sqft, name):
    if "memory care" in name.lower() or rent == 5450:
        return "mc"
    if sqft >= 420: return "onebed"
    if sqft >= 350: return "lgstudio"
    if sqft >= 250: return "studio"
    return "companion"

# --- Fourthwall merch shop -------------------------------------------------
# /merch/ shows the live Fourthwall catalog. The build pulls every public
# product from the Storefront API "all" collection using the storefront token
# in the FOURTHWALL_STOREFRONT_TOKEN environment variable (a GitHub Actions
# secret), caches it in content/fourthwall.json, and renders {{merch_products}}.
# No token, an API error or an empty shop falls back to the cache, then to a
# "launching soon" message, so the build never fails because of the shop.
FOURTHWALL_SHOP = "https://the-pointe-kirby-gate-shop.fourthwall.com"
FOURTHWALL_API = "https://storefront-api.fourthwall.com/v1"

def _fw_price(v):
    p = (v or {}).get("unitPrice") or {}
    try:
        return float(p.get("value")), (p.get("currency") or "USD")
    except (TypeError, ValueError):
        return None, "USD"

def fetch_fourthwall():
    import json as _json, os, urllib.request
    cache = CONTENT / "fourthwall.json"
    token = os.environ.get("FOURTHWALL_STOREFRONT_TOKEN", "").strip()
    if token:
        try:
            products, page = [], 0
            while page < 20:
                q = urllib.parse.urlencode({"storefront_token": token, "currency": "USD", "size": 50, "page": page})
                req = urllib.request.Request(f"{FOURTHWALL_API}/collections/all/products?{q}",
                                             headers={"User-Agent": "kirbygateliving-build/1.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = _json.load(r)
                items = data.get("results") or data.get("products") or data.get("data") or []
                for p in items:
                    slug = (p.get("slug") or "").strip()
                    name = (p.get("name") or "").strip()
                    if not slug or not name:
                        continue
                    st = p.get("state") or {}
                    st = st.get("type", "") if isinstance(st, dict) else st
                    if str(st).upper() in ("HIDDEN", "ARCHIVED", "UNAVAILABLE", "DRAFT"):
                        continue
                    imgs = [i.get("url") for i in (p.get("images") or []) if isinstance(i, dict) and i.get("url")]
                    prices = [pr for pr, _ in (_fw_price(v) for v in (p.get("variants") or [])) if pr is not None]
                    products.append({"name": name, "slug": slug, "image": imgs[0] if imgs else "",
                                     "price_from": min(prices) if prices else None,
                                     "price_varies": len(set(prices)) > 1,
                                     "url": f"{FOURTHWALL_SHOP}/products/{slug}"})
                if not (data.get("paging") or {}).get("hasNextPage"):
                    break
                page += 1
            cache.write_text(_json.dumps(products, indent=1))
            print(f"fourthwall: {len(products)} products")
            return products
        except Exception as e:  # keep building with the cached catalog
            print(f"fourthwall: fetch failed ({e}); using cache", file=sys.stderr)
    try:
        return _json.loads(cache.read_text())
    except Exception:
        return []

def render_merch_products(products):
    import html as _h
    if not products:
        return ('<div class="merch-soon center narrow"><p class="eyebrow">Launching Soon</p>'
                '<h2>The First Collection Is on Its Way</h2>'
                '<p>We&rsquo;re putting the finishing touches on our first shirts, mugs and totes. '
                'Check back soon, or visit the shop to see what&rsquo;s new.</p>'
                f'<a href="{FOURTHWALL_SHOP}" target="_blank" rel="noopener" class="btn btn-primary">Visit the Shop</a></div>')
    cards = []
    for p in products:
        price = ""
        if p.get("price_from") is not None:
            price = ("From " if p.get("price_varies") else "") + f"${p['price_from']:,.2f}"
        img = (f'<img src="{_h.escape(p["image"], quote=True)}" alt="{_h.escape(p["name"], quote=True)}" loading="lazy" width="600" height="600">'
               if p.get("image") else '<div class="merch-noimg" aria-hidden="true"></div>')
        cards.append(
            f'<a class="merch-card" href="{_h.escape(p["url"], quote=True)}" target="_blank" rel="noopener" data-track="merch">'
            f'{img}<span class="merch-name">{_h.escape(p["name"])}</span>'
            f'<span class="merch-price">{price}</span><span class="merch-cta">Shop now &rarr;</span></a>')
    return '<div class="merch-grid">' + "".join(cards) + "</div>"

def fetch_doorloop():
    """Refresh content/doorloop.json from the public DoorLoop listings feed.
    Units with a non-empty Availability.UnitAvailabilityURL are open to apply;
    everything else is leased. Falls back silently to the cached file."""
    import json as _json, urllib.request, datetime as _dt
    cache = CONTENT / "doorloop.json"
    try:
        req = urllib.request.Request(DOORLOOP_FEED, headers={"User-Agent": "kirbygateliving-build/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = _json.load(r)
        units = []
        for p in data["PhysicalProperty"]["Property"]:
            name = (p.get("PropertyID", {}).get("unitName") or "").strip()
            ils = p.get("ILS_Unit", {})
            u = (ils.get("Units", {}).get("Unit") or [{}])[0]
            rent = u.get("MarketRent") or u.get("UnitRent") or 0
            sqft = u.get("MaxSquareFeet") or 0
            apply_url = (ils.get("Availability", {}) or {}).get("UnitAvailabilityURL") or ""
            if not name or not rent:
                continue
            photo = ""
            for fl in (ils.get("File") or []):
                if fl.get("FileType") == "Photo" and fl.get("Caption") == "Unit Photo" and fl.get("Src"):
                    photo = fl["Src"]; break
            amen_fix = {"Wheel Chair": "Wheelchair Accessible", "WheelChair": "Wheelchair Accessible", "Heat": "Heating"}
            amen = [amen_fix.get(a.get("Description", ""), a.get("Description", ""))
                    for a in (ils.get("Amenity") or []) if a.get("Description")]
            units.append({
                "room": name.replace(" - Memory Care", ""),
                "type": _dl_classify(rent, sqft, name),
                "sqft": sqft, "rent": rent, "photo": photo,
                "desc": (u.get("Description") or "").strip(),
                "amen": amen,
                "available": bool(apply_url), "apply_url": apply_url,
            })
        if units:
            cache.write_text(_json.dumps({
                "fetched": _dt.date.today().isoformat(), "units": units}, indent=1))
            print(f"doorloop: {sum(1 for u in units if u['available'])} of {len(units)} listed units available")
    except Exception as e:
        print(f"doorloop fetch skipped ({e}); using cached data")

def doorloop_tokens():
    import json as _json, datetime as _dt
    cache = CONTENT / "doorloop.json"
    tok = {}
    if not cache.exists():
        for t in DL_TYPES:
            tok[f"dl_badge_{t}"] = ""
        tok["dl_units"] = "<p class=\"center\">Call reservations at (901) 247-5835 for today&rsquo;s availability.</p>"
        tok["dl_updated"] = ""
        tok["dl_from_companion"] = "$2,800"
        return tok
    data = _json.loads(cache.read_text())
    units = _dl_apply_caps(data["units"])
    for t in DL_TYPES:
        tu = [u for u in units if u["type"] == t]
        n = sum(1 for u in tu if u["available"])
        if n:
            tok[f"dl_badge_{t}"] = f'<span class="avail-badge">{n} available now</span>'
        else:
            tok[f"dl_badge_{t}"] = ('<span class="avail-badge off">Waiting list &middot; none available</span>' if t in DL_WAITLIST_ONLY
                                    else '<span class="avail-badge off">Currently leased &middot; join the waitlist</span>')
    comp = [u["rent"] for u in units if u["type"] == "companion" and u["available"]] or            [u["rent"] for u in units if u["type"] == "companion"]
    tok["dl_from_companion"] = "${:,.0f}".format(min(comp)) if comp else "$2,800"
    avail = sorted([u for u in units if u["available"]], key=lambda u: (u["rent"], u["room"]))
    groups = {}
    for u in avail:
        groups.setdefault((u["type"], u["sqft"], u["rent"]), []).append(u)
    cards = []
    for (t, sqft, rent), us in sorted(groups.items(), key=lambda kv: kv[0][2]):
        rooms = ", ".join(u["room"].replace("Room ", "") for u in us)
        label = "1 suite available" if len(us) == 1 else f"{len(us)} suites available"
        cards.append(
            '<div class="unit-card">'
            f'<div class="unit-room">{DL_TYPES[t]}</div>'
            f'<div class="unit-type">{label} &middot; Room{"s" if len(us) > 1 else ""} {rooms}</div>'
            f'<div class="unit-meta">{sqft} sq ft &middot; <strong>${rent:,.0f}/mo</strong>'
            + (" &middot; all care included" if t == "mc" else "")
            + "</div>"
            f'<a href="{us[0]["apply_url"] or DOORLOOP_APPLY}" target="_blank" rel="noopener" class="btn btn-primary btn-arrow" data-track="apply" data-plan="{t}">Apply for This Suite</a>'
            "</div>")
    tok["dl_units"] = "\n".join(cards) if cards else         '<p class="center">Every suite is spoken for at the moment &mdash; <a href="' + DOORLOOP_APPLY + '" target="_blank" rel="noopener">join the waiting list</a> or call (901) 247-5835.</p>'
    d = _dt.date.fromisoformat(data["fetched"])
    tok["dl_updated"] = "Live availability from our resident system &middot; updated " + d.strftime("%B %-d, %Y")

    FP_FB = {"studio": "/assets/img/floorplan-studio.png", "mc": "/assets/img/floorplan-studio.png",
             "lgstudio": "/assets/img/floorplan-studio-deluxe.png", "onebed": "/assets/img/floorplan-1bed.png",
             "companion": ""}
    import html as _h2
    rows = []
    by_type = {}
    for u in units:
        by_type.setdefault(u["type"], []).append(u)
    def _disp_rent(tu):
        return min((u["rent"] for u in tu if u["available"]), default=min(u["rent"] for u in tu))
    for t, tu in sorted(by_type.items(), key=lambda kv: _disp_rent(kv[1])):
        n_avail = sum(1 for u in tu if u["available"])
        rent = _disp_rent(tu)
        sqft = max(u["sqft"] for u in tu)
        photo = next((u.get("photo", "") for u in tu if u.get("photo")), "") or FP_FB.get(t, "")
        desc = next((u.get("desc", "") for u in tu if u.get("desc")), "")
        teaser = desc.split(". ")[0].strip()
        if teaser and not teaser.endswith("."): teaser += "."
        amen = next((u.get("amen", []) for u in tu if u.get("amen")), [])[:5]
        chips = "".join(f"<li>{_h2.escape(a)}</li>" for a in amen)
        if n_avail:
            badge = f'<span class="avail-badge">{n_avail} available now</span>'
            cta = f'<a href="/reserve/?type={t}" class="btn btn-primary btn-arrow">Reserve</a>'
        else:
            badge = ('<span class="avail-badge off">Waiting list &middot; none available</span>' if t in DL_WAITLIST_ONLY
                     else '<span class="avail-badge off">Currently leased</span>')
            cta = '<a href="/contact-us/?interest=apply" class="btn btn-secondary">Join the Waiting List</a>'
        img_html = f'<img src="{photo}" alt="{DL_TYPES[t]} floor plan" loading="lazy">' if photo else ""
        extra = " &middot; all care included" if t == "mc" else ""
        rows.append(f"""<div class="room-row">
  <div class="room-media">{img_html}</div>
  <div class="room-info">
    <h3>{DL_TYPES[t]}</h3>
    <p class="room-meta">{sqft} sq ft{extra}</p>
    <p class="room-desc">{_h2.escape(teaser)}</p>
    <ul class="amen-chips room-chips">{chips}</ul>
  </div>
  <div class="room-book">
    <div class="room-price">${rent:,.0f}<small>/mo</small></div>
    {badge}
    {cta}
  </div>
</div>""")
    tok["dl_rooms"] = "\n".join(rows)

    if STRIPE_DEPOSIT_URL:
        tok["stripe_deposit"] = (
            f'<a href="{STRIPE_DEPOSIT_URL}" target="_blank" rel="noopener" class="btn btn-primary btn-lg btn-arrow" '
            f'data-track="deposit">Secure Your Suite &mdash; {STRIPE_DEPOSIT_AMOUNT} Deposit</a>'
            '<p class="form-note" style="margin-top:0.6rem">Payment is processed by Stripe on a secure stripe.com page.</p>')
    else:
        tok["stripe_deposit"] = (
            "<p>As soon as your application arrives, our team sends you a secure payment "
            f"request for the {STRIPE_DEPOSIT_AMOUNT} deposit &mdash; usually the same business day. "
            "Once it\u2019s in, your suite comes off the market.</p>")

    # Reservation wizard step-2 cards: only types with availability, tagged by stay
    FP_FALLBACK = {"studio": "/assets/img/floorplan-studio.png", "mc": "/assets/img/floorplan-studio.png",
                   "lgstudio": "/assets/img/floorplan-studio-deluxe.png", "onebed": "/assets/img/floorplan-1bed.png",
                   "companion": ""}
    wiz = []
    for (t, sqft, rent), us in sorted(groups.items(), key=lambda kv: kv[0][2]):
        stay = "mc" if t == "mc" else "al"
        label = "1 suite open" if len(us) == 1 else f"{len(us)} suites open"
        img = next((u["photo"] for u in us if u.get("photo")), "") or FP_FALLBACK.get(t, "")
        img_tag = f'<span class="wiz-card-img"><img src="{img}" alt="{DL_TYPES[t]} floor plan" loading="lazy"></span>' if img else ""
        import html as _h
        desc = next((u.get("desc", "") for u in us if u.get("desc")), "")
        amen = next((u.get("amen", []) for u in us if u.get("amen")), [])
        teaser = desc.split(". ")[0].strip()
        if teaser and not teaser.endswith("."): teaser += "."
        wiz.append(
            f'<button type="button" class="wiz-card" data-stay="{stay}" data-key="{t}" data-type="{DL_TYPES[t]}" '
            f'data-price="${rent:,.0f}/mo" data-apply="{us[0]["apply_url"] or DOORLOOP_APPLY}" data-img="{img}" '
            f'data-desc="{_h.escape(desc, quote=True)}" data-amen="{_h.escape("|".join(amen), quote=True)}">'
            + img_tag +
            f'<span class="wiz-card-name">{DL_TYPES[t]}</span>'
            f'<span class="wiz-card-price">${rent:,.0f}<small>/mo</small></span>'
            f'<span class="wiz-card-meta">{sqft} sq ft &middot; {label}'
            + (" &middot; all care included" if t == "mc" else "") + "</span>"
            + (f'<span class="wiz-card-desc">{_h.escape(teaser, quote=False)}</span>' if teaser else "")
            + "</button>")
    wiz.append(
        '<button type="button" class="wiz-card" data-stay="respite" data-key="respite" data-type="Respite Suite" '
        'data-price="billed daily" data-apply="/respite-care/#book" '
        'data-desc="A cozy, fully furnished suite made up and waiting — warm linens, a comfortable bed, and everything your loved one needs for a short stay." '
        'data-amen="Fully Furnished|Linens &amp; Housekeeping|Chef-Prepared Meals|Medication Support|24-Hour Care Team|Full Activity Calendar">'
        '<span class="wiz-card-name">Furnished Respite Suite</span>'
        '<span class="wiz-card-price">Daily rate</span>'
        '<span class="wiz-card-meta">Cozy furnished suite &middot; 7-day minimum &middot; pick your dates next</span>'
        "</button>")
    tok["dl_wizard"] = "\n".join(wiz)
    return tok

def build():
    check_unique_images()
    year = str(datetime.date.today().year)
    css_v = fhash(PUBLIC / "assets" / "css" / "main.css")
    js_v = js_hash()
    fetch_doorloop()
    _dl_tokens = doorloop_tokens()
    sitemap_paths = []
    for f in sorted(CONTENT.glob("*.html")):
        if f.stem.endswith(".head"):
            continue
        meta, body = parse(f.read_text(), f.name)
        html = TEMPLATE_APP if meta.get("layout", "").strip() == "app" else TEMPLATE
        if meta.get("analytics", "yes").strip() == "no":
            # Staff/private pages: no Google tag, and only our own scripts may run.
            html = re.sub(r"\s*<!--analytics-->.*?<!--/analytics-->", "", html, flags=re.S)
            html = re.sub(r"script-src [^;]*;", "script-src 'self';", html, count=1)
            html = re.sub(r"connect-src [^;]*;", "connect-src 'self';", html, count=1)
            html = re.sub(r"frame-src [^;]*;", "frame-src 'none';", html, count=1)
            html = re.sub(r"form-action [^;]*;", "form-action 'none';", html, count=1)
        body = re.sub(r"\{\{icon:([a-z]+)\}\}", lambda m: icon(m.group(1)), body)
        if "{{calendar}}" in body:
            body = body.replace("{{calendar}}", render_calendar())
        if "{{merch_products}}" in body:
            body = body.replace("{{merch_products}}", render_merch_products(fetch_fourthwall()))
        if "{{news_headlines}}" in body:
            body = body.replace("{{news_headlines}}", render_home_headlines(load_feed_headlines()[0]))
        if "{{dl_" in body:
            for _k, _v in _dl_tokens.items():
                body = body.replace("{{%s}}" % _k, _v)
        if "{{call_me:" in body:
            body = re.sub(r"\{\{call_me:([^}]*)\}\}", lambda m: render_call_me(m.group(1).strip()), body)
            if body.count('id="call-me"') > 1:
                raise ValueError("{{call_me:...}} is used more than once in %s" % f.name)
        import html as _html
        main_phone = meta.get("phone") == "main"
        repl = {
            "phone_tel": "9017533449",
            "phone_fmt": "(901) 753-3449",
            "title": _html.escape(meta["title"], quote=False),
            "description": _html.escape(meta.get("description", ""), quote=True),
            "path": meta["path"],
            "content": body,
            "year": year,
            "css_v": css_v,
            "js_v": js_v,
            "head_extra": (('<meta name="robots" content="%s">\n  ' % _html.escape(meta["robots"].strip(), quote=True)) if meta.get("robots") else "") + meta.get("head_extra", ""),
            "body_attr": (" " + meta["body_attr"]) if meta.get("body_attr") else "",
            # cache-busting versions for the mock survey app's own files
            "ms_css_v": fhash(PUBLIC / "assets" / "css" / "mock-survey.css"),
            "ms_js_v": fhash(PUBLIC / "assets" / "js" / "mock-survey.js"),
            "ms_cfg_v": fhash(PUBLIC / "assets" / "js" / "mock-survey-config.js"),
            "ms_demo_v": fhash(PUBLIC / "assets" / "js" / "rounds-demo-backend.js"),
            "sp_css_v": fhash(PUBLIC / "surveypass" / "surveypass.css") if (PUBLIC / "surveypass" / "surveypass.css").exists() else "",
            "sp_brand_v": fhash(PUBLIC / "surveypass" / "brand.js") if (PUBLIC / "surveypass" / "brand.js").exists() else "",
            "app_icon": meta.get("icon", "/assets/img/favicon-32.png").strip(),
            "kg_theme_v": fhash(PUBLIC / "assets" / "css" / "rounds-kirby.css"),
        }
        for key in NAV_KEYS:
            repl[f"active_{key}"] = 'aria-current="page"' if meta.get("nav") == key else ""
        for k, v in repl.items():
            html = html.replace("{{%s}}" % k, v)
        html = re.sub(r"\{\{icon:([a-z]+)\}\}", lambda m: icon(m.group(1)), html)
        # Support per-page head extras stored in a sibling file
        extra_file = CONTENT / (f.stem + ".head.html")
        if extra_file.exists():
            html = html.replace("</head>", extra_file.read_text() + "\n</head>")
        path = meta["path"]
        out = PUBLIC / path.strip("/") / "index.html" if path != "/" else PUBLIC / "index.html"
        if f.stem == "404":
            out = PUBLIC / "404.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html)
        if meta.get("sitemap", "yes") != "no" and f.stem != "404":
            sitemap_paths.append(path)
        print(f"built {out.relative_to(ROOT)}")
    write_rounds_sw()

    blog_entries = build_blog()
    news_entries = build_news()
    today = datetime.date.today().isoformat()
    urls = "\n".join(
        [f"  <url><loc>https://www.kirbygateliving.com{p}</loc><lastmod>{today}</lastmod></url>"
         for p in sitemap_paths]
        + [f"  <url><loc>https://www.kirbygateliving.com{p}</loc><lastmod>{lm}</lastmod></url>"
           for p, lm in blog_entries + news_entries]
    )
    (PUBLIC / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>\n"
    )
    (PUBLIC / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: https://www.kirbygateliving.com/sitemap.xml\n"
    )
    # GitHub Pages custom domain
    (PUBLIC / "CNAME").write_text("www.kirbygateliving.com\n")
    build_redirects()
    print(f"built sitemap.xml ({len(sitemap_paths) + len(blog_entries) + len(news_entries)} urls) + robots.txt")

def build_redirects():
    """GitHub Pages ignores public/_redirects (a Netlify/Cloudflare convention),
    so emit a meta-refresh stub for each legacy URL listed there. The stub is
    noindex + canonical to the target so search engines consolidate on the new URL."""
    rfile = PUBLIC / "_redirects"
    if not rfile.exists():
        return
    n = 0
    for line in rfile.read_text().splitlines():
        parts = line.split()
        if len(parts) < 2 or parts[0].startswith("#"):
            continue
        src, dst = parts[0], parts[1]
        target = dst if dst.startswith("http") else "https://www.kirbygateliving.com" + dst
        out = PUBLIC / src.strip("/") / "index.html"
        if out.exists() and "<!-- redirect stub -->" not in out.read_text():
            sys.exit(f"BUILD FAILED — redirect {src} collides with a real page")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            "<!doctype html><!-- redirect stub --><html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>Redirecting…</title><meta name=\"robots\" content=\"noindex\">"
            f"<link rel=\"canonical\" href=\"{target}\">"
            f"<meta http-equiv=\"refresh\" content=\"0; url={target}\">"
            f"<script>location.replace(\"{target}\")</script></head>"
            f"<body><p>This page has moved to <a href=\"{target}\">{target}</a>.</p></body></html>\n"
        )
        n += 1
    print(f"built {n} redirect stubs from _redirects")

if __name__ == "__main__":
    build()
