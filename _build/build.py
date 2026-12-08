#!/usr/bin/env python3
"""Static site generator for altherix.in.
Run from the repo root:  python3 _build/build.py
Writes plain HTML files; GitHub Pages serves them as-is (Jekyll ignores _build/)."""
import json, os, re, subprocess, sys, datetime
from html import escape as E
from urllib.parse import quote
sys.path.insert(0, os.path.dirname(__file__))
from content import *  # noqa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = []
V = "19"  # asset cache-buster

def write(path, html):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(html)

def url_for(path):
    return SITE + "/" + path.replace("index.html", "")

TODAY = datetime.date.today().isoformat()

def _git(*args):
    try:
        return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return None

def git_dates(rel):
    """(first, last) commit dates of a generated file, or (None, None) if it isn't committed yet."""
    r = _git("log", "--follow", "--format=%cs", "--", rel)
    dates = r.stdout.split() if r and r.returncode == 0 else []
    return (dates[-1], dates[0]) if dates else (None, None)

def committed_text(rel):
    r = _git("show", f"HEAD:{rel}")
    return r.stdout if r and r.returncode == 0 else None

def changed_since_commit(rel):
    """True if the file on disk differs from the last commit (or was never committed)."""
    old = committed_text(rel)
    if old is None:
        return True
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read() != old

def last_modified(rel):
    return TODAY if changed_since_commit(rel) else (git_dates(rel)[1] or TODAY)

def dot(items):
    # keep each separator attached to the item before it, so wrapped lines never start with "·"
    return "\u00a0· ".join(E(t).replace(" ", "\u00a0") if len(t) < 18 else E(t) for t in items)

# ── chrome ───────────────────────────────────────────────────────────────────
NAV = [("Services", "/#services", "services"), ("Work", "/case-studies/", "case-studies"),
       ("Products", "/products/", "products"), ("Downloads", "/downloads/", "downloads"), ("About", "/#about", "about"), ("Careers", "/careers.html", "careers")]

def head(title, desc, path, jsonld=None, og_type="website", noindex=False, og_image="/assets/og.png", og_w=1200, og_h=630):
    u = url_for(path)
    ld = "".join(f'\n<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    robots = '\n<meta name="robots" content="noindex">' if noindex else ""
    canonical = "" if noindex else f'\n<link rel="canonical" href="{u}">'
    verify = ""
    if GOOGLE_SITE_VERIFICATION:
        verify += f'\n<meta name="google-site-verification" content="{E(GOOGLE_SITE_VERIFICATION)}">'
    if BING_SITE_VERIFICATION:
        verify += f'\n<meta name="msvalidate.01" content="{E(BING_SITE_VERIFICATION)}">'
    return f"""<!DOCTYPE html>
<html lang="en-IN" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">{robots}{canonical}{verify}
<meta name="theme-color" content="#020D34">
<meta name="color-scheme" content="dark">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{u}">
<meta property="og:site_name" content="Altherix">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{SITE}{og_image}">
<meta property="og:image:width" content="{og_w}">
<meta property="og:image:height" content="{og_h}">
<meta property="og:locale" content="en_IN">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{SITE}{og_image}">
<link rel="icon" href="/assets/icon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/assets/icon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="/assets/icon-180.png">
<link rel="preload" href="/assets/fonts/inter-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={V}">
<script src="/assets/site.js?v={V}" defer></script>{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
"""

def nav(active=""):
    cur = ' aria-current="page"'
    links = "".join(f'<li><a href="{h}"{cur if k == active else ""}>{n}</a></li>' for n, h, k in NAV)
    mlinks = "".join(f'<a href="{h}">{n}</a>' for n, h, k in NAV)
    return f"""<header class="nav">
  <div class="ct">
    <a class="brand" href="/" aria-label="Altherix, home"><img src="/assets/mark-96.webp" width="28" height="28" alt="">ALTHERIX</a>
    <nav aria-label="Main"><ul class="nav-links">{links}</ul></nav>
    <a class="btn btn-p nav-cta" href="/#contact">Talk to an Engineer</a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-label="Open menu"><span></span></button>
  </div>
</header>
<div class="mobile-menu" id="mobile-menu">
  <nav aria-label="Mobile">{mlinks}</nav>
  <a class="btn btn-p" href="/#contact">Talk to an Engineer</a>
  <div class="mm-meta"><a href="mailto:{EMAIL}">{EMAIL}</a><a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a><a href="{LINKEDIN}" rel="noopener" target="_blank">LinkedIn</a></div>
</div>
"""

def footer():
    svc = "".join(f'<li><a href="/services/{s["slug"]}/">{s["name"]}</a></li>' for s in SERVICES)
    svc += '<li><a href="/services/enterprise-integration/#cloud">Cloud &amp; DevOps</a></li>'
    ind = "".join(f'<li><a href="/#build">{n}</a></li>' for n, *_ in BUILDS)
    return f"""<footer class="foot">
  <div class="ct">
    <div class="foot-top">
      <div class="foot-brand">
        <a class="brand" href="/"><img src="/assets/mark-96.webp" width="28" height="28" alt="" loading="lazy">ALTHERIX</a>
        <p class="foot-tag">Modern Software.<br>Intelligent Systems.<br>Real Business Value.</p>
        <p class="foot-sub meta">Transforming Software, Amplifying Value.</p>
        <p class="foot-sub meta">Coonoor, Tamil Nadu, India. Platforms in production in the UK and Ghana.</p>
        <p class="foot-sub meta">Altherix is a brand of {LEGAL_NAME}, a One Person Company.</p>
      </div>
      <div><h2 class="label">Services</h2><ul>{svc}</ul></div>
      <div><h2 class="label">What we build</h2><ul>{ind}</ul></div>
      <div><h2 class="label">Company</h2><ul><li><a href="/#about">About</a></li><li><a href="/case-studies/">Case Studies</a></li><li><a href="/products/">Products</a></li><li><a href="/downloads/">Downloads</a></li><li><a href="/careers.html">Careers</a></li><li><a href="/#csr">The Johnson Initiative</a></li><li><a href="/#contact">Contact</a></li><li><a href="/privacy/">Privacy policy</a></li></ul></div>
      <div><h2 class="label">Contact</h2><ul><li><a href="mailto:{EMAIL}">{EMAIL}</a></li><li><a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a></li><li><a href="{LINKEDIN}" rel="noopener" target="_blank">LinkedIn</a></li></ul></div>
    </div>
    <div class="foot-bot meta">
      <span>© <span data-year>2026</span> {LEGAL_NAME}{(" · CIN " + CIN) if CIN else ""}</span>
      <span>Registered office: {", ".join(ADDRESS)} · <a href="/privacy/">Privacy policy</a></span>
    </div>
  </div>
</footer>
</body>
</html>
"""

ORG = {
  "@context": "https://schema.org", "@type": ["Organization", "ProfessionalService"], "name": "Altherix",
  "legalName": LEGAL_NAME, "identifier": {"@type": "PropertyValue", "propertyID": "CIN", "value": CIN}, "url": SITE + "/", "logo": SITE + "/assets/icon-512.png",
  "slogan": "Transforming Software, Amplifying Value.",
  "email": EMAIL, "telephone": "+91-8152923515", "sameAs": [LINKEDIN], "areaServed": ["IN", "GB"],
  "address": {"@type": "PostalAddress", "streetAddress": "D No 5/1247-N1, Stanely Park, Ottupattarai",
              "addressLocality": "Coonoor", "addressRegion": "Tamil Nadu", "postalCode": "643105", "addressCountry": "IN"},
}

def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}

def crumbs(items):
    parts = [f'<a href="{u}">{E(n)}</a>' for n, u in items[:-1]] + [f'<span aria-current="page">{E(items[-1][0])}</span>']
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<span class="sep" aria-hidden="true">/</span>'.join(parts) + '</nav>'

# ── hero visual ──────────────────────────────────────────────────────────────
def hero_svg():
    W, H = 440, 470
    tiers = [("Experience", 40, [150, 240, 330, 420]),
             ("Apps", 135, [190, 300, 410]),
             ("APIs · AI", 230, [140, 210, 280, 350, 420]),
             ("Data", 325, [190, 300, 410]),
             ("Cloud", 420, [245, 355])]
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="viz-t"><title id="viz-t">System layers: experience, applications, APIs and AI, data, and cloud, connected by data flows.</title>']
    for name, y, xs in tiers:
        ti = [t[0] for t in tiers].index(name)
        out.append(f'<g class="viz-row" style="--t:{ti}"><text class="viz-label" x="0" y="{y+3.5}">{E(name)}</text>'
                   f'<line class="viz-tier" x1="118" y1="{y}" x2="{W}" y2="{y}"/></g>')
    paths = []
    for a in range(len(tiers) - 1):
        _, y1, xs1 = tiers[a]; _, y2, xs2 = tiers[a + 1]
        for i, x1 in enumerate(xs1):
            for j, x2 in enumerate(xs2):
                if abs(i / max(1, len(xs1) - 1) - j / max(1, len(xs2) - 1)) <= 0.4:
                    my = (y1 + y2) / 2
                    paths.append(f"M{x1} {y1+6} C{x1} {my} {x2} {my} {x2} {y2-6}")
    out.append('<g class="viz-links">' + "".join(f'<path class="viz-line" d="{p}"/>' for p in paths) + '</g>')
    out.append('<g class="viz-flows">' + "".join(f'<path class="viz-flow" d="{p}" style="animation-delay:-{(k*1.3)%9:.1f}s"/>' for k, p in enumerate(paths) if k % 3 == 0) + '</g>')
    for ti, (name, y, xs) in enumerate(tiers):
        for i, x in enumerate(xs):
            if ti == 2 and i == 2:
                out.append(f'<circle class="viz-core" cx="{x}" cy="{y}" r="6" style="--t:{ti}"/>')
            else:
                out.append(f'<circle class="viz-node" cx="{x}" cy="{y}" r="5" style="--t:{ti}"/>')
    out.append("</svg>")
    return "\n".join(out)

# ── components ───────────────────────────────────────────────────────────────
IMG = {  # name: (width, height) of the 1600px version
    "office-v2": (1600, 859), "cms-overview-v2": (1600, 909), "cms-leaders-v2": (1600, 767),
    "missions-dashboard-v2": (1600, 470), "codegate-test": (1600, 955), "codegate-admin": (1600, 955),
    "art-software": (1111, 941), "art-modernization": (1600, 901), "art-ai": (1600, 901), "art-integration": (1600, 901),
    "art-cloud": (972, 881), "bc-erp": (1060, 596), "hotel-ops": (700, 338), **{f"hrms-{n}": (1600, 870) for n in ["dashboard", "attendance", "payslip", "tasks"]}, "johnson-suit": (800, 1000), "art-codegate": (1600, 901), "art-remote": (1600, 900), "art-404": (1600, 900), "lumen-operator": (1600, 891), "lumen-editor": (1600, 891), "lumen-themes": (1600, 891), "lumen-output": (1600, 868), "lumen-bible-operator": (1600, 891), "lumen-bible-output": (1600, 868), "lumen-hindi-output": (1600, 868), **{f"acms-{n}": (1568, 764) for n in ["dashboard", "finance", "attendance", "visitors"]}, "acms-timeline": (1546, 764),
    **{f"ind-{n}": (500, 500) for n in ["manufacturing", "healthcare", "finance", "education", "logistics", "global"]},
}

def pic(name, alt, sizes="(min-width:1240px) 1160px, 100vw", lazy=True, cls=""):
    w, h = IMG[name]
    load = ' loading="lazy"' if lazy else ''
    srcset = f"/assets/img/{name}-800.webp 800w, /assets/img/{name}-1600.webp {w}w" if w > 800 else f"/assets/img/{name}-1600.webp {w}w"
    return (f'<picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}">'
            f'<img src="/assets/img/{name}-1600.jpg" width="{w}" height="{h}" alt="{E(alt)}"{load} decoding="async"{(" class=" + chr(34) + cls + chr(34)) if cls else ""}></picture>')

def art(name, sizes="(min-width:1000px) 560px, 100vw", lazy=False):
    """Decorative illustration beside a page heading."""
    return f'<figure class="hero-art" aria-hidden="true">{pic(name, "", sizes, lazy)}</figure>'

SERVICE_ART = {"software-engineering": "art-software", "modernization": "art-modernization", "ai-automation": "art-ai", "enterprise-integration": "art-integration"}


def proj_rows():
    return "".join(f'<div class="row proj-row rv"><div class="proj-thumb{' is-shot' if p.get('shot_alt') else ''}"{'' if p.get('shot_alt') else ' aria-hidden="true"'}>{pic(p["art"], p.get("shot_alt", ""), "(min-width:960px) 220px, 100vw")}</div><div><span class="label">{E(p["label"])}</span><h3 class="h3-lg" style="margin-top:.6rem">{E(p["title"])}</h3><p class="meta">{E(p["client"])}</p></div><p class="body">{E(p["body"])}{('<span class="meta proj-note">' + E(p["note"]) + '</span>') if p.get("note") else ""}</p></div>' for p in PROJECTS)

def shot(name, alt, caption=None, sizes="(min-width:1240px) 1160px, 100vw"):
    """A product screenshot in a quiet browser frame."""
    cap = f'<figcaption class="meta">{E(caption)}</figcaption>' if caption else ""
    return f'<figure class="shot rv"><div class="shot-frame" aria-hidden="false">{pic(name, alt, sizes)}</div>{cap}</figure>'

def cs_panel(c):
    h = c["headline"]
    subs = "".join(f"<div><b>{E(v)}</b>{E(l)}</div>" for v, l in c["metrics"][1:3] if v != "Live")
    status = '<span class="status">Live in production</span>' if c.get("featured") else "<span></span>"
    client = f'<p class="meta">{E(c["client"])}</p>' if c.get("client") else ""
    return f"""<article class="cs rv">
  <div class="cs-metric">
    <div><div class="cs-big">{E(h[0])}</div><div class="cs-big-l">{E(h[1])}</div></div>
    <div class="cs-sub">{subs}</div>
  </div>
  <div class="cs-body">
    <div><span class="label">{E(c['category'])}</span>{'<span class="recent-tag">Most recent</span>' if c.get("featured") else ""}<h3 class="h3-lg" style="margin-top:.6rem">{E(c['title'])}</h3>{client}</div>
    <div class="cs-ps"><div><span class="label">Problem</span><p>{E(c['problem'])}</p></div><div><span class="label">Solution</span><p>{E(c['solution'])}</p></div></div>
    <p class="stack-line">{dot(c['tech'][:8])}</p>
    <div class="cs-foot">{status}<a class="more" href="/case-studies/{c['slug']}/">Read the case study <span class="arr" aria-hidden="true">→</span></a></div>
  </div>
</article>"""

def cs_row(c):
    return f"""<a class="row cs-row" href="/case-studies/{c['slug']}/">
  <span class="n">{E(c['headline'][0])}<small>{E(c['headline'][1])}</small></span>
  <span><span class="label">{E(c['category'])}</span><span class="h3" style="display:block">{E(c['title'])}</span></span>
  <span class="body">{E(c['oneliner'])}</span>
  <span class="arr" aria-hidden="true">→</span>
</a>"""

def contact_section(heading="Have a difficult software problem?", lede="Whether you're modernizing a legacy platform, integrating enterprise systems, or figuring out where AI actually fits, start with a conversation with our engineering team."):
    opts = "".join(f"<option>{s['name']}</option>" for s in SERVICES) + "<option>Cloud &amp; DevOps</option><option>Not sure yet</option>"
    return f"""<section class="sec contact-sec" id="contact" aria-labelledby="contact-h">
  <div class="ct two even">
    <div class="rv">
      <span class="label">Contact</span>
      <h2 class="h2" id="contact-h" style="margin-top:1.25rem">{heading}</h2>
      <p class="lede" style="margin-top:1.25rem">{lede}</p>
      <dl class="contact-dl">
        <div><dt>Email</dt><dd><a href="mailto:{EMAIL}">{EMAIL}</a></dd></div>
        <div><dt>Phone</dt><dd><a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a></dd></div>
        <div><dt>LinkedIn</dt><dd><a href="{LINKEDIN}" target="_blank" rel="noopener">linkedin.com/company/altherix</a></dd></div>
        <div><dt>Registered office</dt><dd>{'<br>'.join(ADDRESS)}</dd></div>
      </dl>
    </div>
    <form class="form rv" id="contact-form" novalidate aria-label="Contact form">
      <div class="row2">
        <div><label for="f-name">Name</label><input id="f-name" name="name" autocomplete="name" required></div>
        <div><label for="f-email">Work email</label><input id="f-email" name="email" type="email" autocomplete="email" required></div>
      </div>
      <div class="row2">
        <div><label for="f-company">Company <span class="opt">(optional)</span></label><input id="f-company" name="company" autocomplete="organization"></div>
        <div><label for="f-topic">Area <span class="opt">(optional)</span></label><select id="f-topic" name="topic"><option value="">Choose one</option>{opts}</select></div>
      </div>
      <div><label for="f-msg">What are you working on?</label><textarea id="f-msg" name="message" required aria-describedby="f-hint"></textarea><p class="meta" id="f-hint" style="margin-top:.4rem">The system, the problem, and what a good outcome looks like.</p></div>
      <button class="btn btn-p" type="submit">Talk to an Engineer</button>
      <p class="meta">This opens your email app with the message addressed to {EMAIL}. An engineer replies within one working day. <a href="/privacy/">Privacy policy</a>.</p>
      <p class="form-ok" id="form-ok" role="status" aria-live="polite"></p>
    </form>
  </div>
</section>"""

def sec_head(label, title, lede=None, hid=None, split=True):
    idattr = f' id="{hid}"' if hid else ""
    right = f'<p class="lede">{lede}</p>' if lede else ""
    return f'<div class="sec-hd{" split" if (split and lede) else ""} rv"><div><span class="label">{label}</span><h2 class="h2"{idattr} style="margin-top:1.25rem">{title}</h2></div>{right}</div>'

# ── HOME ─────────────────────────────────────────────────────────────────────
def home():
    path = "index.html"
    outcomes = [("80+", "API modules", "Church Management System on .NET 9 and Azure", "/case-studies/church-management-system/"),
                ("7", "Organisational levels", "One reporting system, Global Office to local assembly", "/case-studies/missions-office-enterprise-system/"),
                ("6", "Dashboard modules", "Statistics, strategic-plan scorecard and data completeness", "/case-studies/missions-office-enterprise-system/")]
    out_html = "".join(f'<a class="outcome" href="{s}"><span class="n">{n}</span><span class="l">{l}</span><span class="s">{d}</span></a>' for n, l, d, s in outcomes)

    svc_rows = ""
    for s in SERVICES:
        svc_rows += f"""<div class="row svc-row rv">
  <span class="idx">{s['n']}</span>
  <a class="svc-thumb" href="/services/{s['slug']}/" tabindex="-1" aria-hidden="true">{pic(SERVICE_ART[s['slug']], "", "(min-width:960px) 220px, 100vw")}</a>
  <div><h3 class="h3-lg">{s['name']}</h3><p class="body">{E(s['short'])}</p><p class="stack-line">{dot(s['tech'][:6])}</p><a class="more" href="/services/{s['slug']}/" aria-label="{s['name']}: learn more">Learn more <span class="arr" aria-hidden="true">→</span></a></div>
  <ul>{''.join(f'<li>{E(x)}</li>' for x in s['list'])}</ul>
</div>"""
    svc_rows += """<div class="row svc-row rv">
  <span class="idx">05</span>
  <a class="svc-thumb" href="/services/enterprise-integration/#cloud" tabindex="-1" aria-hidden="true">""" + pic("art-cloud", "", "(min-width:960px) 220px, 100vw") + """</a>
  <div><h3 class="h3-lg">Cloud &amp; DevOps</h3><p class="body">Part of every engagement, and available on its own: pipelines, hardened infrastructure and monitoring that catches problems before your users do.</p><p class="stack-line">Azure · Azure DevOps · GitHub Actions · AWS S3</p><a class="more" href="/services/enterprise-integration/#cloud" aria-label="Cloud and DevOps: learn more">Learn more <span class="arr" aria-hidden="true">→</span></a></div>
  <ul><li>CI/CD pipelines</li><li>Cloud infrastructure</li><li>Monitoring &amp; alerting</li><li>Cloud migration</li></ul>
</div>"""

    panels = "\n".join(cs_panel(CASE[s]) for s in ["church-management-system", "missions-office-enterprise-system"])

    ai_areas = [("AI grading, checked by tests", "In CodeGate, hidden tests decide whether code works. AI only scores quality against a written rubric and summarises each answer for a reviewer."),
                ("Agents behind a permission gate", "Mandate, in development: an AI agent can act on ERP data only through approved actions, and risky ones wait for a person."),
                ("Automation that needs no model", "In our client platforms, recurring events and data-completeness checks run as scheduled background jobs. No AI required."),
                ("A person can always see why", "Where AI makes a judgement, the reasoning is shown and a person can override it.")]
    ai_html = "".join(f'<div><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in ai_areas)

    layers = [("Experience", "Web apps and dashboards", ["React 18", "TypeScript", "MUI", "Alpine.js", "Chart.js"]),
              ("Applications", "Domain logic and workflows", [".NET 9", "ASP.NET Core", "Laravel 12", "PHP 8.2"]),
              ("APIs, services & AI", "Contracts between systems", ["REST", "SignalR", "Hangfire", "LLM integration"]),
              ("Data", "Records, reporting and exports", ["SQL Server", "MySQL", "EF Core", "dompdf"]),
              ("Cloud & DevOps", "Run, release and observe", ["Azure (UK South)", "Azure App Service", "Azure DevOps", "Gated releases"])]
    layer_html = "".join(f'<li class="layer"><div><h3 class="h3">{n}</h3><p class="meta">{sub}</p></div><p class="stack-line">{dot(t)}</p></li>' for n, sub, t in layers)

    inds = "".join(f'<div class="ind rv"><div class="ind-art" aria-hidden="true">{pic("ind-" + art, "", "(min-width:1080px) 360px, (min-width:760px) 45vw, 100vw")}</div><h3 class="h3">{n}</h3><p class="body">{d}</p>' + (f'<a class="more" href="{href}">{lt} <span class="arr" aria-hidden="true">→</span></a>' if href else '') + '</div>' for n, art, d, href, lt in BUILDS)


    fits = [("Your records live in spreadsheets and paper.", "Members, customers, stock or bookings tracked in Excel files and registers that nobody fully trusts.", "/case-studies/church-management-system/", "How we replaced paper registers"),
            ("Your tools don't talk to each other.", "Invoices typed in twice, reports assembled by hand, the same customer in three systems.", "/services/enterprise-integration/", "How we'd connect them"),
            ("You need reporting people can trust.", "Figures from many branches or teams, each person seeing only their part, with exports that show where numbers came from.", "/case-studies/missions-office-enterprise-system/", "Seven-level reporting we built")]
    fit_html = "".join(f'<div class="fit rv"><h3 class="h3">{a}</h3><p class="body">{b}</p><a class="more" href="{s}">{n} <span class="arr" aria-hidden="true">→</span></a></div>' for a, b, s, n in fits)
    whys = [("You work with the builders.", "No account managers or hand-offs. The engineers on your first call design, build and deploy your system."),
            ("You get our full attention.", "We take on a small number of clients at a time, so your project is never one of fifty."),
            ("Our work is live.", "The platforms we build run in production on Azure, and we keep running them. We'll walk you through how they're built."),
            ("Start small, decide later.", "Begin with a written assessment or a single module. If it works, we carry on. If not, you haven't committed much."),
            ("Competitive pricing.", "Engineering from India at rates well below UK, European and US agencies, to the same production standards. Defined work gets a fixed price, so there are no surprises."),
            ("Fast delivery.", "Working software in your hands within two weeks of starting, and a new increment every two weeks after that. No months of silence before a demo.")]
    why_html = "".join(f'<div class="rv"><h3 class="h3">{a}</h3><p class="body">{b}</p></div>' for a, b in whys)
    assess_mail = f"mailto:{EMAIL}?subject=" + "System%20assessment"
    eng = [("A call with an engineer", "30 minutes, free. You describe the system and what a good outcome looks like. You talk to someone who builds, not a salesperson."),
           ("A written assessment", "We look at the existing system, code and data, and send back what we found: what's there, the risks and two or three options."),
           ("A scoped proposal", "Fixed scope, milestones and price for defined work, or a monthly team for ongoing work. You choose."),
           ("Working software every two weeks", "Each increment is deployed to a staging environment you can use, and reviewed with you before the next one starts."),
           ("Go live, then stay", "Deployment, monitoring and handover documentation. We keep supporting the system after launch.")]
    eng_html = "".join(f'<li><span class="idx">0{i+1}</span><span><b>{a}</b>{b}</span></li>' for i, (a, b) in enumerate(eng))
    principles = [("We improve before we replace.", "Existing systems often contain years of business knowledge. We modernize intelligently instead of rewriting everything unnecessarily."),
                  ("Engineers stay close to the problem.", "Architecture, development and delivery remain connected. The people who scope your system build it and support it."),
                  ("Production is the finish line.", "We care about deployment, reliability, observability and real-world operation — not just prototypes."),
                  ("Technology follows the problem.", "We choose the architecture and stack for the problem in front of us, rather than forcing every project into the same solution.")]
    pr_html = "".join(f'<div class="row pr-row rv"><span class="idx">0{i+1}</span><h3 class="h3-lg">{t}</h3><p class="body">{d}</p></div>' for i, (t, d) in enumerate(principles))

    practices = [("Security", ["Role-based access across production platforms", "Hierarchy-scoped queries: users retrieve only their own data", "Secrets kept out of code"]),
                 ("Reliability", ["Logging, monitoring and alerting", "Backups kept in good order", "Scheduled work handled by background jobs"]),
                 ("Delivery", ["CI/CD on Azure DevOps", "Gated releases to production", "Code review, with tests written alongside code"]),
                 ("Governance", ["Audit trails on enterprise platforms", "Exports stamped with scope, period and origin", "Access enforced at the data layer, not only the UI"])]
    prac_html = "".join(f'<div class="rv"><h3 class="h3">{t}</h3><ul>{"".join(f"<li>{i}</li>" for i in items)}</ul></div>' for t, items in practices)


    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    faq_html = "".join(f'<div class="row pr-row"><span class="idx">0{i+1}</span><h3 class="h3">{E(q)}</h3><p class="body">{E(a)}</p></div>' for i, (q, a) in enumerate(FAQ))
    jsonld = [ORG, {"@context": "https://schema.org", "@type": "WebSite", "name": "Altherix", "url": SITE + "/"}, faq_ld]
    html = head(SEO["home"]["seo_title"], SEO["home"]["seo_desc"], path, jsonld) + nav() + f"""
<main id="main">

<section class="hero" aria-labelledby="hero-h">
  <div class="hero-glow" aria-hidden="true"></div>
  <div class="ct">
    <div>
      <span class="label">Modern Software · Intelligent Systems · Real Business Value</span>
      <h1 class="h1" id="hero-h"><span>We extend, connect</span> <span>and modernize</span> <span class="sig">the systems you run.</span></h1>
      <p class="kw-sub">{E(SEO["home"]["kw_sub"])}</p>
      <p class="lede">Custom web platforms, integrations between the tools you already use, and upgrades to software that's holding you back. Designed, built and supported by one engineering team, from first call to production.</p>
      <ul class="hero-points"><li>Fixed prices, well below UK and European agency rates</li><li>Working software within two weeks of starting</li></ul>
      <div class="btns">
        <a class="btn btn-p" href="#contact">Talk to an Engineer</a>
        <a class="btn btn-s" href="#work">Explore Our Work</a>
      </div>
    </div>
    <div class="hero-viz">{hero_svg()}</div>
  </div>
</section>

<section class="sec" aria-labelledby="proof-h" style="padding-top:0;border-top:0">
  <div class="ct">
    <h2 class="label" id="proof-h" style="margin-bottom:1.25rem">Live in production</h2>
    <div class="outcomes rv">{out_html}</div>
    <p class="proof-note meta">From the platforms we built and still run. Select one to read the case study.</p>
  </div>
</section>

<section class="sec" id="fit" aria-labelledby="fit-h">
  <div class="ct">
    {sec_head("Who we work with", "Three situations we're built for.", "Organisations in India, the UK and Europe with software that already matters to the business.", "fit-h")}
    <div class="fit-grid">{fit_html}</div>
    <p class="meta" style="margin-top:1.5rem">Not a fit: brochure websites or games.</p>
  </div>
</section>

<section class="sec" id="why" aria-labelledby="why-h">
  <div class="ct">
    {sec_head("Why Altherix", "Senior attention. <span class='mute'>No hand&#8209;offs.</span>", "What working with a focused engineering team means for you.", "why-h")}
    <div class="grid2 why-grid">{why_html}</div>
    <div class="offer-grid">
      <div class="offer rv"><span class="label">Start here</span><h3 class="h3-lg">Get a written assessment of your system.</h3><p class="body">We review your existing software, data and process, and send back what we found: the risks, the options and what each would take. A clear starting point before you commit to a build.</p><a class="btn btn-p" href="{assess_mail}">Ask for an assessment</a></div>
      <div class="offer rv"><span class="label">Referrals</span><h3 class="h3-lg">Know someone who needs software built?</h3><p class="body">When someone you refer becomes a client, you both get 5 to 10% off.</p><a class="btn btn-s" href="#contact">Refer someone</a></div>
    </div>
  </div>
</section>

<section class="sec" id="services" aria-labelledby="svc-h">
  <div class="ct">
    {sec_head("Services", "Engineering for real&#8209;world complexity.", "The engineers who scope your system are the ones who build it, deploy it and keep it running.", "svc-h")}
    <div class="rows">{svc_rows}</div>
  </div>
</section>

<section class="sec" id="work" aria-labelledby="work-h">
  <div class="ct">
    {sec_head("Our work", "What we've built.", "Platforms for an international church organisation in the UK and Ghana, an ERP implementation for a German health brand, and an operations platform for a hotel group.", "work-h")}
    <div class="shots-2">
      {shot("cms-overview-v2", "Church Management System overview screen: transfer approvals, member, group and event totals, and a membership summary by age group.", "Church Management System, overview (names and logo blurred)", "(min-width:1000px) 570px, 100vw")}
      {shot("missions-dashboard-v2", "Missions Office statistics dashboard: reporting period selector, drill-down by administration, CSV and PDF export, and tabs for membership, evangelism, attendance, ministry, estates, strategic plan and data completeness.", "Missions Office Enterprise System, statistics dashboard", "(min-width:1000px) 570px, 100vw")}
    </div>
    <div class="cs-list">{panels}</div>
    <h3 class="label" style="margin:clamp(40px,5vw,64px) 0 1rem">Earlier projects</h3>
    <div class="rows">{proj_rows()}</div>
    <div class="after"><a class="btn btn-s" href="/products/">See our own products</a></div>
  </div>
</section>

<section class="sec" id="solutions" aria-labelledby="ai-h">
  <div class="ct two">
    <div class="rv">
      <span class="label">AI &amp; Automation</span>
      <h2 class="h2" id="ai-h" style="margin-top:1.25rem">AI that works in production.</h2>
      <p class="statement">AI doesn't replace good engineering. It depends on it.</p>
      <dl class="defs">
        <div><dt>Use AI</dt><dd>when the input is unstructured, the judgement is fuzzy, and a person can review what matters.</dd></div>
        <div><dt>Use software</dt><dd>when the rules are known. Invoicing, reconciliation and reminders need solid automation, not a model.</dd></div>
        <div><dt>Either way</dt><dd>it runs with access control, logging and an owner.</dd></div>
      </dl>
      <p style="margin-top:2rem"><a class="more" href="/services/ai-automation/">How we approach AI <span class="arr" aria-hidden="true">→</span></a></p>
    </div>
    <div style="align-self:start"><figure class="hero-art rv" aria-hidden="true" style="margin-bottom:clamp(28px,3vw,40px)">{pic("art-ai", "", "(min-width:1000px) 560px, 100vw")}</figure><div class="grid2 rv">{ai_html}</div></div>
  </div>
</section>

<section class="sec" id="architecture" aria-labelledby="arch-h">
  <div class="ct two">
    <div class="rv">
      <span class="label">Architecture</span>
      <h2 class="h2" id="arch-h" style="margin-top:1.25rem">Built for production.</h2>
      <p class="lede" style="margin-top:1.25rem">Every system is designed as a whole, from the screen a user touches to the pipeline that releases it. These are the layers, and what we build them with.</p>
    </div>
    <ol class="layers rv" aria-label="Architecture layers">{layer_html}</ol>
  </div>
</section>

<section class="sec" id="build" aria-labelledby="ind-h">
  <div class="ct">
    {sec_head("What we can build", "Systems for the work <span class='mute'>your business actually does.</span>", "Records, workflows, integrations and reporting, shaped around how your organisation actually works.", "ind-h")}
    <div class="ind-grid">{inds}</div>
  </div>
</section>

<section class="sec" id="principles" aria-labelledby="pr-h">
  <div class="ct">
    {sec_head("Principles", "Why teams work with Altherix.", None, "pr-h")}
    <div class="rows">{pr_html}</div>
  </div>
</section>

<section class="sec" id="practices" aria-labelledby="prac-h">
  <div class="ct">
    {sec_head("Engineering practices", "The unglamorous parts, <span class='mute'>done properly.</span>", "What goes into the production systems we run, as standard.", "prac-h")}
    <div class="cols4">{prac_html}</div>
  </div>
</section>

<section class="sec" id="about" aria-labelledby="about-h">
  <div class="ct two even">
    <div class="prose rv">
      <span class="label">About</span>
      <h2 class="h2" id="about-h" style="margin-top:1.25rem">Global engineering. <span class="mute">Rooted in the Nilgiris.</span></h2>
      <p>Altherix was founded in Ooty, high in the Nilgiris, and works from Coonoor in Tamil Nadu, India. It's an unusual place for an engineering company, and a deliberate one: a small team with room to do careful work, away from the churn of a large delivery centre.</p>
      <p>The work reaches well beyond the hills. Platforms we built run in production on Azure in the UK and Ghana. We take on projects across India, the UK and Europe.</p>
      <p>One conviction hasn't changed: your existing software is the backbone of your business, and it usually deserves improving before it deserves replacing.</p>
    </div>
    <div style="align-self:end">
    <figure class="photo rv">{pic("office-v2", "The Altherix office in the Nilgiris: a white two-storey building with a tiled porch and the Altherix sign at the gate, beside a tea garden.", "(min-width:1000px) 570px, 100vw")}</figure>
    <dl class="facts-dl rv">
      <div><dt>Founded</dt><dd>Ooty, the Nilgiris</dd></div>
      <div><dt>Office</dt><dd>Coonoor, Tamil Nadu</dd></div>
      <div><dt>In production</dt><dd>UK and Ghana, on Azure</dd></div>
      <div><dt>Products</dt><dd>CodeGate · HRMS · CMS · Lumen · Mandate (in development)</dd></div>
      <div><dt>Company</dt><dd>{LEGAL_NAME}</dd></div>
    </dl>
    </div>
  </div>
</section>

<section class="sec" id="csr" aria-labelledby="csr-h">
  <div class="ct two">
    <div class="rv">
      <span class="label">Corporate social responsibility</span>
      <h2 class="h2" id="csr-h" style="margin-top:1.25rem">The Johnson Initiative.</h2>
      <p class="lede" style="margin-top:1.25rem">Our CSR unit puts the skills we use every day to work for the community around us in the Nilgiris.</p>
      <figure class="dedication">{pic("johnson-suit", "Portrait of Victor Johnson Sundaram, in whose memory The Johnson Initiative is named.", "96px")}<figcaption><span class="dedication-k">Named in memory of</span><span class="dedication-n">Victor Johnson Sundaram</span><span class="dedication-r">Father of our Director and CTO</span></figcaption></figure>
    </div>
    <div class="rv" style="align-self:start">
      <ol class="csr-list">
        <li><span class="idx">01</span><div><h3 class="h3">Johnson Scholars</h3><p class="body">Free coding training for students from the Nilgiris, assessed on CodeGate. The strongest are offered a paid Altherix internship.</p></div></li>
        <li><span class="idx">02</span><div><h3 class="h3">Pro bono software</h3><p class="body">Each year we build or fix a system for a nonprofit, school or clinic, free of charge.</p></div></li>
      </ol>
      <p class="meta" style="margin-top:1.5rem">Schools, colleges and nonprofits can reach us at <a href="mailto:{EMAIL}?subject=The%20Johnson%20Initiative">{EMAIL}</a>.</p>
    </div>
  </div>
</section>

<section class="sec" id="process" aria-labelledby="proc-h">
  <div class="ct two">
    <div class="rv">
      <span class="label">How it works</span>
      <h2 class="h2" id="proc-h" style="margin-top:1.25rem">From first call <span class="mute">to production.</span></h2>
      <p class="lede" style="margin-top:1.25rem">What happens after you get in touch, and what you get at each step.</p>
      <div class="btns" style="margin-top:2rem"><a class="btn btn-p" href="#contact">Book the first call</a></div>
    </div>
    <ol class="steps rv">{eng_html}</ol>
  </div>
</section>

<section class="sec" id="faq" aria-labelledby="faq-h">
  <div class="ct">
    {sec_head("FAQ", "Common questions.", None, "faq-h")}
    <div class="rows">{faq_html}</div>
  </div>
</section>

{contact_section()}

</main>
""" + footer()
    write(path, html); PAGES.append((path, "1.0"))

# ── CASE STUDIES INDEX ───────────────────────────────────────────────────────
def cases_index():
    path = "case-studies/index.html"
    feat = CASES
    html = head(SEO["case-studies"]["seo_title"], SEO["case-studies"]["seo_desc"], path,
                [ORG, crumbs_ld([("Home", "/"), ("Case Studies", "/case-studies/")])]) + nav("case-studies") + f"""
<main id="main">
<header class="page-hero"><div class="ct">
  {crumbs([("Home", "/"), ("Case Studies", "/case-studies/")])}
  <span class="label">Case studies</span>
  <h1 class="h1">Selected work.</h1>
  <p class="lede">Production platforms we designed, built and deployed for an international church organisation, and continue to support.</p>
</div></header>
<section class="sec"><div class="ct">
  <h2 class="label" style="margin-bottom:1.25rem">Client work</h2>
  <div class="cs-list">{''.join(cs_panel(c) for c in feat)}</div>
</div></section>
<section class="sec"><div class="ct">
  {sec_head("Earlier projects", "ERP and operations platforms.", None, "also-h")}
  <div class="rows">{proj_rows()}</div>
</div></section>
<section class="sec"><div class="ct">
  {sec_head("Our own products", "Built for problems <span class='mute'>we had ourselves.</span>", None, "more-h")}
  <div class="rows"><a class="row cs-row" href="/products/#codegate"><span class="n">In use<small>Early access</small></span><span><span class="label">Hiring</span><span class="h3" style="display:block">CodeGate</span></span><span class="body">Online coding assessment: hidden tests decide correctness and AI grades quality.</span><span class="arr" aria-hidden="true">→</span></a><a class="row cs-row" href="/products/#hrms"><span class="n">In use<small>Early access</small></span><span><span class="label">People operations</span><span class="h3" style="display:block">HRMS</span></span><span class="body">People, leave, time and payroll for small Indian teams, in one place.</span><span class="arr" aria-hidden="true">→</span></a><a class="row cs-row" href="/products/#cms"><span class="n">In use<small>Early access</small></span><span><span class="label">Church management</span><span class="h3" style="display:block">CMS</span></span><span class="body">Members, visitors, giving and attendance for one church or many, in one place.</span><span class="arr" aria-hidden="true">→</span></a><a class="row cs-row" href="/products/#mandate"><span class="n">Building<small>Early access soon</small></span><span><span class="label">AI governance</span><span class="h3" style="display:block">Mandate</span></span><span class="body">A safe gateway between AI agents and your ERP, databases and in-house systems.</span><span class="arr" aria-hidden="true">→</span></a></div>
</div></section>
{contact_section("Discuss a similar problem.", "Tell us about the system you're working with and what a good outcome looks like. An engineer will reply.")}
</main>
""" + footer()
    write(path, html); PAGES.append((path, "0.9"))

# ── CASE STUDY PAGE ──────────────────────────────────────────────────────────
def case_page(c):
    path = f"case-studies/{c['slug']}/index.html"
    svc = SERVICE[c["related_service"]]
    toc = [("summary", "Summary"), ("results", "Results")] + ([("screens", "Screens")] if c.get("shots") else []) + [("challenge", "The challenge"), ("approach", "The approach"), ("architecture", "Architecture"),
           ("engineering", "Engineering"), ("technology", "Technology"), ("impact", "Impact")]
    others = [x for x in CASES if x["slug"] != c["slug"]]
    close = [x for x in others if x["industry"] == c["industry"] or x["related_service"] == c["related_service"]]
    related = (close + [x for x in others if x not in close])[:2]
    published, modified = git_dates(path)
    published = published or TODAY
    facts = [("Category", c["category"]), ("Industry", c["industry"])]
    if c.get("client"): facts.insert(0, ("Client", c["client"]))
    if c.get("featured"): facts.append(("Status", "Live in production"))
    jsonld = [ORG, crumbs_ld([("Home", "/"), ("Case Studies", "/case-studies/"), (c["title"], f"/case-studies/{c['slug']}/")]),
              {"@context": "https://schema.org", "@type": "Article", "headline": c["title"], "description": c["oneliner"],
               "author": {"@type": "Organization", "name": "Altherix"},
               "publisher": {"@type": "Organization", "name": "Altherix", "logo": {"@type": "ImageObject", "url": SITE + "/assets/icon-512.png"}},
               "image": SITE + f"/assets/og/{c['slug']}.jpg", "mainEntityOfPage": url_for(path),
               "datePublished": published, "dateModified": "__MODIFIED__"}]
    rel = f'<section class="sec"><div class="ct">{sec_head("More work", "Related case studies", None, "rel-h")}<div class="rows">{"".join(cs_row(r) for r in related)}</div></div></section>' if related else ""
    html = head(f"{c['title']}: Case Study | Altherix", c["seo_desc"], path, jsonld, "article", og_image=f"/assets/og/{c['slug']}.jpg") + nav("case-studies") + f"""
<main id="main">
<header class="page-hero"><div class="ct">
  {crumbs([("Home", "/"), ("Case Studies", "/case-studies/"), (c['title'], "")])}
  <span class="label">{E(c['category'])}</span>
  <h1 class="h1">{E(c['title'])}</h1>
  <p class="lede">{E(c['oneliner'])}</p>
  <dl class="facts">{''.join(f'<div><dt>{k}</dt><dd>{E(v)}</dd></div>' for k, v in facts)}</dl>
</div></header>
<section class="sec"><div class="ct article">
  <div class="read-progress" aria-hidden="true"></div>
  <nav class="toc" aria-label="On this page">{''.join(f'<a href="#{i}">{t}</a>' for i, t in toc)}</nav>
  <div>
    <div class="block" id="summary"><h2 class="h3-lg">Summary</h2><p>{E(c['summary'])}</p></div>
    <div class="block" id="results"><h2 class="h3-lg">Results</h2><div class="results-band metrics rv">{''.join(f'<div><b>{E(v)}</b><span>{E(l)}</span></div>' for v, l in c['metrics'])}</div></div>
    {('<div class="block" id="screens"><h2 class="h3-lg">Screens</h2><div class="shots-stack">' + "".join(shot(n, a, cap, "(min-width:1000px) 760px, 100vw") for n, a, cap in c["shots"]) + '</div></div>') if c.get("shots") else ""}
    <div class="block" id="challenge"><h2 class="h3-lg">The challenge</h2>{''.join(f'<p>{E(p)}</p>' for p in c['challenge'])}</div>
    <div class="block" id="approach"><h2 class="h3-lg">The approach</h2><ul class="plist">{''.join(f'<li><b>{E(a)}.</b> {E(b)}</li>' for a, b in c['approach'])}</ul></div>
    <div class="block" id="architecture"><h2 class="h3-lg">Architecture</h2><ol class="arch-flow rv" aria-label="Architecture, in order of data flow">{''.join(f'<li><span class="arch-n">{E(a)}</span><span class="arch-d">{E(b)}</span></li>' for a, b in c['architecture'])}</ol></div>
    <div class="block" id="engineering"><h2 class="h3-lg">Engineering</h2><dl class="kv">{''.join(f'<div><dt>{E(a)}</dt><dd>{E(b[0].upper() + b[1:])}.</dd></div>' for a, b in c['engineering'])}</dl></div>
    <div class="block" id="technology"><h2 class="h3-lg">Technology</h2><p class="stack-line" style="font-size:.875rem">{dot(c['tech'])}</p></div>
    <div class="block" id="impact"><h2 class="h3-lg">Impact</h2><p>{E(c['impact'])}</p><p style="margin-top:1.5rem"><a class="more" href="/services/{svc['slug']}/">Related service: {svc['name']} <span class="arr" aria-hidden="true">→</span></a></p></div>
  </div>
</div></section>
{rel}
{contact_section("Discuss a similar problem.", "If this looks like something you're dealing with, tell us about your system. An engineer will reply.")}
</main>
""" + footer()
    # dateModified: last commit date, or today if this build changes the page.
    old = committed_text(path)
    norm = lambda t: re.sub(r'"date(Published|Modified)": "[^"]*"', '', t or "")
    unchanged = old is not None and norm(old) == norm(html.replace('"__MODIFIED__"', '"x"'))
    html = html.replace("__MODIFIED__", (modified or TODAY) if unchanged else TODAY)
    write(path, html); PAGES.append((path, "0.8"))

# ── SERVICE PAGE ─────────────────────────────────────────────────────────────
def service_page(s):
    path = f"services/{s['slug']}/index.html"
    others = "".join(f'<a class="row cs-row" href="/services/{o["slug"]}/"><span class="idx">{o["n"]}</span><span class="h3" style="display:block">{o["name"]}</span><span class="body">{E(o["short"])}</span><span class="arr" aria-hidden="true">→</span></a>' for o in SERVICES if o["slug"] != s["slug"])
    cloud = ""
    if s.get("cloud"):
        cl = s["cloud"]
        cloud = f'<section class="sec" id="cloud"><div class="ct two"><div class="rv"><span class="label">Also</span><h2 class="h2" style="margin-top:1.25rem">{cl["title"]}</h2><p class="lede" style="margin-top:1.25rem">{E(cl["text"])}</p></div><ul class="plist rv" style="align-self:start">{"".join(f"<li>{E(x)}</li>" for x in cl["list"])}</ul></div></section>'
    jsonld = [ORG, crumbs_ld([("Home", "/"), ("Services", "/#services"), (s["name"], f"/services/{s['slug']}/")]),
              {"@context": "https://schema.org", "@type": "Service", "name": s["name"], "description": s["short"], "provider": {"@type": "Organization", "name": "Altherix", "url": SITE + "/"}, "areaServed": ["IN", "GB"]}]
    h1 = s["h1"].replace("<em>", '<span class="mute">').replace("</em>", "</span>")
    html = head(s["seo_title"], s["seo_desc"], path, jsonld, og_image=f"/assets/og/{s['slug']}.jpg") + nav("services") + f"""
<main id="main">
<header class="page-hero"><div class="ct hero-split"><div>
  {crumbs([("Home", "/"), ("Services", "/#services"), (s['name'], "")])}
  <span class="label">{s['name']}</span>
  <h1 class="h1">{h1}</h1>
  <p class="kw-sub">{E(s['kw_sub'])}</p>
  <p class="lede">{E(s['lede'])}</p>
  <div class="btns"><a class="btn btn-p" href="#contact">Talk to an Engineer</a><a class="btn btn-s" href="#work">Relevant work</a></div>
</div>{art(SERVICE_ART[s['slug']])}</div></header>
<section class="sec"><div class="ct two">
  <div class="rv"><span class="label">The problem</span><h2 class="h2" style="margin-top:1.25rem">Why this is harder than it looks.</h2></div>
  <div class="prose rv">{''.join(f'<p>{E(p)}</p>' for p in s['problem'])}</div>
</div></section>
<section class="sec"><div class="ct two">
  <div class="rv"><span class="label">Approach</span><h2 class="h2" style="margin-top:1.25rem">How we work.</h2></div>
  <ol class="steps rv">{''.join(f'<li><span class="idx">0{i+1}</span><span><b>{E(a)}</b>{E(b)}</span></li>' for i, (a, b) in enumerate(s['approach']))}</ol>
</div></section>
<section class="sec"><div class="ct two">
  <div class="rv"><span class="label">Capabilities</span><h2 class="h2" style="margin-top:1.25rem">What we do.</h2><p class="stack-line" style="margin-top:1.5rem">{dot(s['tech'])}</p></div>
  <dl class="kv rv">{''.join(f'<div><dt>{E(a)}</dt><dd>{E(b)}</dd></div>' for a, b in s['caps'])}</dl>
</div></section>
{cloud}
<section class="sec" id="work"><div class="ct">
  {sec_head("Relevant case studies", s.get('cases_title', 'Where we have done this.'), E(s['cases_note']) if s.get('cases_note') else None, "work-h")}
  <div class="rows">{''.join(cs_row(CASE[x]) for x in s['cases'])}</div>
</div></section>
<section class="sec"><div class="ct">
  {sec_head("Other services", "Related capabilities", None, "oth-h")}
  <div class="rows">{others}</div>
</div></section>
{contact_section()}
</main>
""" + footer()
    write(path, html); PAGES.append((path, "0.8"))

# ── CAREERS ──────────────────────────────────────────────────────────────────
def careers():
    path = "careers.html"
    def apply(subject, body):
        return f'mailto:{EMAIL}?subject={quote(subject)}&amp;body={quote(body)}'
    std_body = "Hello Altherix team,\n\nI'd like to apply for the {r} role.\n\nA little about me:\n\n\nLinks (GitHub / portfolio / LinkedIn):\n\n\nMy CV is attached.\n\nThank you,"
    roles = [
      dict(t="HR Intern, Talent Acquisition & Operations", tag="Closed", closed=True, anchor="hr-internship", facts="Fully remote · 2 months · ₹10,000 a month stipend · BMS, BBA and MBA students welcome",
           about="A fully remote, two-month internship in our people team, with a stipend of ₹10,000 a month. You'll help us find and hire engineers and keep HR operations running smoothly for a growing technology company.",
           do=["Source candidates for engineering and internship roles, and screen CVs", "Schedule interviews and run candidates through our hiring process, including CodeGate tests", "Keep candidate records, offer letters and onboarding paperwork in order", "Support everyday HR operations: documentation, attendance and employee queries"],
           want=["Interest in talent acquisition and HR, ideally in a technology company", "Clear written and spoken English, and a professional manner with candidates", "Organised, reliable and comfortable with spreadsheets and email", "BMS, BBA and MBA students are welcome, as are graduates in HR or a related field"],
           nice=["Some familiarity with tech roles and the skills they need", "Experience with LinkedIn Recruiter, Naukri or other job portals"],
           how="Apply online using the form linked below. Have your CV ready.",
           href="https://hrms.altherix.in/apply/?role=hr-intern"),
      dict(t="Full Stack Development Intern", tag="Closed", closed=True, anchor="internship", facts="Fully remote · 2 or 3 months · ₹10,000 a month stipend · Paid 3-day onsite in Ooty",
           about="A fully remote internship of two or three months, with a stipend of ₹10,000 a month. You'll work on real client projects from week one, with a senior engineer as your mentor. Our team is based in Coonoor, near Ooty, and interns join us for a paid three-day onsite in Ooty.",
           do=["Ship features into a live codebase under close review", "Write tests and documentation alongside your code", "Learn how professional delivery runs, from estimate to release"],
           want=["Fluency in at least one language: C#, Java, PHP, Python or JavaScript", "Something you've built that you can walk us through, however small", "Preferred: BSc or BCA with a Computer Science major"],
           nice=None, how="Apply online using the form linked below. Have your CV and a link to your work ready.",
           href="https://hrms.altherix.in/apply/?role=fullstack-intern"),
      dict(t="Senior Full-Stack Engineer, .NET & React", hidden=True, facts="Ooty · Hybrid · Full time · 5+ years",
           about="You'll lead delivery on enterprise platforms built with ASP.NET Core and React: designing the data model, building the API, shaping the front end, and taking it through to an Azure deployment. This is our most senior individual-contributor track.",
           do=["Design and build REST APIs with ASP.NET Core and Entity Framework Core", "Build front ends in React and TypeScript with a considered component architecture", "Model relational schemas and write queries that stay fast as data grows", "Work directly with clients to turn ambiguous requirements into a shippable scope", "Review other engineers' work and raise the standard of the codebase"],
           want=["Five or more years building and shipping production web applications", "Strong C# and .NET, with real Entity Framework and SQL Server experience", "Confident in React, TypeScript and modern front-end tooling", "Comfortable owning a deployment: CI/CD pipelines, cloud hosting, diagnosing production issues", "Clear written and spoken communication; you'll be in front of clients"],
           nice=["Azure services: App Service, SQL, Blob Storage, DevOps pipelines", "Background jobs and real-time messaging (Hangfire, SignalR or equivalents)", "Experience modernising a legacy codebase without a rewrite"],
           href=apply("Application: Senior Full-Stack Engineer (.NET & React)", std_body.format(r="Senior Full-Stack Engineer"))),
      dict(t="Full-Stack Engineer, PHP & Laravel", hidden=True, facts="Ooty · Hybrid · Full time · 2–5 years",
           about="We build reporting and operational platforms on Laravel for clients who need a lot of domain logic handled correctly. You'll work across the stack: schema, application logic, and the dashboards people look at every day.",
           do=["Build features across Laravel applications: migrations, models, services, controllers and Blade views", "Write aggregation and reporting logic where correctness genuinely matters", "Build interactive dashboards and data visualisations for non-technical users", "Implement role-based access control and audit trails", "Write tests that give us confidence to deploy on a Friday"],
           want=["Two or more years with PHP and a modern framework, ideally Laravel", "Solid relational database skills: you can read a slow query and fix it", "Working knowledge of JavaScript and at least one front-end approach", "Care about data accuracy and edge cases, not just the happy path"],
           nice=["Charting libraries, PDF and spreadsheet generation", "Experience with multi-tenant or hierarchical permission models"],
           href=apply("Application: Full-Stack Engineer (PHP & Laravel)", std_body.format(r="Full-Stack Engineer (Laravel)"))),
      dict(t="Cloud & DevOps Engineer", hidden=True, facts="Ooty · Hybrid · Full time · 3+ years",
           about="You'll own how our clients' systems get built, released and observed: pipelines, environments, cost, and the alerting that tells us something is wrong before the client does.",
           do=["Build and maintain CI/CD pipelines across Azure DevOps and GitHub Actions", "Provision and harden cloud infrastructure, primarily on Azure", "Set up monitoring, logging and alerting for production workloads", "Lead migrations from on-premise or shared hosting into the cloud", "Keep secrets, backups and access controls in good order"],
           want=["Three or more years in a DevOps, platform or SRE role", "Hands-on Azure experience; AWS or GCP also considered", "Comfortable scripting in Bash, PowerShell or Python", "Containers and infrastructure-as-code in day-to-day use"],
           nice=None, href=apply("Application: Cloud & DevOps Engineer", std_body.format(r="Cloud & DevOps Engineer"))),
    ]
    def ul(x): return "<ul>" + "".join(f"<li>{E(i)}</li>" for i in x) + "</ul>"
    rhtml = ""
    for r in [r for r in roles if not r.get('hidden')]:  # hidden: closed roles kept for reopening later
        tag = f'<span class="role-tag{" closed" if r.get("closed") else ""}{" open" if r.get("featured") else ""}">{r["tag"]}</span>' if r.get("tag") else ""
        rhtml += f"""<details class="role{' is-closed' if r.get('closed') else ''}{' is-featured' if r.get('featured') else ''}"{(' id="' + r['anchor'] + '"') if r.get('anchor') else ''}{' open' if r.get('open') else ''}>
  <summary><div><h3 class="h3">{E(r['t'])}{tag}</h3><p class="role-facts">{E(r['facts'])}</p></div><span class="role-chev" aria-hidden="true">+</span></summary>
  <div class="role-body">
    <span class="label">About the role</span><p>{E(r['about'])}</p>
    <span class="label">What you'll do</span>{ul(r['do'])}
    <span class="label">What we're looking for</span>{ul(r['want'])}
    {'<span class="label">Nice to have</span>' + ul(r['nice']) if r.get('nice') else ''}
    {'<span class="label">How to apply</span><p>' + E(r['how']) + '</p>' if r.get('how') and not r.get('closed') else ''}
    {f'<p class="role-closed">Applications for this internship are closed. <a href="{LINKEDIN}" target="_blank" rel="noopener">Follow Altherix on LinkedIn</a> to hear when the next intake opens.</p>' if r.get('closed') else f'<a class="btn btn-p" href="{r["href"]}">Apply for this role</a>'}
  </div>
</details>"""
    why = [("You own the whole problem", "Engineers here talk to clients, shape the solution, build it and see it through to deployment."),
           ("Real systems, real users", "The platforms we build run production workloads for organisations that depend on them."),
           ("Breadth by design", "Consulting means variety: .NET one quarter, Laravel the next, an Azure migration after that."),
           ("Senior people to learn from", "A deliberately small team with deep enterprise and architecture experience. Reviews are thorough; mentoring is direct.")]
    steps = [("HR screening call", "A short call with our HR team about your background, your availability and what you're hoping to learn."),
             ("Online coding test on CodeGate", "A timed coding test on CodeGate, our own assessment platform. You solve real problems in the browser; hidden tests check that your code works."),
             ("Technical discussion with our developers", "We talk through your test answers and something you've built. No whiteboard puzzles.")]
    bene = [("₹10,000 a month for interns", "Every intern is paid a stipend of ₹10,000 a month. Full Stack interns also spend three paid days with the team in Ooty."),
            ("Fully remote", "Work from anywhere in India, with a senior engineer or our HR lead as your mentor."),
            ("Client-facing work", "You're in the room where decisions are made."),
            ("Honest estimates", "We push back on unrealistic dates. Crunch is a planning failure, not a culture.")]
    jobs = []  # No open roles; closed roles must not be advertised as JobPosting.
    html = head(SEO["careers"]["seo_title"], SEO["careers"]["seo_desc"], path,
                [ORG, crumbs_ld([("Home", "/"), ("Careers", "/careers.html")])] + jobs) + nav("careers") + f"""
<main id="main">
<header class="page-hero"><div class="ct hero-split"><div>
  {crumbs([("Home", "/"), ("Careers", "")])}
  <span class="label">Careers</span>
  <h1 class="h1">Small team. <span class="mute">Serious systems.</span></h1>
  <p class="lede">Our work goes into production and stays there: enterprise platforms, reporting systems and integrations that organisations depend on every day. If you want ownership rather than a ticket queue, we should talk.</p>
  <p class="meta" style="margin-top:1.5rem">We have no open roles right now. New openings are announced on LinkedIn.</p>
  <div class="btns"><a class="btn btn-p" href="{LINKEDIN}" target="_blank" rel="noopener">Follow Altherix on LinkedIn</a><a class="btn btn-s" href="#roles">Recent roles</a></div>
</div>{art("art-remote")}</div></header>

<section class="sec" id="roles" aria-labelledby="roles-h"><div class="ct">
  {sec_head("Roles", "Recent openings.", "We have no open roles right now. Follow Altherix on LinkedIn to hear when the next intake opens.", "roles-h")}
  <div class="roles">{rhtml}</div>
  <p class="body" style="margin-top:2rem">Nothing quite fits? Write to <a href="mailto:{EMAIL}">{EMAIL}</a> and tell us what you'd want to work on.</p>
</div></section>

<section class="sec"><div class="ct">
  {sec_head("Working here", "What the work is actually like.", None, "why-h")}
  <figure class="photo rv" style="margin-bottom:clamp(40px,5vw,64px)">{pic("office-v2", "The Altherix office in the Nilgiris, with the Altherix sign at the entrance.")}</figure>
  <div class="grid2">{''.join(f'<div class="rv"><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in why)}</div>
</div></section>

<section class="sec"><div class="ct two">
  <div class="rv"><span class="label">How it works</span><h2 class="h2" style="margin-top:1.25rem">Three steps. <span class="mute">No trick questions.</span></h2><p class="lede" style="margin-top:1.25rem">You'll hear from us at every stage. <a class="more" href="/products/#codegate">See how CodeGate works <span class="arr" aria-hidden="true">→</span></a></p></div>
  <ol class="steps rv">{''.join(f'<li><span class="idx">0{i+1}</span><span><b>{t}</b>{d}</span></li>' for i, (t, d) in enumerate(steps))}</ol>
</div></section>

<section class="sec"><div class="ct two">
  <div class="rv"><span class="label">The package</span><h2 class="h2" style="margin-top:1.25rem">What we offer.</h2></div>
  <dl class="kv rv">{''.join(f'<div><dt>{t}</dt><dd>{d}</dd></div>' for t, d in bene)}</dl>
</div></section>

<section class="sec"><div class="ct cta-end rv">
  <div><h2 class="h2">Think you'd fit in here?</h2><p class="lede">Send your CV and a short note about the work you want to do. Three honest paragraphs beat a keyword-stuffed profile.</p></div>
  <div class="btns"><a class="btn btn-p" href="{apply('General application', std_body.format(r='a suitable'))}">Email {EMAIL}</a></div>
</div></section>
</main>
""" + footer()
    write(path, html); PAGES.append((path, "0.7"))

# ── PRODUCTS ─────────────────────────────────────────────────────────────────
# ── LUMEN (shared by products and downloads) ────────────────────────────────
LUMEN_FEATS = [
    ("Bibles in your language", "Import Bibles from wordproject.org, eBible.org (over a thousand translations), Zefania XML or your BibleShow .bib files: Tamil, Hindi, Malayalam, English and many more. Type a reference such as John 3:16, or the book name in your own language, and show two translations at once, one under the other."),
    ("Songs in seconds", "Paste lyrics from anywhere and each verse becomes a slide. Website clutter is removed for you. Search every title and lyric instantly."),
    ("Built for the live moment", "A service list with songs and Bible readings in their own tabs, saved to a file to use again or share with another computer. A preview of what comes next, Space, arrow keys or a presentation clicker to move on, and recent verses to go back to one from earlier in the sermon."),
    ("Looks right on any screen", "Themes with colour, gradient, image or looping video backgrounds. Text shrinks to fit and stays sharp from 1080p to 4K."),
    ("Calm when things go wrong", "Black screen, clear text and logo at a keypress. If the projector cable is pulled, the output moves to a window instead of crashing."),
    ("Backed up with your licence", "With a licence, every song is backed up online as you add it. Activate the same licence on a new computer and your songs come back. No account, no tracking, and you can switch it off. You can also back up the whole library to one file."),
    ("Bring your library", "Import songs from PowerPoint slides, with two languages split automatically, or plain text files in bulk. Export to text or JSON whenever you like."),
    ("Two languages on one screen", "Dual Language songs show every slide in two languages, such as Hindi with Hinglish or Tamil with English. Paste both or combine two songs you already have, and switch to either language with one click during the service."),
    ("Lyrics on your live stream", "Streaming to YouTube, Facebook or Instagram with OBS? Lumen puts the words on the stream as a lower third over your cameras, or as the full projector picture, and can switch OBS scenes for you when a song or Bible passage comes up."),
    ("Hindi and Indian languages", "Hindi lyrics display in a bundled Devanagari font on every computer, search works on whole Hindi and Tamil words, and Hindi section tags like [पद 1] and [कोरस] are understood."),
]
LUMEN_FLOW = [
    ("Add your songs", "Type them, paste them from a website, or import a folder of text files. Tag verses and choruses if you like, and set the order they're sung in."),
    ("Build today's service", "Add songs and Bible readings to the service list and drag them into order. Save it as a file to reuse next week, and favourite the songs you sing most so they stay at the top."),
    ("Choose the look", "Pick a theme for the church, or a different one per song, with your own background image or looping video."),
    ("Run it live", "Space, the arrow keys or a presentation clicker move through each song in sung order, then on to the next song."),
    ("Read the Bible", "Type a reference, or search for a word. Add passages to the service list next to the songs, then show them verse by verse with the same keys."),
    ("Handle the moment", "B blanks the screen, C clears the words but keeps the background, L shows your logo, and Esc clears everything."),
]
LUMEN_SHOT_ALT = ("Altherix Lumen operator window: a song library and today's service list on the left, the slides of the "
                  "selected song grouped by verse and chorus in the middle, and the preview and live screens on the right.")
LUMEN_LD = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Altherix Lumen", "url": SITE + "/downloads/",
            "applicationCategory": "MultimediaApplication", "operatingSystem": "macOS 12 or later, Windows 10 or 11 (64-bit)",
            "softwareVersion": LUMEN["version"], "downloadUrl": SITE + "/downloads/",
            "description": "Offline lyrics and Bible projection for churches: song library, Bibles in many languages, service list, themes and second-screen output.",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR", "description": "Free trial"},
            "publisher": {"@type": "Organization", "name": "Altherix", "url": SITE + "/"}}

def downloads():
    path = "downloads/index.html"
    rel = LUMEN["releases"]
    url = lambda f: f"{rel}/latest/download/{f}"
    lic_mail = (f"mailto:{EMAIL}?subject={quote('Altherix Lumen licence')}&amp;body=" +
                quote("Hello Altherix team,\n\nWe'd like a licence for Altherix Lumen.\n\nChurch or organisation:\nCity and country:\nNumber of computers:\n\nThank you,"))
    cards = [
        ("mac", "macOS", f'<a class="btn btn-p" href="{url(LUMEN["mac"]["file"])}" download>Download for macOS</a>',
         f"Universal: Apple silicon and Intel · .dmg · {LUMEN['mac']['size']}", "macOS 12 Monterey or later"),
        ("win", "Windows", f'<div style="display:flex;flex-wrap:wrap;gap:.75rem"><a class="btn btn-p" href="{url(LUMEN["win"]["file"])}" download>Download for Windows</a><a class="btn btn-s" href="{LUMEN["store"]}" target="_blank" rel="noopener">Get it from Microsoft Store</a></div>',
         f'Version {LUMEN["version"]} · .exe · {LUMEN["win"]["size"]}. Installs new versions itself. Microsoft Store: no security warnings, but new versions reach it a few days later.',
         "Windows 10 or 11, 64-bit"),
    ]
    cards_html = "".join(f"""<div class="dl-card rv" data-os="{k}">
      <span class="dl-you">Recommended for this computer</span>
      <h2 class="h3-lg">{n}</h2>
      <p class="meta">{req}</p>
      {btn}
      <p class="meta">{info}</p>
    </div>""" for k, n, btn, info, req in cards)
    help_mail = (f"mailto:{EMAIL}?subject={quote('Help installing Altherix Lumen')}&amp;body=" +
                 quote("Hello Altherix team,\n\nI need help installing Altherix Lumen.\n\nComputer (Mac or Windows, and version):\nMessage I see:\n\nThank you,"))
    mac_steps = [("Install", "Open the downloaded <strong>.dmg</strong> and drag <strong>Altherix Lumen</strong> into the Applications folder. Then open it from Applications."),
                 ("“Apple could not verify ‘Altherix Lumen’…”", "This message is expected the first time. Click <strong>Done</strong>, not Move to Trash."),
                 ("Allow it once", "Open <strong>System Settings → Privacy &amp; Security</strong> and scroll to the bottom. Next to <em>“Altherix Lumen” was blocked</em>, click <strong>Open Anyway</strong>, then confirm with your password or Touch ID."),
                 ("That's it", "Lumen now opens normally on this Mac. A new version may ask once more after you install it.")]
    win_steps = [("Install", "Open the downloaded <strong>Altherix-Lumen…setup.exe</strong>. If you see <em>“Windows protected your PC”</em>, click <strong>More info</strong>, then <strong>Run anyway</strong>, and finish the setup."),
                 ("“Smart App Control blocked an app that may be unsafe”", f"Smart App Control is on, so the .exe can't run on this PC. Install from the <a href=\"{LUMEN['store']}\" target=\"_blank\" rel=\"noopener\">Microsoft Store</a> instead: it works with Smart App Control on. Stuck? <a href=\"{help_mail}\">Email us</a>."),
                 ("Or use the Microsoft Store", f"Click <strong>Get it from Microsoft Store</strong>, then <strong>Get</strong>. There are no warnings to click through, and Windows keeps Lumen up to date. New versions reach the Store a few days after the direct download."),
                 ("Your songs are safe", "Uninstalling or reinstalling Lumen never deletes your song library.")]
    steps = lambda xs: "".join(f'<li><span class="idx">0{i+1}</span><span><b>{t}</b>{d}</span></li>' for i, (t, d) in enumerate(xs))
    reqs = [("macOS", "12 Monterey or later, Apple silicon or Intel"),
            ("Windows", "10 or 11, 64-bit"),
            ("Display", "A projector, TV or second monitor for the congregation. Lumen also runs on a single screen."),
            ("Internet", "Not needed to project. Licensed copies back up their songs online when connected.")]
    jsonld = [ORG, crumbs_ld([("Home", "/"), ("Downloads", "/downloads/")]), LUMEN_LD]
    html = head(SEO["downloads"]["seo_title"], SEO["downloads"]["seo_desc"], path, jsonld) + nav("downloads") + f"""
<main id="main">
<header class="page-hero"><div class="ct">
  {crumbs([("Home", "/"), ("Downloads", "")])}
  <span class="label">Downloads · Early access</span>
  <h1 class="h1">Download Altherix Lumen.</h1>
  <p class="lede">Lyrics and Bible projection for churches. Build today's service, then put every song and reading on the screen slide by slide. It's free to try, needs no account, and projects without an internet connection.</p>
  <div class="dl-grid">{cards_html}</div>
  <p class="meta dl-mobile" hidden>Lumen is a desktop app for Mac and Windows computers. Open this page on the computer connected to your projector.</p>
  <p class="meta" style="margin-top:1.5rem">Version {LUMEN["version"]} · released {LUMEN["released"]} · <a class="more" href="{rel}">All releases and SHA-256 checksums</a> · <a class="more" href="/downloads/lumen-license.txt">Licence agreement</a></p>
</div></header>

<section class="sec" aria-labelledby="install-h"><div class="ct">
  {sec_head("Installing", "A one-time check, <span class='mute'>then you're set.</span>", "Lumen is a new app from a small team, so macOS and Windows don't recognise it yet and ask you to confirm the first time you open it. These are the exact messages you'll see and what to do. The Microsoft Store version skips this on Windows.", "install-h")}
  <div class="two" style="margin-top:2.5rem">
    <div class="rv"><h3 class="h3-lg">On a Mac</h3><ol class="steps" style="margin-top:1rem">{steps(mac_steps)}</ol></div>
    <div class="rv"><h3 class="h3-lg">On Windows</h3><ol class="steps" style="margin-top:1rem">{steps(win_steps)}</ol></div>
  </div>
</div></section>

<section class="sec" aria-labelledby="licence-h"><div class="ct two">
  <div class="rv">
    <span class="label">Try it, then license it</span>
    <h2 class="h2" id="licence-h" style="margin-top:1.25rem">Every feature, from the first minute. <span class="mute">No time limit.</span></h2>
    <p class="lede" style="margin-top:1.25rem">Without a licence, every feature works, but the projected screen shows a large “Unlicensed” watermark across the middle. When you're ready, we'll send your church a licence key. Paste it into <b>Settings → License</b> and the watermark disappears. Activation works offline too.</p>
    <div class="btns" style="margin-top:2rem"><a class="btn btn-p" href="{lic_mail}">Request a licence</a></div>
    <p class="meta" style="margin-top:.9rem">Or email {EMAIL} with the subject “Altherix Lumen licence”. Stuck installing? <a class="more" href="{help_mail}">We'll help</a>.</p>
  </div>
  <dl class="kv rv" style="align-self:start">{''.join(f'<div><dt>{t}</dt><dd>{d}</dd></div>' for t, d in reqs)}</dl>
</div></section>

<section class="sec" aria-labelledby="feat-h"><div class="ct">
  {sec_head("What's inside", "Made for the person <span class='mute'>at the back of the room.</span>", None, "feat-h")}
  <div class="grid2" style="margin-top:2.5rem">{''.join(f'<div class="rv"><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in LUMEN_FEATS)}</div>
  <div class="shots-2" style="margin-top:clamp(48px,6vw,80px)">
    {shot("lumen-operator", LUMEN_SHOT_ALT, "Running a service: songs, preview and live", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-bible-operator", "Lumen Bible tab with John 3 open in Tamil, verses 16 to 18 selected, and the passage in the service list.", "Bibles in your language: references, search and verse-by-verse projection", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-bible-output", "John 3:16 in Tamil projected on a warm background with the reference at the bottom.", "A Bible verse on the projector", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-hindi-output", "A Hindi chorus projected in large white Devanagari text on a warm background.", "Hindi lyrics in the bundled Devanagari font", "(min-width:1000px) 570px, 100vw")}
  </div>
</div></section>

<section class="sec"><div class="ct cta-end rv">
  <div><h2 class="h2">Questions before you install?</h2><p class="lede">Ask about licences, setup for your church, or moving songs over from another program. An engineer will reply.</p></div>
  <div class="btns"><a class="btn btn-p" href="{lic_mail}">Contact us</a><a class="btn btn-s" href="/products/#lumen">About Lumen</a></div>
</div></section>
</main>
""" + footer()
    write(path, html); PAGES.append((path, "0.8"))

def products():
    path = "products/index.html"
    def mail(subject, body):
        return f"mailto:{EMAIL}?subject={quote(subject)}&amp;body=" + quote(body)
    mailto = mail("Mandate", "Hello Altherix team,\n\nI'd like early access to Mandate.\n\nCompany:\nSystems we'd like AI agents to work with:\n\nThank you,")
    cg_mail = mail("CodeGate", "Hello Altherix team,\n\nI'd like to try CodeGate for our hiring.\n\nCompany:\nRoles we're hiring for:\nCandidates per round (approx.):\n\nThank you,")
    cg_feats = [("Private, timed tests", "Each candidate gets a single-use link by email. The timer runs on the server, work autosaves, and answers submit at time-up."),
                ("Tests decide correctness", "Hidden test cases score whether the code works. The AI can't change that part of the score."),
                ("AI grades the rest", "Edge cases, code quality and efficiency are scored against a written rubric, with a short summary of each answer."),
                ("Signals, not guesswork", "Tab switches, pastes and copies are logged, and follow-up questions are generated about each candidate's own code.")]
    cg_score = [("4", "Correctness, from hidden tests"), ("2", "Edge cases"), ("2", "Code quality"), ("2", "Efficiency")]
    cg_flow = [("Invite", "Add candidates. Each one gets a private test link by email."),
               ("Test", "Candidates solve real-world problems in a browser code editor, with sample tests they can run."),
               ("Grade", "One click runs the hidden tests and AI-grades every answer."),
               ("Shortlist", "Rank candidates by score, review the flags, and use the generated questions on a short follow-up call.")]
    cms_mail = mail("Altherix CMS", "Hello Altherix team,\n\nWe'd like to know more about Altherix CMS.\n\nChurch or organisation:\nCity and country:\nNumber of churches or campuses:\nApproximate number of members:\n\nThank you,")
    cms_feats = [("Members and families", "Every member with their household, groups, baptism and marriage dates. Record a birth or a death in one step, and see each person's story on a timeline, from their first visit onwards."),
                 ("Every visitor followed up", "Pastors assign each new visitor to someone who calls them and logs how it went. Returning visitors are recognised by phone number, and Make a member keeps their history."),
                 ("Attendance on a phone", "Ushers tick names from their phone during the service and add visitors as they arrive. Weekly services repeat by themselves, so there's nothing to set up each week."),
                 ("Giving you can trust", "Tithes, offerings and other contributions, each in the church's own currency. Mistakes are voided with a reason, never deleted, and the finance dashboard compares this year with last.")]
    cms_flow = [("Set up your churches", "Add one church, or a main church with campuses and branches below it. Each sees its own data; a role at the top sees everything below."),
                ("Give people roles", "Pastor, IT Admin, Finance Admin, Event Admin, Usher or Church Representative. Everyone signs in with Google and sees only what their role allows."),
                ("Run Sunday", "Ushers mark attendance and add visitors. Finance records the offerings. The pastor's dashboard updates as it happens."),
                ("Care for people", "The pastoral care list shows who hasn't attended for a few weeks, which visitors still need a call, and which follow-ups are due.")]
    lumen_mail = mail("Altherix Lumen licence", "Hello Altherix team,\n\nWe'd like to know more about Altherix Lumen licences.\n\nChurch or organisation:\nCity and country:\nNumber of computers:\n\nThank you,")
    hr_mail = mail("HRMS", "Hello Altherix team,\n\nI'd like to know more about HRMS.\n\nCompany:\nTeam size:\nWhat you use today:\n\nThank you,")
    hr_feats = [("Attendance and leave", "Clock in and out, with approvals through the reporting line. Leave accrues monthly from each person's real start date, under a policy you can edit, with your own holiday calendar."),
                ("Time and tasks", "Create projects, assign tasks and log time against them. Interns see only the projects they're assigned to."),
                ("Payroll and payslips", "Salary components for each person, TDS from editable income-tax slabs for both regimes, and Professional Tax by half-year. Employees can download a payslip once the month is marked paid."),
                ("Hiring", "A public application form with resume upload and a screen for your recruiters. Schedule CodeGate coding tests and see the scores come back on the application.")]
    hr_flow = [("Add your team", "Add people, managers and start dates. Staff sign in with their Google Workspace account."),
               ("Run the day to day", "People clock in, apply for leave and log time, and managers approve."),
               ("Run payroll", "Review the calculated TDS and Professional Tax, and adjust them if you need to."),
               ("Publish payslips", "Mark the month paid. Payslips become available to each employee.")]
    feats = [("Works with what you run", "ERP, SQL databases and in-house applications, made usable by AI agents."),
             ("Your permissions, not new ones", "Agents see only what their user is allowed to see."),
             ("A person approves risky actions", "Writing data, sending documents or moving money waits for approval."),
             ("Every action on record", "Each request and change is logged and can be replayed.")]
    flow = [("An AI agent asks", "An assistant wants to read a record or take an action in one of your systems."),
            ("Mandate checks", "Is this user allowed? Does this action need approval? The request is logged either way."),
            ("Your system responds", "Only permitted, approved actions reach the system. Everything else stops at Mandate.")]
    pub = {"@type": "Organization", "name": "Altherix", "url": SITE + "/"}
    jsonld = [ORG, crumbs_ld([("Home", "/"), ("Products", "/products/")]),
              {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "CodeGate by Altherix", "url": SITE + "/products/#codegate",
               "applicationCategory": "BusinessApplication", "operatingSystem": "Web",
               "description": "An online coding assessment that ranks candidates on the code they write, using hidden tests and AI grading.", "publisher": pub},
              {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "HRMS by Altherix", "url": SITE + "/products/#hrms",
               "applicationCategory": "BusinessApplication", "operatingSystem": "Web",
               "description": "A lightweight HR system for small companies in India: employee records, attendance, leave, timesheets, tasks, hiring and payroll.", "publisher": pub},
              {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Altherix CMS", "url": SITE + "/products/#cms",
               "applicationCategory": "BusinessApplication", "operatingSystem": "Web",
               "description": "Church management software for one church or many: members and households, visitor follow-up, attendance, giving and pastoral care, with role-based access.", "publisher": pub},
              LUMEN_LD,
              {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Mandate by Altherix", "url": SITE + "/products/#mandate",
               "applicationCategory": "BusinessApplication", "description": "A safe way to connect AI agents to the systems your business already runs on.", "publisher": pub}]
    index = [("codegate", "CodeGate", "In use · Early access", "Rank candidates on the code they write, using hidden tests and AI grading."),
             ("hrms", "HRMS", "In use · Early access", "People, leave, time and payroll for small Indian teams, in one place."),
             ("cms", "CMS", "In use · Early access", "Members, visitors, giving and attendance for one church or many, in one place."),
             ("lumen", "Lumen", "Early access · Download", "Project song lyrics in church, slide by slide, on any screen. Works offline."),
             ("mandate", "Mandate", "In development", "A safe way to connect AI agents to the systems your business already runs on.")]
    index_html = "".join(f'<a class="row cs-row" href="#{a}"><span class="label">{st}</span><span class="h3" style="display:block">{n} <span class="mute">by Altherix</span></span><span class="body">{d}</span><span class="arr" aria-hidden="true">↓</span></a>' for a, n, st, d in index)
    html = head(SEO["products"]["seo_title"], SEO["products"]["seo_desc"], path, jsonld) + nav("products") + f"""
<main id="main">
<header class="page-hero"><div class="ct">
  {crumbs([("Home", "/"), ("Products", "")])}
  <span class="label">Products</span>
  <h1 class="h1">What we're building.</h1>
  <p class="lede">Products that come out of the problems we solve, for clients and for ourselves, built with the same engineering discipline.</p>
  <div class="rows" style="margin-top:2.5rem">{index_html}</div>
</div></header>

<section class="sec" id="codegate" aria-labelledby="codegate-h"><div class="ct">
  <figure class="product-fig rv" aria-hidden="true">{pic("art-codegate", "")}</figure>
  <div class="two">
    <div class="rv">
      <span class="label">In use · Early access</span>
      <h2 class="h2" id="codegate-h" style="margin-top:1.25rem">CodeGate <span class="mute">by Altherix</span></h2>
      <p class="statement">Rank candidates on the code they write, not the CV they send.</p>
      <p class="lede" style="margin-top:1.25rem">CodeGate is an online coding assessment. Candidates solve real-world problems in a timed browser editor, and hidden tests plus AI grading turn every answer into a score you can rank.</p>
      <div class="btns" style="margin-top:2rem"><a class="btn btn-p" href="{cg_mail}">Try CodeGate</a></div>
      <p class="meta" style="margin-top:.9rem">Built for our own hiring rounds. JavaScript today, more languages planned.</p>
    </div>
    <div class="grid2 rv" style="align-self:start">{''.join(f'<div><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in cg_feats)}</div>
  </div>
  <div class="shots-2" style="margin:clamp(48px,6vw,80px) 0 0">
    {shot("codegate-test", "CodeGate candidate screen: the question and rules on the left, a code editor with the candidate's solution on the right, a countdown timer and a Submit button.", "Candidate view: timed editor with sample tests (demo data)", "(min-width:1000px) 570px, 100vw")}
    {shot("codegate-admin", "CodeGate admin screen: test status, candidate counts, average score out of 20, an invite form and a ranked candidate list with scores, flags and decisions.", "Admin view: invite, track and rank candidates (demo data)", "(min-width:1000px) 570px, 100vw")}
  </div>
</div></section>

<section class="sec" aria-labelledby="cg-how-h"><div class="ct two">
  <div class="rv">
    <span class="label">How CodeGate scores</span>
    <h2 class="h2" id="cg-how-h" style="margin-top:1.25rem">Ten points per question. <span class="mute">The tests decide what works.</span></h2>
    <div class="metrics" style="margin-top:2rem">{''.join(f'<div><b>{v}</b><span>{l}</span></div>' for v, l in cg_score)}</div>
    <p class="meta" style="margin-top:1rem">Correctness comes only from hidden tests. AI scores the other six points against a written rubric.</p>
  </div>
  <ol class="steps rv">{''.join(f'<li><span class="idx">0{i+1}</span><span><b>{t}</b>{d}</span></li>' for i, (t, d) in enumerate(cg_flow))}</ol>
</div></section>

<section class="sec" id="hrms" aria-labelledby="hrms-h"><div class="ct">
  <div class="two">
    <div class="rv">
      <span class="label">In use · Early access</span>
      <h2 class="h2" id="hrms-h" style="margin-top:1.25rem">HRMS <span class="mute">by Altherix</span></h2>
      <p class="statement">Run your people operations from one place, not five spreadsheets.</p>
      <p class="lede" style="margin-top:1.25rem">HRMS is a lightweight HR system for small companies in India. It covers employee records, attendance, leave, timesheets, tasks, hiring and payroll, with each person seeing only what their role allows.</p>
      <div class="btns" style="margin-top:2rem"><a class="btn btn-p" href="{hr_mail}">Ask about HRMS</a></div>
      <p class="meta" style="margin-top:.9rem">Built for and run on our own team. Designed for small teams in India.</p>
    </div>
    <div class="grid2 rv" style="align-self:start">{''.join(f'<div><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in hr_feats)}</div>
  </div>
  <div class="shots-2" style="margin:clamp(48px,6vw,80px) 0 0">
    {shot("hrms-dashboard", "HRMS dashboard: today's clock-in, leave balances, timesheet status, upcoming holidays, pending approvals, team attendance, headcount and DPDP consent status.", "Dashboard (personal details blurred)", "(min-width:1000px) 570px, 100vw")}
    {shot("hrms-payslip", "HRMS payslip: earnings and deductions table with Professional Tax and income tax, net pay and tax regime, with a Download PDF button.", "Payslip (personal and salary details blurred)", "(min-width:1000px) 570px, 100vw")}
    {shot("hrms-attendance", "HRMS attendance: today's clock-in and clock-out, a request-regularisation form, and a monthly attendance table with mode and status.", "Attendance and regularisation (personal details blurred)", "(min-width:1000px) 570px, 100vw")}
    {shot("hrms-tasks", "HRMS tasks board with To do, In progress, Blocked and Done columns, priorities, due dates and assignees.", "Tasks board (names and projects blurred)", "(min-width:1000px) 570px, 100vw")}
  </div>
</div></section>

<section class="sec" aria-labelledby="hrms-how-h"><div class="ct two">
  <div class="rv">
    <span class="label">How it works</span>
    <h2 class="h2" id="hrms-how-h" style="margin-top:1.25rem">From joining to payslip. <span class="mute">One system, one login.</span></h2>
    <p class="meta" style="margin-top:1.5rem">PAN, bank details and salaries are encrypted, and every view of them is logged. Built with India&rsquo;s DPDP Act in mind: consent notices, and retention rules for exited staff and closed applications.</p>
  </div>
  <ol class="steps rv">{''.join(f'<li><span class="idx">0{i+1}</span><span><b>{t}</b>{d}</span></li>' for i, (t, d) in enumerate(hr_flow))}</ol>
</div></section>

<section class="sec" id="cms" aria-labelledby="cms-h"><div class="ct">
  <div class="two">
    <div class="rv">
      <span class="label">In use · Early access</span>
      <h2 class="h2" id="cms-h" style="margin-top:1.25rem">CMS <span class="mute">by Altherix</span></h2>
      <p class="statement">Know your church: every member, visitor, service and offering in one place.</p>
      <p class="lede" style="margin-top:1.25rem">Altherix CMS is church management software for one church or many. It keeps members and families, visitors, events, attendance and giving together, makes sure every visitor gets a call, and gives pastors a clear picture of how the church is doing.</p>
      <div class="btns" style="margin-top:2rem"><a class="btn btn-p" href="{cms_mail}">Ask about CMS</a></div>
      <p class="meta" style="margin-top:.9rem">Runs in the browser on any computer or phone. Churches side by side, or a main church with campuses below it.</p>
    </div>
    <div class="grid2 rv" style="align-self:start">{''.join(f'<div><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in cms_feats)}</div>
  </div>
  <div style="margin:clamp(48px,6vw,80px) 0 20px">
    {shot("acms-dashboard", "Altherix CMS pastor dashboard for a demo church: a pastoral care banner, totals for active members, weekly attendance, new members, visitors, births, deaths, ministry groups and this month's giving, and charts of attendance over 12 weeks and new members over 12 months.", "Pastor dashboard: the church at a glance (demo church)")}
  </div>
  <div class="shots-2">
    {shot("acms-visitors", "Altherix CMS visitors page: cards for visitors waiting to be contacted, with visit counts, returning and wants-contact tags, prayer requests, the person assigned to follow up, the last call outcome, and buttons to log a call or make them a member.", "Visitor follow-up: assign, call and log the outcome (demo data, phone numbers hidden)", "(min-width:1000px) 570px, 100vw")}
    {shot("acms-attendance", "Altherix CMS attendance for Sunday Worship: 65 of 91 members and 8 visitors present, a name search, and a grid of names to tick, with returning visitors tagged.", "Attendance: ushers tick names, visitors included (demo data)", "(min-width:1000px) 570px, 100vw")}
    {shot("acms-timeline", "Altherix CMS member timeline: services attended, last attended, four visits before joining and member since, then a dated list from first visit and follow-up calls to becoming a member.", "Member timeline: from first visit to member (demo data)", "(min-width:1000px) 570px, 100vw")}
    {shot("acms-finance", "Altherix CMS finance overview: year-to-date giving against last year, this month, monthly average and tithes, a chart of tithes, offerings and other giving by month, this year against last, tithe participation and payment methods.", "Finance dashboard: this year against last (demo data)", "(min-width:1000px) 570px, 100vw")}
  </div>
</div></section>

<section class="sec" aria-labelledby="cms-how-h"><div class="ct two">
  <div class="rv">
    <span class="label">How it works</span>
    <h2 class="h2" id="cms-how-h" style="margin-top:1.25rem">One church or many. <span class="mute">Everyone sees only their part.</span></h2>
    <p class="meta" style="margin-top:1.5rem">Pastoral notes are for pastors only. Ushers see names, not contact details. Removing someone's role locks them out at once, profile pictures stay in private storage, and the audit log records which fields changed without storing the values.</p>
  </div>
  <ol class="steps rv">{''.join(f'<li><span class="idx">0{i+1}</span><span><b>{t}</b>{d}</span></li>' for i, (t, d) in enumerate(cms_flow))}</ol>
</div></section>

<section class="sec" id="lumen" aria-labelledby="lumen-h"><div class="ct">
  <div class="two">
    <div class="rv">
      <span class="label">Early access · Download</span>
      <h2 class="h2" id="lumen-h" style="margin-top:1.25rem">Lumen <span class="mute">by Altherix</span></h2>
      <p class="statement">The words on the screen, exactly when the congregation needs them.</p>
      <p class="lede" style="margin-top:1.25rem">Lumen is lyrics and Bible projection software for churches. Build today's service from your songs and Bible readings, then move through it slide by slide on a projector or TV. It runs on macOS and Windows and projects fully offline, with no account. Licensed copies back up their songs online, so a new computer gets them back.</p>
      <div class="btns" style="margin-top:2rem"><a class="btn btn-p" href="/downloads/">Download Lumen</a><a class="btn btn-s" href="{lumen_mail}">Ask about licences</a></div>
      <p class="meta" style="margin-top:.9rem">Free to try with every feature. A licence removes the large “Unlicensed” watermark from the projector. On Windows, Lumen is also on the <a class="more" href="{LUMEN['store']}" target="_blank" rel="noopener">Microsoft Store</a>.</p>
    </div>
    <div class="grid2 rv" style="align-self:start">{''.join(f'<div><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in LUMEN_FEATS[:4])}</div>
  </div>
  <div class="shots-2" style="margin:clamp(48px,6vw,80px) 0 0">
    {shot("lumen-operator", LUMEN_SHOT_ALT, "Operator view: today's service, slides by section, preview and live (demo songs)", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-output", "The projected screen: two lines of lyrics in large white text on a warm sunrise background, with the song title, copyright and CCLI number in small text at the bottom.", "What the congregation sees: theme with an image background and a copyright footer", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-bible-operator", "Lumen Bible tab: a Tamil Bible open at John chapter 3 with verses 16 to 18 selected, verse 16 live and verse 18 in preview, and the passage in the service list between two songs.", "Bibles: type a reference, select verses, and add them to the service", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-bible-output", "The projected screen: John 3:16 in Tamil in large white text on a warm background, with the reference and the Bible's name in small text at the bottom.", "A Bible verse on the projector, with its reference", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-editor", "Lumen song editor: song details on the left, lyrics pasted from a website in the middle, and the four slides it made on the right, with a note that website text was removed.", "Paste lyrics from a website: each stanza becomes a slide and clutter is removed", "(min-width:1000px) 570px, 100vw")}
    {shot("lumen-themes", "Lumen theme editor: a list of themes, a large live preview, and settings for background image, darkening, font, size, alignment, margins and shadow.", "Theme editor: colour, gradient, image or video backgrounds and full text styling", "(min-width:1000px) 570px, 100vw")}
  </div>
</div></section>

<section class="sec" aria-labelledby="lumen-how-h"><div class="ct two">
  <div class="rv">
    <span class="label">How a Sunday works</span>
    <h2 class="h2" id="lumen-how-h" style="margin-top:1.25rem">Plan it on Saturday. <span class="mute">Press Space on Sunday.</span></h2>
    <div class="grid2" style="margin-top:2rem">{''.join(f'<div><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in LUMEN_FEATS[4:])}</div>
    <p class="meta" style="margin-top:1.5rem">Bibles, themes and media stay on your computer. With a licence, Lumen backs up your songs to Altherix so you can restore them on another computer, and you can switch this off in Settings. It collects no analytics or tracking data. You are responsible for your own song copyright licence, such as CCLI; Lumen shows the CCLI number in the footer.</p>
  </div>
  <ol class="steps rv">{''.join(f'<li><span class="idx">0{i+1}</span><span><b>{t}</b>{d}</span></li>' for i, (t, d) in enumerate(LUMEN_FLOW))}</ol>
</div></section>

<section class="sec" id="mandate" aria-labelledby="mandate-h"><div class="ct">
  <figure class="product-fig rv">
    <picture>
      <source type="image/webp" srcset="/assets/mandate-hero-720.webp 720w, /assets/mandate-hero.webp 1200w" sizes="(min-width:1240px) 1160px, 100vw">
      <img src="/assets/mandate-hero.jpg" width="1200" height="674" alt="Illustration: business systems on one side and an AI agent on the other, connected through a gate where some requests pass and one is held for approval." loading="lazy" decoding="async">
    </picture>
  </figure>
  <div class="two">
    <div class="rv">
      <span class="label">In development · Early access soon</span>
      <h2 class="h2" id="mandate-h" style="margin-top:1.25rem">Mandate <span class="mute">by Altherix</span></h2>
      <p class="statement">Your ERP is about to get an AI colleague. Who decides what it can do?</p>
      <p class="lede" style="margin-top:1.25rem">Mandate is a safe way to connect AI agents to the systems your business already runs on.</p>
      <div class="btns" style="margin-top:2rem"><a class="btn btn-p" href="{mailto}">Request early access</a></div>
      <p class="meta" style="margin-top:.9rem">Or email {EMAIL} with the subject &ldquo;Mandate&rdquo;.</p>
    </div>
    <div class="grid2 rv" style="align-self:start">{''.join(f'<div><h3 class="h3">{t}</h3><p class="body">{d}</p></div>' for t, d in feats)}</div>
  </div>
</div></section>

<section class="sec" aria-labelledby="how-h"><div class="ct two">
  <div class="rv"><span class="label">How Mandate works</span><h2 class="h2" id="how-h" style="margin-top:1.25rem">AI that works inside your systems, <span class="mute">only within its mandate.</span></h2></div>
  <ol class="steps rv">{''.join(f'<li><span class="idx">0{i+1}</span><span><b>{t}</b>{d}</span></li>' for i, (t, d) in enumerate(flow))}</ol>
</div></section>

<section class="sec"><div class="ct cta-end rv">
  <div><h2 class="h2">Want to use one of these early?</h2><p class="lede">Tell us which product you're interested in and what you'd use it for. An engineer will reply.</p></div>
  <div class="btns"><a class="btn btn-p" href="{cg_mail}">Try CodeGate</a><a class="btn btn-s" href="/downloads/">Download Lumen</a><a class="btn btn-s" href="{mailto}">Mandate early access</a></div>
</div></section>
</main>
""" + footer()
    write(path, html); PAGES.append((path, "0.8"))

def notfound():
    html = head("Page not found | Altherix", "This page doesn't exist.", "404.html", noindex=True) + nav() + """
<main id="main"><section class="nf page-hero"><div class="ct hero-split"><div>
  <span class="label">404</span><h1 class="h1">This page isn't in production.</h1>
  <p class="lede">The link may be old or mistyped.</p>
  <div class="btns"><a class="btn btn-p" href="/">Go to the homepage</a><a class="btn btn-s" href="/case-studies/">View case studies</a></div>
</div>""" + art("art-404") + """</div></section></main>
""" + footer()
    write("404.html", html)

def seo_files():
    # lastmod = date of the last commit that changed the page, or today if this build changed it.
    urls = "".join(f"<url><loc>{url_for(p)}</loc><lastmod>{last_modified(p)}</lastmod><priority>{pr}</priority></url>" for p, pr in PAGES)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    llms = [f"# Altherix", "",
            "> Altherix (Altherix Codecraft (OPC) Private Limited) is a software engineering company in Coonoor, Tamil Nadu, India (founded in Ooty, the Nilgiris). "
            "It builds custom software, modernizes existing applications, adds automation and AI, and integrates business systems. "
            "Its production platforms include a church management system and a statistical reporting system for an international church organisation in the UK and Ghana, running on Azure.", "",
            f"Contact: {EMAIL} · {PHONE_DISPLAY} · {LINKEDIN}", "",
            "## Services", ""]
    llms += [f"- [{x['name']}]({SITE}/services/{x['slug']}/): {x['short']}" for x in SERVICES]
    llms += ["", "## Products", "",
             f"- [CodeGate]({SITE}/products/#codegate): Online coding assessment. Candidates solve problems in a timed browser editor; hidden tests decide correctness and AI grades edge cases, code quality and efficiency. In use, early access.",
             f"- [HRMS]({SITE}/products/#hrms): A lightweight HR system for small companies in India: employee records, attendance, leave, timesheets, tasks, hiring and payroll. In use, early access.",
             f"- [CMS]({SITE}/products/#cms): Church management software for one church or many: members and households, visitor follow-up with call logs, attendance marked on a phone, tithes and offerings, pastor and finance dashboards, pastoral care, and role-based access with Google sign-in. In use, early access.",
             f"- [Lumen]({SITE}/downloads/): Offline lyrics and Bible projection for churches, for macOS and Windows. Song library with search, Bibles imported from wordproject.org in any language with references and word search, Hindi and Tamil support, Dual Language songs (two languages per slide, e.g. Hindi with Hinglish), service list, themes with image and video backgrounds, second-screen output. Licensed copies back up their songs online and restore them on a new computer. Free trial download, also on the Microsoft Store ({LUMEN['store']}); licences from Altherix. Early access.",
             f"- [Mandate]({SITE}/products/#mandate): A safe gateway between AI agents and business systems such as ERP, SQL databases and in-house apps, with permissions, approvals and an audit log. In development.",
             "", "## Case studies", ""]
    llms += [f"- [{x['title']}]({SITE}/case-studies/{x['slug']}/): {x['oneliner']} ({x['headline'][0]} {x['headline'][1].lower()})" for x in CASES]
    llms += ["", "## Company", "",
             f"- [About and contact]({SITE}/#about)",
             f"- [Careers]({SITE}/careers.html): No open roles at present; Full Stack Development and HR internships are closed. Openings are announced on LinkedIn.",
             f"- [All case studies]({SITE}/case-studies/)", ""]
    write("llms.txt", "\n".join(llms))

# ── PRIVACY ──────────────────────────────────────────────────────────────────
def privacy():
    path = "privacy/index.html"
    def block(x):
        if isinstance(x, list):
            return "<ul class=\"plist\">" + "".join(f"<li>{i}</li>" for i in x) + "</ul>"
        return f"<p>{x}</p>"
    sid = lambda h: re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")
    secs = "".join(f'<div class="block" id="{sid(h)}"><h2 class="h3-lg">{E(h)}</h2>{"".join(block(x) for x in blocks)}</div>' for h, blocks in PRIVACY)
    toc = "".join(f'<a href="#{sid(h)}">{E(h)}</a>' for h, _ in PRIVACY)
    html = head("Data Privacy & Protection Policy | Altherix",
                "How Altherix collects, processes and protects personal data under GDPR, India's DPDP Act 2023 and the IT Act 2000, and how to exercise your data rights.",
                path, [ORG, crumbs_ld([("Home", "/"), ("Privacy", "/privacy/")])]) + nav() + f"""
<main id="main">
<header class="page-hero"><div class="ct">
  {crumbs([("Home", "/"), ("Privacy", "")])}
  <span class="label">Privacy</span>
  <h1 class="h1">Data Privacy &amp; Protection Policy</h1>
  <p class="lede">Version {PRIVACY_META['version']} · Effective {PRIVACY_META['effective']}. How we handle personal data for our clients, their users, our team and visitors to this site.</p>
</div></header>
<section class="sec"><div class="ct article">
  <div class="read-progress" aria-hidden="true"></div>
  <nav class="toc" aria-label="On this page">{toc}</nav>
  <div class="policy">{secs}</div>
</div></section>
</main>
""" + footer()
    write(path, html); PAGES.append((path, "0.3"))

REMOVED = ["erp-inventory-module", "payment-gateway-integration", "accounting-software-integration",
           "clinic-management-enhancement", "learning-platform-features", "delivery-management-system"]

def redirects():
    """Old case-study URLs that no longer exist: send visitors and crawlers to the case studies page."""
    for slug in REMOVED:
        write(f"case-studies/{slug}/index.html", f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Moved | Altherix</title><meta name="robots" content="noindex">
<link rel="canonical" href="{SITE}/case-studies/"><meta http-equiv="refresh" content="0; url=/case-studies/">
</head><body><p><a href="/case-studies/">See our case studies</a></p></body></html>
''')

if __name__ == "__main__":
    home(); cases_index()
    for c in CASES: case_page(c)
    for s in SERVICES: service_page(s)
    products(); downloads(); careers(); privacy(); notfound(); redirects(); seo_files()
    print(f"Built {len(PAGES)} pages + 404, sitemap.xml, robots.txt, llms.txt")
