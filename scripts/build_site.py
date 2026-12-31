#!/usr/bin/env python3
"""Build MoveX's static GitHub Pages site and Markdown insights."""

from __future__ import annotations

import html
import json
import re
import shutil
import tomllib
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urljoin
import xml.etree.ElementTree as ET



ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
CF_WEB_ANALYTICS = "<!-- Cloudflare Web Analytics --><script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" data-cf-beacon='{" + '"token":"bbc7071c8c9485b8334cd715a3158927"' + "}'></script><!-- End Cloudflare Web Analytics -->"
GTM_ID = "GTM-P5NBMVS6"
GTM_HEAD = (
    "<!-- Google Tag Manager -->"
    "<script>(function(w,d,s,l,i){w[l]=w[l]||[];var loaded=false;"
    "function loadGTM(){if(loaded)return;loaded=true;"
    "w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
    "var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';"
    "j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;"
    "f.parentNode.insertBefore(j,f);}"
    "var imm=/^\\/thank-you(\\/|$)/.test(location.pathname)||/[?&](gtm_debug|gclid|wbraid|gbraid|fbclid)=/i.test(location.search);"
    "if(imm){loadGTM();return;}"
    "['pointerdown','keydown','scroll','touchstart','mousemove'].forEach(function(ev){"
    "w.addEventListener(ev,loadGTM,{once:true,passive:true});});"
    "if(d.readyState==='complete'){setTimeout(loadGTM,5500);}"
    "else{w.addEventListener('load',function(){setTimeout(loadGTM,5500);},{once:true});}"
    f"}})(window,document,'script','dataLayer','{GTM_ID}');</script>"
    "<!-- End Google Tag Manager -->"
)
GTM_NOSCRIPT = (
    "<!-- Google Tag Manager (noscript) -->"
    f'<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" '
    'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>'
    "<!-- End Google Tag Manager (noscript) -->"
)
CONTENT = ROOT / "content" / "articles"
ORIGIN = "https://movexagency.com/"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
ROUTE_ALIASES = {"about": "about-us", "services": "what-we-do", "insights": "our-media"}

SERVICE_ENQUIRIES = {
    "ai-ads.html": ("AI & ChatGPT Ads", "AI advertising readiness review", ["Channel and audience-fit review", "Offer and landing-page alignment", "Creative and message testing plan", "Measurement and ongoing review"]),
    "ai-search-geo.html": ("AI Search & GEO", "AI search visibility review", ["Search and answer-engine visibility audit", "Clear, expert-led page structure", "Structured data and source checks", "Content and authority priorities"]),
    "analytics-tracking.html": ("Web Analytics & Conversion Tracking", "Measurement and tracking review", ["GA4 and Google Tag Manager review", "Key events and conversion definitions", "Consent-aware implementation plan", "Reporting and data-quality checks"]),
    "business-automation.html": ("Business Automation", "Workflow and automation review", ["Enquiry and handoff mapping", "CRM and pipeline workflow design", "Follow-up and notification automation", "Testing, documentation, and refinement"]),
    "ecommerce-seo.html": ("Ecommerce SEO", "Ecommerce search opportunity review", ["Product and category architecture review", "Technical crawl and indexation checks", "Product content and internal-link priorities", "Search visibility measurement"]),
    "google-ads.html": ("Google Ads", "Google Ads account review", ["Account and campaign audit", "Search, Shopping, P-Max, or Demand Gen planning", "Conversion tracking and lead-quality checks", "Ongoing optimization and reporting"]),
    "growth-build.html": ("Growth & Build", "Customer journey and growth review", ["Content and email opportunity mapping", "Conversion journey review", "Analytics and tracking priorities", "A practical improvement roadmap"]),
    "linkedin-ads.html": ("LinkedIn Ads", "B2B campaign opportunity review", ["Audience and decision-maker planning", "Campaign and offer alignment", "Lead form and landing-page review", "Measurement and optimization priorities"]),
    "local-seo.html": ("Local SEO", "Local visibility review", ["Google Business Profile and local signals", "Service-area and location-page review", "Local content and citation priorities", "Calls, enquiries, and visibility tracking"]),
    "paid-social.html": ("Meta & Instagram Ads", "Paid social account review", ["Meta account and campaign audit", "Audience, offer, and creative planning", "Pixel and conversion-event checks", "Testing and ongoing optimization"]),
    "seo.html": ("SEO", "SEO audit and opportunity review", ["Technical and indexability review", "On-page, content, and internal-link priorities", "Off-page and authority considerations", "Search visibility and useful-action measurement"]),
    "web-design.html": ("Web Design", "Website and customer-journey review", ["Audience, offer, and page-structure discovery", "Responsive design and development scope", "Accessibility, speed, and SEO foundations", "Analytics, QA, and launch handover"]),
}

MARKETS = [
    ("ireland", "Ireland", "Ireland-based businesses", "Plan around the way your customers search, compare providers, and make decisions in Ireland. We work remotely and scope every project around the audience, offer, and evidence available—without implying a local office or guaranteed rankings."),
    ("australia", "Australia", "Australian businesses", "Build a practical digital plan for Australian customers, from first discovery through enquiry or purchase. MoveX works remotely and aligns delivery with your audience, business goals, and measurement setup."),
    ("canada", "Canada", "Canadian businesses", "Connect search visibility, paid campaigns, customer journeys, and measurement for Canadian audiences. Work is scoped remotely around the market and the service areas or products you actually support."),
    ("united-states", "United States", "US businesses", "Bring acquisition channels and customer experience into one clear plan for the audiences your business serves across the United States. Scope, priorities, and reporting are agreed before implementation."),
    ("germany", "Germany", "Germany-based businesses", "Plan around the language, audience, offer, and customer journey relevant to your German market. MoveX provides remote-first digital support; localization and implementation needs are agreed with you."),
    ("united-arab-emirates", "United Arab Emirates", "UAE businesses", "Coordinate digital growth work for the audiences and locations your UAE business serves. We begin with the offer, customer journey, and measurement requirements, then define a practical remote scope."),
]

MARKET_SERVICES = [
    ("SEO", "seo/", "Organic visibility, technical foundations, and useful search-led content."),
    ("Local SEO", "local-seo/", "Help customers discover the service areas and locations your business genuinely supports."),
    ("Ecommerce SEO", "ecommerce-seo/", "Improve organic discovery across product, collection, and category journeys."),
    ("Google Ads", "google-ads/", "Search and campaign management shaped around your offer and conversion data."),
    ("AI Search & GEO", "ai-search-geo/", "Make your expertise easier to understand and cite in AI-assisted discovery."),
    ("AI & ChatGPT Ads", "ai-ads/", "Review emerging AI advertising opportunities and plan around audience fit."),
    ("Meta & Instagram Ads", "paid-social/", "Paid social planning, creative testing, and lead or sales measurement."),
    ("LinkedIn Ads", "linkedin-ads/", "Reach relevant professional audiences with a considered B2B campaign plan."),
    ("Web Design", "web-design/", "Clear, responsive websites that help visitors understand and take the next step."),
    ("Business Automation", "business-automation/", "Connect enquiry handling, CRM updates, and follow-up workflows."),
    ("Analytics & Tracking", "analytics-tracking/", "GA4, GTM, conversion events, and reporting foundations."),
    ("Growth & Build", "growth-build/", "Connect content, email, conversion improvement, and customer experience."),
]

MARKET_CONTEXT = {
    "ireland": ("Start with how Irish customers describe the problem, compare providers, and decide to make contact. We’ll agree the locations, search language, and conversion actions that genuinely fit your business.", ["Customer language and search intent", "The towns or service areas you actually cover", "A useful enquiry, booking, or purchase action"]),
    "australia": ("Plan around the Australian audiences and service areas you actually support. Campaign structure, search language, customer journey, and reporting are agreed to fit the business rather than copied from another market.", ["State, city, or service-area boundaries", "Customer intent and offer fit", "Calls, bookings, sales, and lead quality"]),
    "canada": ("Shape the work around your actual Canadian customer groups and coverage. Where language or regional differences matter, confirm them with your team before publishing or launching campaigns.", ["Province and service-area coverage", "Language and customer-intent needs", "Lead quality and conversion definitions"]),
    "united-states": ("Build the plan around the specific audiences, locations, and offers your US business serves. A focused scope helps avoid treating a broad country as one uniform customer market.", ["State or local coverage and exclusions", "Audience, offer, and campaign fit", "Conversion actions and reporting ownership"]),
    "germany": ("Agree the audience, language, terminology, and implementation needs for your German market before pages or campaigns go live. Translation and local review requirements are scoped with your team.", ["German or English audience requirements", "Relevant regional and service coverage", "Reviewed content and measurable customer actions"]),
    "united-arab-emirates": ("Scope around the customer groups and locations your UAE business serves. Language choices, campaign coverage, and any local review requirements are confirmed with your team rather than assumed.", ["Audience and language requirements", "Emirate or service-area coverage", "Lead handling and conversion measurement"]),
}


def fail(message: str) -> None:
    raise SystemExit(f"Build error: {message}")


def load_posts() -> list[dict]:
    posts: list[dict] = []
    CONTENT.mkdir(parents=True, exist_ok=True)
    for path in CONTENT.glob("*.md"):
        if path.name.lower() == "readme.md":
            continue
        raw = path.read_text(encoding="utf-8")
        match = re.match(r"\A\+\+\+\s*\n(.*?)\n\+\+\+\s*\n(.*)\Z", raw, re.S)
        if not match:
            fail(f"{path.relative_to(ROOT)} needs TOML front matter between +++ lines")
        try:
            meta = tomllib.loads(match.group(1))
        except tomllib.TOMLDecodeError as exc:
            fail(f"invalid TOML in {path.name}: {exc}")
        if meta.get("status", "published") != "published":
            continue
        required = ("title", "slug", "date", "description", "excerpt", "category", "image", "image_alt")
        missing = [key for key in required if not meta.get(key)]
        if missing:
            fail(f"{path.name} is missing: {', '.join(missing)}")
        slug = str(meta["slug"])
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            fail(f"{path.name}: slug must use lowercase letters, numbers, and hyphens")
        try:
            published = date.fromisoformat(str(meta["date"]))
        except ValueError:
            fail(f"{path.name}: date must use YYYY-MM-DD")
        image = str(meta["image"])
        if not image.startswith(("https://", "http://")):
            image_path = ROOT / image
            if not image_path.is_file():
                fail(f"{path.name}: image not found: {image}")
        posts.append({**meta, "slug": slug, "published": published, "body": match.group(2), "source": path})
    slugs = [post["slug"] for post in posts]
    if len(slugs) != len(set(slugs)):
        fail("published article slugs must be unique")
    return sorted(posts, key=lambda post: (post["published"], post["slug"]), reverse=True)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def inline_markdown(text: str) -> str:
    """Render common inline Markdown without external packages."""
    safe = html.escape(text, quote=False)
    safe = re.sub(r"`([^`]+)`", r"<code>\1</code>", safe)
    def link(match: re.Match[str]) -> str:
        label, destination = match.group(1), match.group(2)
        if destination.lower().startswith(("javascript:", "data:", "vbscript:")):
            return label
        external = destination.startswith(("https://", "http://"))
        rel = ' rel="noopener noreferrer"' if external else ""
        return f'<a href="{destination}"{rel}>{label}</a>'

    safe = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, safe)
    safe = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", safe)
    safe = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", safe)
    return safe


def render_markdown(source: str) -> str:
    """Dependency-free Markdown renderer for authored MoveX Media posts."""
    lines = source.strip().splitlines()
    out: list[str] = []
    paragraph: list[str] = []
    list_kind: str | None = None
    code_lines: list[str] | None = None

    def close_paragraph() -> None:
        if paragraph:
            out.append(f"<p>{inline_markdown(' '.join(x.strip() for x in paragraph))}</p>")
            paragraph.clear()

    def close_list() -> None:
        nonlocal list_kind
        if list_kind:
            out.append(f"</{list_kind}>")
            list_kind = None

    for line in lines:
        value = line.strip()
        if value.startswith("```"):
            close_paragraph(); close_list()
            if code_lines is None:
                code_lines = []
            else:
                out.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
                code_lines = None
            continue
        if code_lines is not None:
            code_lines.append(line); continue
        if not value:
            close_paragraph(); close_list(); continue
        heading = re.match(r"^(#{1,3})\s+(.+?)\s*#*$", value)
        if heading:
            close_paragraph(); close_list()
            level, title = len(heading.group(1)), heading.group(2)
            anchor = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
            out.append(f'<h{level} id="{esc(anchor)}">{inline_markdown(title)}</h{level}>'); continue
        if value in {"---", "***", "___"}:
            close_paragraph(); close_list(); out.append("<hr>"); continue
        quote = re.match(r"^>\s?(.*)$", value)
        if quote:
            close_paragraph(); close_list()
            out.append(f'<blockquote class="post-quote">{inline_markdown(quote.group(1))}</blockquote>'); continue
        item = re.match(r"^(?:[-*+]\s+|\d+[.)]\s+)(.+)$", value)
        if item:
            close_paragraph()
            kind = "ol" if re.match(r"^\d", value) else "ul"
            if list_kind != kind:
                close_list(); out.append(f"<{kind}>"); list_kind = kind
            out.append(f"<li>{inline_markdown(item.group(1))}</li>"); continue
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", value)
        if m_img:
            close_paragraph(); close_list()
            alt_text = esc(m_img.group(1).strip())
            src_url = esc(m_img.group(2).strip())
            out.append(
                f'<figure class="post-diagram" style="margin:26px 0;padding:0">'
                f'<img src="{src_url}" alt="{alt_text}" width="960" height="440" loading="lazy" decoding="async" '
                f'style="display:block;width:100%;height:auto;border-radius:14px;border:1px solid #dce6df">'
                f'<figcaption style="margin-top:8px;color:#475569;font-size:13px;line-height:1.5">{alt_text}</figcaption>'
                f'</figure>'
            )
            continue
        close_list(); paragraph.append(value)
    close_paragraph(); close_list()
    if code_lines is not None:
        out.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
    return "\n".join(out)


def resolve_service_cta(meta: dict) -> tuple[str, str, str, str, str]:
    haystack = " ".join([
        str(meta.get("category", "")),
        " ".join(str(t) for t in meta.get("tags", [])),
        str(meta.get("title", "")),
        str(meta.get("topic", "")),
    ]).lower()
    if any(k in haystack for k in ("meta", "capi", "paid social")):
        default = (
            "PAID SOCIAL & CAPI",
            "Fix your Meta tracking & scale ROAS",
            "Clean Pixel + Server-Side CAPI deduplication and high-converting Meta ad campaigns.",
            "Explore Meta Ads ↗",
            "/paid-social.html",
        )
    elif any(k in haystack for k in ("ga4", "gtm", "tracking", "analytics", "conversion")):
        default = (
            "ANALYTICS & TRACKING",
            "Stop feeding ads noisy data",
            "Full-stack GA4, GTM, Enhanced Conversions, and Stape server-side tracking audits.",
            "Explore Tracking ↗",
            "/analytics-tracking.html",
        )
    elif any(k in haystack for k in ("google ads", "ppc")):
        default = (
            "GOOGLE ADS",
            "Turn ad spend into qualified leads",
            "High-intent Search, Shopping, and PMax campaigns backed by clean conversion tracking.",
            "Explore Google Ads ↗",
            "/google-ads.html",
        )
    elif any(k in haystack for k in ("local seo", "gbp")):
        default = (
            "LOCAL SEO",
            "Win your local map pack",
            "GBP optimization, local landing pages, and clean citation authority for service businesses.",
            "Explore Local SEO ↗",
            "/local-seo.html",
        )
    elif any(k in haystack for k in ("ecommerce", "shopify")):
        default = (
            "ECOMMERCE SEO",
            "Grow organic store revenue",
            "Technical, category, and product SEO built for high-converting ecommerce brands.",
            "Explore Ecommerce SEO ↗",
            "/ecommerce-seo.html",
        )
    elif any(k in haystack for k in ("ai search", "geo", "aeo")):
        default = (
            "AI SEARCH & GEO",
            "Get cited in AI answers",
            "Structure your expertise so Google AI Overviews, ChatGPT, and Perplexity recommend you.",
            "Explore AI Search ↗",
            "/ai-search-geo.html",
        )
    else:
        default = (
            "SEO SERVICES",
            "Get your priority pages indexed & ranking",
            "Technical audits, crawl hygiene, and international SEO sprints built for compounding leads.",
            "Explore SEO Services ↗",
            "/seo.html",
        )
    return (
        str(meta.get("service_cta_eyebrow") or default[0]).strip(),
        str(meta.get("service_cta_title") or default[1]).strip(),
        str(meta.get("service_cta_copy") or default[2]).strip(),
        str(meta.get("service_cta_label") or default[3]).strip(),
        str(meta.get("service_cta_url") or default[4]).strip(),
    )


def render_post(post: dict, header: str, footer: str) -> str:
    slug = post["slug"]
    canonical = urljoin(ORIGIN, f"insights/{slug}/")
    image = str(post["image"])
    image_url = image if image.startswith(("https://", "http://")) else urljoin(ORIGIN, image)
    published = post["published"].isoformat()
    modified = str(post.get("modified", published))
    tags = post.get("tags", [])
    raw_author = str(post.get("author", "")).strip()
    has_custom_author = bool(raw_author)
    author_name = raw_author or "MoveX Digital"
    if has_custom_author:
        primary_name = re.split(r"\s+[—–-]\s+", raw_author, maxsplit=1)[0].strip()
        words = re.findall(r"[A-Za-z0-9]+", primary_name)
        if len(words) >= 2:
            author_initials = (words[0][0] + words[1][0]).upper()
        elif words and len(words[0]) >= 2:
            author_initials = words[0][:2].upper()
        elif words:
            author_initials = words[0][0].upper()
        else:
            author_initials = "MX"
    else:
        author_initials = "MX"
    author_photo = str(post.get("author_image", "")).strip()
    if not author_photo:
        author_lc = author_name.lower()
        if "fahim" in author_lc or "ferdous" in author_lc:
            author_photo = "/assets/team/ferdous-wahid-fahim.webp"
        elif "tanvir" in author_lc:
            author_photo = "/assets/team/tanvir-ahmed-roni.webp"
    if author_photo and not author_photo.startswith(("http://", "https://", "/")):
        author_photo = f"/{author_photo}"
    author_avatar_html = (
        f'<img class="post-author-photo" src="{esc(author_photo)}" alt="{esc(author_name)}" width="40" height="40" decoding="async">'
        if author_photo
        else f'<span class="post-author-mark" aria-hidden="true">{esc(author_initials)}</span>'
    )
    body_html = render_markdown(post["body"])
    article_schema = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["description"],
        "datePublished": published,
        "dateModified": modified,
        "author": (
            {
                "@type": "Person",
                "name": author_name,
                **(
                    {
                        "url": "https://movexagency.com/ferdous-wahid-fahim/",
                        "sameAs": ["https://www.linkedin.com/in/ferdous-wahid-fahim/"],
                    }
                    if "ferdous wahid fahim" in author_name.lower()
                    else (
                        {"url": "https://movexagency.com/tanvir-ahmed-roni/"}
                        if "tanvir ahmed roni" in author_name.lower()
                        else {}
                    )
                ),
            }
            if has_custom_author
            else {"@type": "Organization", "name": "MoveX Digital"}
        ),
        "publisher": {"@type": "Organization", "name": "MoveX Digital", "url": ORIGIN},
        "mainEntityOfPage": canonical,
        "image": image_url,
        "keywords": tags,
    }
    escaped_schema = json.dumps(article_schema, ensure_ascii=False).replace("</", "<\\/")
    tag_html = "".join(f'<span class="post-topic-tag">{esc(tag)}</span>' for tag in tags)
    cta_eyebrow, cta_title, cta_copy, cta_label, cta_url = resolve_service_cta(post)
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<base href="/">
<meta name="theme-color" content="#fbfaf7">
<title>{esc(post['title'])} | MoveX Media</title>
<meta name="description" content="{esc(post['description'])}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="article"><meta property="og:site_name" content="MoveX Digital">
<meta property="og:title" content="{esc(post['title'])}"><meta property="og:description" content="{esc(post['description'])}">
<meta property="og:url" content="{esc(canonical)}"><meta property="og:image" content="{esc(image_url)}">
<meta property="article:published_time" content="{published}"><meta property="article:modified_time" content="{esc(modified)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="48x48" href="assets/movex-x-mark-48.png">
<link rel="stylesheet" href="assets/movex-header.css"><link rel="stylesheet" href="assets/movex-footer.css">
<link rel="stylesheet" href="assets/movex-mobile.css"><link rel="stylesheet" href="assets/movex-article.css">
<style>.mx-article-page .post-top h1.post-title,h1.post-title{{font-family:"Segoe UI Variable","Aptos","Segoe UI",Arial,sans-serif;font-size:clamp(30px,3.8vw,44px);line-height:1.12;letter-spacing:-0.03em;font-weight:850}}.post-topic-tags{{display:flex;gap:7px;flex-wrap:wrap;margin-top:17px}}.post-topic-tag{{padding:6px 10px;border-radius:999px;background:#edf3ed;color:#176b40;font-size:10px;font-weight:800}}.post-cover{{min-height:clamp(250px,38vw,470px)}}.post-cover>img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}.post-cover:after{{position:absolute;inset:45% 0 0;background:linear-gradient(transparent,#07152d55);content:""}}</style>
<script type="application/ld+json">{escaped_schema}</script>
</head><body class="mx-article-page">
<div class="reading-progress" role="progressbar" aria-label="Article reading progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>
{header}
<main>
<header class="post-shell post-top"><nav class="post-breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span><a href="/our-media/">MoveX Media</a><span aria-hidden="true">/</span><span>{esc(post['category'])}</span></nav>
<span class="post-label">{esc(post['category'])} · MoveX Media</span><h1 class="post-title">{esc(post['title'])}</h1>
<p class="post-deck">{esc(post['excerpt'])}</p><div class="post-meta"><span class="post-author">{author_avatar_html} {f'<a href="/ferdous-wahid-fahim/" style="color:inherit;text-decoration:underline;text-underline-offset:3px">{esc(author_name)}</a>' if "ferdous wahid fahim" in author_name.lower() else (f'<a href="/tanvir-ahmed-roni/" style="color:inherit;text-decoration:underline;text-underline-offset:3px">{esc(author_name)}</a>' if "tanvir ahmed roni" in author_name.lower() else esc(author_name))}</span><i class="post-meta-dot"></i><time datetime="{published}">{post['published'].strftime('%B %d, %Y').replace(' 0', ' ')}</time><i class="post-meta-dot"></i><span>{int(post.get('read_minutes', 6))} min read</span></div><div class="post-topic-tags">{tag_html}</div></header>
<figure class="post-shell post-cover"><img src="{esc(image)}" alt="{esc(post['image_alt'])}" loading="eager"><figcaption>{esc(post['image_alt'])}</figcaption></figure>
<div class="post-shell post-layout"><article class="post-content"><p class="post-intro">{esc(post['excerpt'])}</p>{body_html}
<section class="post-end-cta"><div class="post-cta-lead"><img class="post-cta-avatar" src="/assets/team/ferdous-wahid-fahim.webp" alt="Ferdous Wahid Fahim, Founder at MoveX Digital" width="64" height="64" loading="lazy" decoding="async"><div><h2>Put the next move into practice.</h2><p>Tell MoveX what you want to improve and we’ll help you choose a practical next step.</p></div></div><a href="/#contact">Talk with MoveX ↗</a></section>
<a class="post-back-link" href="/our-media/">← Explore more MoveX insights</a></article><div class="post-sidebar"><aside class="post-toc"><b>Keep exploring</b><a href="/what-we-do/">Explore our services</a><a href="/work/">See selected work</a><a class="toc-service" href="/#contact">Discuss your next move ↗</a></aside><aside class="post-sidebar-cta" aria-label="Recommended service"><span class="post-sidebar-cta-eyebrow">{esc(cta_eyebrow)}</span><h3>{esc(cta_title)}</h3><p>{esc(cta_copy)}</p><a href="{esc(cta_url)}">{esc(cta_label)}</a></aside></div></div>
</main>{footer}<script src="assets/movex-header.js" defer></script><script src="assets/movex-inbox-config.js"></script><script src="assets/movex-footer.js" defer></script><script src="assets/movex-article.js" defer></script>
</body></html>'''


def article_card(post: dict, is_latest: bool) -> str:
    slug = post["slug"]
    title = esc(post["title"])
    excerpt = esc(post["excerpt"])
    category = esc(post["category"])
    raw_image = str(post["image"]).strip()
    image = esc(raw_image if raw_image.startswith(("http://", "https://", "/")) else f"/{raw_image}")
    alt = esc(post["image_alt"])
    published = post["published"].isoformat()
    latest = f'<span class="media-latest-badge"><i aria-hidden="true"></i> LATEST · {post["published"].strftime("%b %d, %Y").upper()}</span>' if is_latest else ""
    topic = esc(str(post.get("topic", "all")))
    search_terms = esc(" ".join([title, excerpt, category, *post.get("tags", [])]))
    return f'''<a class="article-card media-feature-card generated-article-card{' media-latest-card' if is_latest else ''}" data-topic="{topic}" data-search="{search_terms}" href="/insights/{esc(slug)}/" aria-label="Read: {title}"><div class="media-card-visual"><img src="{image}" alt="{alt}" loading="lazy">{latest}</div><div class="media-card-copy"><span>{category.upper()} · {int(post.get('read_minutes', 6))} MIN READ · <time datetime="{published}">{post['published'].strftime('%B %d, %Y').upper()}</time></span><h3>{title}</h3><p>{excerpt}</p><span class="generated-read-link">Read the article <span aria-hidden="true">↗</span></span></div></a>'''


def pretty_slug(path: Path) -> str:
    return ROUTE_ALIASES.get(path.stem, path.stem)


def pretty_url(path: Path) -> str:
    return ORIGIN if path.name == "index.html" else urljoin(ORIGIN, f"{pretty_slug(path)}/")


def rewrite_pretty_urls(content: str) -> str:
    """Point local pages and assets at clean, root-based URLs."""
    for source in sorted(ROOT.glob("*.html"), key=lambda item: len(item.name), reverse=True):
        destination = "/" if source.name == "index.html" else f"/{pretty_slug(source)}/"
        content = re.sub(
            rf"(?<![A-Za-z0-9_./-]){re.escape(source.name)}(?=([?#\"'<>\s]|$))",
            destination,
            content,
            flags=re.I,
        )
    return re.sub(r'(["\'(])assets/', r'\1/assets/', content)


def legacy_redirect(path: Path) -> str:
    target = f"/{pretty_slug(path)}/"
    canonical = urljoin(ORIGIN, f"{pretty_slug(path)}/")
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex, follow"><link rel="canonical" href="{esc(canonical)}"><meta http-equiv="refresh" content="0;url={target}"><title>Page moved | MoveX Digital</title><script>location.replace({json.dumps(target)}+location.search+location.hash)</script></head><body><p>This page has moved. <a href="{target}">Continue to MoveX Digital</a>.</p></body></html>'''


def ensure_page_metadata(path: Path, content: str, canonical: str | None = None) -> str:
    """Give every root-level public HTML page a self-canonical and share metadata."""
    title_match = re.search(r"<title[^>]*>(.*?)</title>", content, re.I | re.S)
    title = html.unescape(re.sub(r"\s+", " ", title_match.group(1)).strip()) if title_match else f"{path.stem.replace('-', ' ').title()} | MoveX Digital"
    description_match = re.search(r'<meta\b(?=[^>]*\bname=["\']description["\'])(?=[^>]*\bcontent=["\'](.*?)["\'])[^>]*>', content, re.I | re.S)
    description = html.unescape(description_match.group(1).strip()) if description_match else f"Explore {title.removesuffix(' | MoveX Digital')} from MoveX Digital. Practical digital strategy, services, and guidance for business growth."
    description = re.sub(r"\s+", " ", description).strip()
    canonical = canonical or pretty_url(path)

    # Replace any stale/duplicate canonical so every page has exactly one URL.
    content = re.sub(r"\s*<link\b(?=[^>]*\brel=[\"']canonical[\"'])[^>]*>", "", content, flags=re.I)
    additions = [f'<link rel="canonical" href="{esc(canonical)}">']
    if not description_match:
        additions.append(f'<meta name="description" content="{esc(description)}">')
    defaults = [
        ("og:type", "website"),
        ("og:site_name", "MoveX Digital"),
        ("og:title", title),
        ("og:description", description),
        ("og:url", canonical),
    ]
    for key, value in defaults:
        if not re.search(rf'<meta\b(?=[^>]*\bproperty=["\']{re.escape(key)}["\'])', content, re.I):
            additions.append(f'<meta property="{esc(key)}" content="{esc(value)}">')
    if not re.search(r'<meta\b(?=[^>]*\bname=["\']twitter:card["\'])', content, re.I):
        additions.append('<meta name="twitter:card" content="summary_large_image">')

    if path.name == "insights.html" and not re.search(r'<link\b(?=[^>]*\btype=["\']application/rss\+xml["\'])', content, re.I):
        additions.append('<link rel="alternate" type="application/rss+xml" title="MoveX Media" href="feed.xml">')
    head_close = re.search(r"</head\s*>", content, re.I)
    if head_close:
        content = content[:head_close.start()] + "\n".join(additions) + "\n" + content[head_close.start():]
    return content


def matching_section_end(content: str, start: int) -> int:
    """Return the end offset of the section beginning at start, including nested sections."""
    token_re = re.compile(r"</?section\b[^>]*>", re.I)
    depth = 0
    for match in token_re.finditer(content, start):
        if match.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                return match.end()
        else:
            depth += 1
    return -1


def service_enquiry_markup(filename: str) -> str:
    service, review, items = SERVICE_ENQUIRIES[filename]
    market_links = " ".join(
        f'<a href="/{slug}/">{name}</a>' for slug, name, _audience, _copy in MARKETS
    )
    included = "".join(f"<li>{esc(item)}</li>" for item in items)
    safe_service = esc(service)
    safe_review = esc(review)
    return f'''<section class="mx-service-enquiry" aria-labelledby="mx-service-enquiry-title"><div class="mx-service-enquiry-inner">
<div class="mx-service-included"><span class="mx-service-kicker">WHAT’S INCLUDED · {safe_service.upper()}</span><h2 id="mx-service-enquiry-title">A clear scope. Work you can review.</h2><p>We agree the priorities, access, deliverables, and reporting before work begins. The exact scope is tailored to your goals and current setup.</p><ul class="mx-service-deliverables">{included}</ul><div class="mx-market-links"><b>Explore service support by market</b><nav aria-label="MoveX service markets">{market_links}</nav></div></div>
<div class="mx-service-form-card"><span class="mx-service-kicker">START HERE · {safe_review.upper()}</span><h2>Let’s discuss {safe_service}.</h2><p>Share a little about your business. We’ll review your goals and suggest a sensible next step.</p>
<form class="mx-service-form" data-mx-lead-form><input type="hidden" name="service" value="{safe_service}">
<label>First name<input name="firstName" autocomplete="given-name" required></label><label>Last name<input name="lastName" autocomplete="family-name"></label>
<label class="mx-form-wide">Work email<input name="email" type="email" autocomplete="email" placeholder="you@company.com" required></label>
<label class="mx-form-wide">What would you like help with?<textarea name="project" placeholder="Your goal, current challenge, or what you’d like to improve…" required></textarea></label>
<button type="submit">Send a {safe_service} enquiry <span aria-hidden="true">↗</span></button><small>We’ll only use these details to respond to your enquiry.</small></form></div></div></section>'''


def add_service_enquiries(filename: str, content: str) -> str:
    if filename not in SERVICE_ENQUIRIES or 'data-mx-lead-form' in content:
        return content
    main = re.search(r"<main\b[^>]*>", content, re.I)
    if not main:
        fail(f"{filename} has no main element for service enquiry insert")
    hero = re.search(r"<section\b[^>]*class=[\"'][^\"']*\bhero\b[^\"']*[\"'][^>]*>", content[main.end():], re.I)
    if not hero:
        fail(f"{filename} has no hero section for service enquiry insert")
    hero_start = main.end() + hero.start()
    hero_end = matching_section_end(content, hero_start)
    if hero_end < 0:
        fail(f"could not find the end of the hero section in {filename}")
    insertion = hero_end
    following = re.match(r"\s*<section\b[^>]*class=[\"'][^\"']*\btrust\b[^\"']*[\"'][^>]*>", content[insertion:], re.I)
    if following:
        trust_start = insertion + following.start()
        trust_end = matching_section_end(content, trust_start)
        if trust_end > 0:
            insertion = trust_end
    stylesheet = '<link rel="stylesheet" href="assets/movex-service-enquiry.css">'
    head = re.search(r"</head\s*>", content, re.I)
    if head and "movex-service-enquiry.css" not in content:
        content = content[:head.start()] + stylesheet + "\n" + content[head.start():]
        if insertion >= head.start():
            insertion += len(stylesheet) + 1
    return content[:insertion] + "\n" + service_enquiry_markup(filename) + "\n" + content[insertion:]


GUIDES_HUB_RULES: dict[str, tuple[str, str, list[str], int]] = {
    "index.html": (
        "Featured Technical Guides",
        "Actionable playbooks on SEO, AI search, paid acquisition, and server-side attribution.",
        [],
        6,
    ),
    "seo.html": (
        "Featured Technical Guides",
        "Deep-dive checklists on Google indexation, AI citations, and search attribution.",
        [
            "discovered-currently-not-indexed",
            "get-cited-perplexity",
            "ga4-google-ads-conversion-mismatch",
        ],
        3,
    ),
    "google-ads.html": (
        "Featured Technical Guides",
        "High-LTV Google Ads playbooks covering CPC benchmarks, local demand capture, and conversion tracking for legal, dental, and medical verticals.",
        [
            "google-ads-cost-law-firms-personal-injury-attorneys",
            "google-ads-local-seo-dentists-implant-clinics-2027",
            "google-ads-ai-search-medical-clinics-psychologists-2027",
        ],
        3,
    ),
    "analytics-tracking.html": (
        "Featured Technical Guides",
        "Implementation guides on server-side GTM hosting, Meta CAPI deduplication, and GA4 reconciliation.",
        [
            "stape-vs-google-cloud",
            "meta-pixel-capi-deduplication",
            "ga4-google-ads-conversion-mismatch",
        ],
        3,
    ),
    "paid-social.html": (
        "Featured Technical Guides",
        "Technical guides on Meta Pixel + CAPI event_id deduplication, server-side GTM, and attribution.",
        [
            "meta-pixel-capi-deduplication",
            "stape-vs-google-cloud",
            "ga4-google-ads-conversion-mismatch",
        ],
        3,
    ),
    "ai-search-geo.html": (
        "Featured Technical Guides",
        "Checklists to earn citations in Perplexity and ChatGPT, fix indexation gaps, and track AI traffic.",
        [
            "get-cited-perplexity",
            "discovered-currently-not-indexed",
            "ga4-google-ads-conversion-mismatch",
        ],
        3,
    ),
}

GUIDES_HUB_CSS = (
    '<style data-movex-guides-css="1">'
    ".mx-guides-hub{padding:clamp(44px,6vw,72px) 0;background:#f7f9f7;border-top:1px solid #dbe4de}"
    ".mx-guides-hub .mx-guides-wrap{width:min(1180px,calc(100% - 40px));margin:0 auto}"
    ".mx-guides-hub .mx-guides-head{display:flex;justify-content:space-between;align-items:flex-end;gap:18px;flex-wrap:wrap;margin-bottom:26px}"
    ".mx-guides-hub .mx-guides-kicker{display:block;font-size:12px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:#0f6c39;margin-bottom:8px}"
    ".mx-guides-hub .mx-guides-head h2{margin:0;font-size:clamp(26px,3.6vw,38px);line-height:1.1;letter-spacing:-.03em;color:#07152d}"
    ".mx-guides-hub .mx-guides-sub{margin:8px 0 0;max-width:64ch;color:#334155;font-size:16px;line-height:1.55}"
    ".mx-guides-hub .mx-guides-all{display:inline-flex;align-items:center;gap:6px;padding:11px 18px;border-radius:999px;background:#0f6c39;color:#ffffff;font-size:14px;font-weight:700;text-decoration:none;white-space:nowrap}"
    ".mx-guides-hub .mx-guides-all:hover,.mx-guides-hub .mx-guides-all:focus-visible{background:#0a522b;outline:2px solid #07152d;outline-offset:2px}"
    ".mx-guides-hub .mx-guides-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px}"
    ".mx-guides-hub .mx-guide-card{display:flex;flex-direction:column;background:#ffffff;border:1px solid #dbe4de;border-radius:18px;overflow:hidden;text-decoration:none;color:#07152d;box-shadow:0 10px 26px rgba(7,21,45,.05);transition:transform .18s ease,border-color .18s ease}"
    ".mx-guides-hub .mx-guide-card:hover,.mx-guides-hub .mx-guide-card:focus-visible{transform:translateY(-2px);border-color:#0f6c39;outline:2px solid #0f6c39;outline-offset:2px}"
    ".mx-guides-hub .mx-guide-thumb{aspect-ratio:16/9;background:#eaf4ed;overflow:hidden}"
    ".mx-guides-hub .mx-guide-thumb img{width:100%;height:100%;object-fit:cover;display:block}"
    ".mx-guides-hub .mx-guide-body{display:flex;flex-direction:column;flex:1 1 auto;padding:18px 20px 20px}"
    ".mx-guides-hub .mx-guide-meta{font-size:12px;font-weight:750;letter-spacing:.04em;text-transform:uppercase;color:#0f6c39;margin-bottom:8px}"
    ".mx-guides-hub .mx-guide-body h3{margin:0 0 8px;font-size:18px;line-height:1.3;letter-spacing:-.02em;color:#07152d}"
    ".mx-guides-hub .mx-guide-body p{margin:0 0 14px;font-size:14px;line-height:1.55;color:#334155;flex:1 1 auto}"
    ".mx-guides-hub .mx-guide-cta{font-size:14px;font-weight:750;color:#0f6c39}"
    "@media(max-width:960px){.mx-guides-hub .mx-guides-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}"
    "@media(max-width:640px){.mx-guides-hub .mx-guides-grid{grid-template-columns:1fr}}"
    "</style>"
)


def inject_guides_hub(filename: str, content: str, posts: list[dict]) -> str:
    if filename not in GUIDES_HUB_RULES or not posts or 'data-movex-guides-hub="1"' in content:
        return content
    heading, subtitle, prefixes, limit = GUIDES_HUB_RULES[filename]
    selected: list[dict] = []
    seen_slugs: set[str] = set()
    if prefixes:
        for pref in prefixes:
            for post in posts:
                if post["slug"] not in seen_slugs and pref in post["slug"]:
                    selected.append(post)
                    seen_slugs.add(post["slug"])
                    break
        if len(selected) < limit:
            for post in posts:
                if post["slug"] not in seen_slugs:
                    selected.append(post)
                    seen_slugs.add(post["slug"])
                    if len(selected) >= limit:
                        break
    else:
        selected = posts[:limit]
    if not selected:
        return content

    cards: list[str] = []
    for post in selected[:limit]:
        slug = esc(post["slug"])
        title = esc(post["title"])
        excerpt = esc(post["excerpt"])
        category = esc(post["category"])
        read_mins = int(post.get("read_minutes", 6))
        raw_img = str(post["image"]).strip()
        img = esc(raw_img if raw_img.startswith(("http://", "https://", "/")) else f"/{raw_img}")
        alt = esc(post["image_alt"])
        cards.append(
            f'<a class="mx-guide-card" href="/insights/{slug}/">'
            f'<div class="mx-guide-thumb"><img src="{img}" alt="{alt}" width="1200" height="675" loading="lazy" decoding="async"></div>'
            f'<div class="mx-guide-body">'
            f'<span class="mx-guide-meta">{category} · {read_mins} min read</span>'
            f"<h3>{title}</h3>"
            f"<p>{excerpt}</p>"
            f'<span class="mx-guide-cta">Read guide <span aria-hidden="true">↗</span></span>'
            f"</div></a>"
        )

    section_html = (
        '<section class="mx-guides-hub" data-movex-guides-hub="1" aria-labelledby="mx-guides-hub-title">'
        '<div class="mx-guides-wrap">'
        '<div class="mx-guides-head">'
        '<div><span class="mx-guides-kicker">MoveX Media · Technical Library</span>'
        f'<h2 id="mx-guides-hub-title">{esc(heading)}</h2>'
        f'<p class="mx-guides-sub">{esc(subtitle)}</p></div>'
        '<a class="mx-guides-all" href="/our-media/">View all guides <span aria-hidden="true">→</span></a>'
        "</div>"
        f'<div class="mx-guides-grid">{"".join(cards)}</div>'
        "</div></section>"
    )

    if "data-movex-guides-css" not in content:
        head_close = re.search(r"</head\s*>", content, re.I)
        if head_close:
            content = content[:head_close.start()] + GUIDES_HUB_CSS + "\n" + content[head_close.start():]

    main_close = re.search(r"</main\s*>", content, re.I)
    if main_close:
        return content[:main_close.start()] + "\n" + section_html + "\n" + content[main_close.start():]
    footer_open = re.search(r'<footer\b[^>]*id=["\']movex-global-footer["\']', content, re.I)
    if footer_open:
        return content[:footer_open.start()] + "\n" + section_html + "\n" + content[footer_open.start():]
    return content


TIER1_INDUSTRIES_CSS = (
    '<style data-movex-tier1-css="1">'
    ".mx-tier1-bar{margin-top:32px;padding-top:26px;border-top:1px solid #dbe4de}"
    ".mx-tier1-kicker{display:block;font-size:11.5px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#0f6c39;margin-bottom:14px}"
    ".mx-tier1-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}"
    ".mx-tier1-card{display:flex;flex-direction:column;padding:18px 20px;background:#ffffff;border:1px solid #dbe4de;border-radius:16px;text-decoration:none;color:#07152d;box-shadow:0 6px 18px rgba(7,21,45,.04);transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease}"
    ".mx-tier1-card:hover,.mx-tier1-card:focus-visible{transform:translateY(-2px);border-color:#0f6c39;box-shadow:0 12px 24px rgba(7,21,45,.08);outline:2px solid #0f6c39;outline-offset:2px}"
    ".mx-tier1-tag{font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#0f6c39;margin-bottom:6px}"
    ".mx-tier1-card h3{margin:0 0 6px;font-size:17px;line-height:1.3;letter-spacing:-.02em;color:#07152d}"
    ".mx-tier1-card p{margin:0;font-size:13.5px;line-height:1.5;color:#334155}"
    "@media(max-width:780px){.mx-tier1-grid{grid-template-columns:1fr}}"
    "</style>"
)


def inject_tier1_links(filename: str, content: str) -> str:
    if 'data-movex-tier1-links="1"' in content:
        return content
    if filename == "index.html":
        bar_html = (
            '<div class="mx-tier1-bar" data-movex-tier1-links="1">'
            '<span class="mx-tier1-kicker">Dedicated Tier-1 Industry Solutions</span>'
            '<div class="mx-tier1-grid">'
            '<a class="mx-tier1-card" href="/law-firm-marketing/"><span class="mx-tier1-tag">Legal PPC &amp; SEO</span><h3>Law Firms &amp; Attorneys ↗</h3><p>High-intent Google Ads, intake call tracking &amp; signed-case attribution.</p></a>'
            '<a class="mx-tier1-card" href="/dental-clinic-marketing/"><span class="mx-tier1-tag">Dental &amp; Implant Growth</span><h3>Dentists &amp; Implant Clinics ↗</h3><p>All-on-4, implant &amp; cosmetic patient booking with Map Pack SEO.</p></a>'
            '<a class="mx-tier1-card" href="/healthcare-clinic-marketing/"><span class="mx-tier1-tag">Healthcare &amp; AI Search</span><h3>Medical Clinics &amp; Psychologists ↗</h3><p>Policy-safe patient acquisition, HIPAA-conscious sGTM &amp; AI citations.</p></a>'
            '</div></div>'
        )
        if "data-movex-tier1-css" not in content:
            head_close = re.search(r"</head\s*>", content, re.I)
            if head_close:
                content = content[:head_close.start()] + TIER1_INDUSTRIES_CSS + "\n" + content[head_close.start():]
        guides_marker = 'data-movex-guides-hub="1"'
        if guides_marker in content:
            hub_start = content.index(guides_marker)
            hub_end = content.find("</div></section>", hub_start)
            if hub_end != -1:
                return content[:hub_end] + bar_html + content[hub_end:]
        main_close = re.search(r"</main\s*>", content, re.I)
        if main_close:
            fallback_sec = '<section class="mx-guides-hub" aria-label="Industry solutions"><div class="mx-guides-wrap">' + bar_html + '</div></section>'
            return content[:main_close.start()] + "\n" + fallback_sec + "\n" + content[main_close.start():]
        return content
    if filename == "services.html":
        spec_cards = (
            '<a href="/law-firm-marketing/" data-movex-tier1-links="1"><b>Law Firms &amp; Attorneys ↗</b><small>Legal Google Ads, intake &amp; signed-case attribution</small></a>'
            '<a href="/dental-clinic-marketing/"><b>Dentists &amp; Implant Clinics ↗</b><small>Implant &amp; cosmetic patient acquisition &amp; Map Pack</small></a>'
            '<a href="/healthcare-clinic-marketing/"><b>Medical Clinics &amp; Psychologists ↗</b><small>Policy-safe Google Ads, sGTM &amp; AI Search visibility</small></a>'
        )
        spec_marker = '<div class="specialist-grid">'
        if spec_marker in content:
            grid_start = content.index(spec_marker)
            grid_end = content.find("</div></div></section>", grid_start)
            if grid_end != -1:
                return content[:grid_end] + spec_cards + content[grid_end:]
    return content

PROFILES_STRIP_CSS = (
    '<style data-movex-profiles-css="1">'
    ".mxp-section,.mxp-section *{box-sizing:border-box}"
    ".mxp-section{background:linear-gradient(180deg,#ffffff 0%,#f8fafc 100%);border-top:1px solid #eef2f6;padding:38px 0 44px;overflow:hidden}"
    ".mxp-head{text-align:center;padding:0 20px;margin-bottom:24px}"
    ".mxp-eyebrow{display:inline-flex;align-items:center;gap:7px;padding:4px 12px;border-radius:999px;background:#ecfdf3;border:1px solid #bbf7d0;color:#006e24;font-size:11px;font-weight:700;letter-spacing:.10em;text-transform:uppercase}"
    ".mxp-live{width:7px;height:7px;border-radius:50%;background:#008a2e;box-shadow:0 0 0 0 rgba(0,138,46,0.45);animation:mxpPulse 2.2s ease-out infinite;flex-shrink:0}"
    "@keyframes mxpPulse{0%{box-shadow:0 0 0 0 rgba(0,138,46,0.45)}70%{box-shadow:0 0 0 6px rgba(0,138,46,0)}100%{box-shadow:0 0 0 0 rgba(0,138,46,0)}}"
    ".mxp-head h2{font-size:clamp(20px,2.2vw,25px);font-weight:800;line-height:1.2;color:#07182f;letter-spacing:-0.02em;margin:10px 0 0}"
    ".mxp-marquee{position:relative;width:100%;overflow:hidden;padding:12px 0;-webkit-mask-image:linear-gradient(90deg,transparent 0%,#000 9%,#000 91%,transparent 100%);mask-image:linear-gradient(90deg,transparent 0%,#000 9%,#000 91%,transparent 100%)}"
    ".mxp-track{display:flex;width:max-content;gap:14px;will-change:transform;animation:mxpScroll 32s linear infinite}"
    ".mxp-group{display:flex;align-items:center;gap:14px;flex-shrink:0}"
    "@keyframes mxpScroll{0%{transform:translate3d(0,0,0)}100%{transform:translate3d(calc(-50% - 7px),0,0)}}"
    ".mxp-marquee:hover .mxp-track,.mxp-marquee:focus-within .mxp-track{animation-play-state:paused}"
    ".mxp-pill{display:inline-flex;align-items:center;gap:11px;padding:10px 18px 10px 11px;border-radius:999px;background:#ffffff;border:1px solid #e2e8f0;box-shadow:0 2px 10px rgba(7,24,47,0.04);text-decoration:none;flex-shrink:0;transition:transform .22s cubic-bezier(.22,1,.36,1),border-color .22s ease,box-shadow .22s ease}"
    ".mxp-pill:hover,.mxp-pill:focus-visible{transform:translateY(-3px) scale(1.02);border-color:var(--brand);box-shadow:0 12px 26px var(--glow),0 0 0 3px var(--ring);outline:none}"
    ".mxp-icon{width:36px;height:36px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0}"
    ".mxp-meta{display:flex;flex-direction:column;line-height:1.2}"
    ".mxp-title{font-size:14.5px;font-weight:700;color:#07182f;white-space:nowrap}"
    ".mxp-sub{font-size:11.5px;font-weight:500;color:#475569;margin-top:2px;white-space:nowrap}"
    ".mxp-arrow{font-size:13.5px;font-weight:700;color:#64748b;margin-left:2px;transition:color .22s ease,transform .22s ease}"
    ".mxp-pill:hover .mxp-arrow,.mxp-pill:focus-visible .mxp-arrow{color:var(--brand);transform:translate(2px,-2px)}"
    '@media (prefers-reduced-motion:reduce){.mxp-live{animation:none}.mxp-track{animation:none;flex-wrap:wrap;justify-content:center;width:auto;padding:0 20px}.mxp-group[aria-hidden="true"]{display:none}}'
    "</style>"
)

PROFILES_STRIP_ITEMS = [
    (
        "LinkedIn",
        "Company Page",
        "https://www.linkedin.com/company/movexagency/?viewAsMember=true",
        "#0A66C2",
        "rgba(10,102,194,0.22)",
        "rgba(10,102,194,0.12)",
        "#0A66C2",
        '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="#fff"><path d="M6.94 8.5H3.56V19.5H6.94V8.5ZM5.25 3.5C4.14 3.5 3.25 4.39 3.25 5.5C3.25 6.6 4.14 7.5 5.25 7.5C6.35 7.5 7.25 6.6 7.25 5.5C7.25 4.39 6.35 3.5 5.25 3.5ZM20.44 13.02C20.44 9.88 18.76 8.22 16.16 8.22C14.37 8.22 13.48 9.2 13.02 9.93V8.5H9.65C9.7 9.48 9.65 19.5 9.65 19.5H13.02V13.36C13.02 13.02 13.05 12.69 13.15 12.45C13.42 11.78 14.03 11.09 15.07 11.09C16.41 11.09 17.06 12.11 17.06 13.6V19.5H20.44V13.02Z"/></svg>',
    ),
    (
        "Clutch",
        "B2B Directory",
        "https://clutch.co/profile/movex-digital-0",
        "#EF4335",
        "rgba(239,67,53,0.22)",
        "rgba(239,67,53,0.12)",
        "#17313B",
        '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M17.2 7.2A7.5 7.5 0 1 0 17.2 16.8" stroke="#ffffff" stroke-width="4.2" stroke-linecap="butt"/><circle cx="12.2" cy="12" r="3.4" fill="#FF3D2E"/></svg>',
    ),
    (
        "GoodFirms",
        "Agency Profile",
        "https://www.goodfirms.co/company/movex-digital",
        "#C59936",
        "rgba(197,153,54,0.25)",
        "rgba(197,153,54,0.14)",
        "#FDF7E7;border:1px solid #EBD7A0",
        '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M12 2.2L4.2 3.2C3.6 3.3 3.2 3.8 3.2 4.4V12.2C3.2 17.1 7.1 20.5 12 22V2.2Z" fill="#CFA344"/><path d="M12 2.2L19.8 3.2C20.4 3.3 20.8 3.8 20.8 4.4V12.2C20.8 17.1 16.9 20.5 12 22V2.2Z" fill="#B38628"/><path d="M12 7.2L13.45 10.14L16.7 10.61L14.35 12.9L14.9 16.14L12 14.61L9.1 16.14L9.65 12.9L7.3 10.61L10.55 10.14L12 7.2Z" fill="#ffffff"/></svg>',
    ),
    (
        "DesignRush",
        "Agency Profile",
        "https://www.designrush.com/agency/profile/movex-digital",
        "#1D4ED8",
        "rgba(29,78,216,0.22)",
        "rgba(29,78,216,0.12)",
        "#0B2545",
        '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none"><path d="M5 5h6.5a6.5 6.5 0 0 1 0 13H5V5zm3.2 3v7h3.3a3.5 3.5 0 0 0 0-7H8.2z" fill="#ffffff"/><path d="M16.5 14.5L20 18l-1.8 1.8-3.5-3.5 1.8-1.8z" fill="#38BDF8"/></svg>',
    ),
    (
        "Dribbble",
        "Design Portfolio",
        "https://dribbble.com/movexdigital",
        "#EA4C89",
        "rgba(234,76,137,0.24)",
        "rgba(234,76,137,0.12)",
        "#EA4C89",
        '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="#fff"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm6.605 4.61a8.502 8.502 0 0 1 1.93 5.314c-.281-.054-3.101-.629-5.943-.271-.065-.141-.12-.293-.184-.445a25.416 25.416 0 0 0-.564-1.236c3.145-1.28 4.577-3.124 4.761-3.362zM12 3.475c2.17 0 4.154.813 5.662 2.148-.152.216-1.443 1.941-4.48 3.08-1.399-2.57-2.95-4.675-3.189-5A8.687 8.687 0 0 1 12 3.475zm-3.633.803a53.896 53.896 0 0 1 3.167 4.935c-3.992 1.063-7.517 1.04-7.896 1.04a8.581 8.581 0 0 1 4.729-5.975zM3.453 12.01v-.26c.37.01 4.512.065 8.775-1.215.25.477.477.965.694 1.453-.109.033-.228.065-.336.098-4.404 1.42-6.747 5.303-6.942 5.629a8.522 8.522 0 0 1-2.19-5.705zM12 20.547a8.482 8.482 0 0 1-5.239-1.8c.152-.315 1.888-3.656 6.703-5.337.022-.01.033-.01.054-.022a35.318 35.318 0 0 1 1.823 6.475 8.4 8.4 0 0 1-3.341.684zm4.761-1.465c-.086-.52-.542-3.015-1.659-6.084 2.679-.423 5.022.271 5.314.369a8.468 8.468 0 0 1-3.655 5.715z"/></svg>',
    ),
    (
        "Facebook",
        "Official Page",
        "https://www.facebook.com/movexdigital/",
        "#1877F2",
        "rgba(24,119,242,0.22)",
        "rgba(24,119,242,0.12)",
        "#1877F2",
        '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="#fff"><path d="M15.12 5.32H17V2.14A26.11 26.11 0 0 0 14.26 2c-2.72 0-4.58 1.66-4.58 4.7v2.62H6.61v3.56h3.07V22h3.68v-9.12h3.06l.46-3.56h-3.52V6.65c0-1.05.29-1.73 1.76-1.73z"/></svg>',
    ),
    (
        "Instagram",
        "@movexdigital.co",
        "https://www.instagram.com/movexdigital.co/",
        "#DD2A7B",
        "rgba(221,42,123,0.24)",
        "rgba(221,42,123,0.12)",
        "radial-gradient(circle at 30% 107%, #fdf497 0%, #fdf497 5%, #fd5949 45%, #d6249f 60%, #285AEB 90%)",
        '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="#fff"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838a6.162 6.162 0 1 0 0 12.324 6.162 6.162 0 0 0 0-12.324zM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm6.406-11.845a1.44 1.44 0 1 0 0 2.881 1.44 1.44 0 0 0 0-2.881z"/></svg>',
    ),
    (
        "Medium",
        "Growth Essays",
        "https://medium.com/@movexdigital",
        "#008A2E",
        "rgba(0,138,46,0.22)",
        "rgba(0,138,46,0.12)",
        "#000000",
        '<svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="#fff"><path d="M13.54 12a6.8 6.8 0 0 1-6.77 6.82A6.8 6.8 0 0 1 0 12a6.8 6.8 0 0 1 6.77-6.82A6.8 6.8 0 0 1 13.54 12zm7.42 0c0 3.54-1.51 6.42-3.38 6.42-1.87 0-3.39-2.88-3.39-6.42s1.52-6.42 3.39-6.42 3.38 2.88 3.38 6.42M24 12c0 3.17-.53 5.75-1.19 5.75-.66 0-1.19-2.58-1.19-5.75s.53-5.75 1.19-5.75C23.47 6.25 24 8.83 24 12z"/></svg>',
    ),
    (
        "Dev.to",
        "Tech Guides",
        "https://dev.to/movex_digital",
        "#0F172A",
        "rgba(15,23,42,0.18)",
        "rgba(15,23,42,0.10)",
        "#0A0A0A",
        '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="#fff"><path d="M7.42 10.05c-.18-.16-.46-.23-.84-.23H6l.02 2.44.04 2.45.56-.02c.41 0 .63-.07.83-.26.24-.24.26-.36.26-2.2 0-1.91-.02-1.96-.29-2.18zM0 4.94v14.12h24V4.94H0zM8.56 15.3c-.44.58-1.06.77-2.53.77H4.71V8.53h1.4c1.67 0 2.16.18 2.6.9.27.43.29.6.32 2.57.05 2.23-.02 2.73-.47 3.3zm5.09-5.47h-2.47v1.77h1.52v1.28l-.72.04-.75.03v1.77l1.22.03 1.2.04v1.28h-1.6c-1.53 0-1.6-.01-1.87-.3l-.3-.28v-3.16c0-3.02.01-3.18.25-3.48.23-.31.25-.31 1.88-.31h1.64v1.3zm4.68 5.45c-.17.43-.64.79-1 .79-.18 0-.45-.15-.67-.39-.32-.32-.45-.63-.82-2.08l-.9-3.39-.45-1.67h.76c.4 0 .75.02.75.05 0 .06 1.16 4.54 1.26 4.83.04.15.32-.7.73-2.3l.66-2.52.74-.04c.4-.02.73 0 .73.04 0 .14-1.67 6.38-1.8 6.68z"/></svg>',
    ),
]

PROFILES_ABOUT_CSS = (
    '<style data-movex-profiles-about-css="1">'
    ".mxpa-section,.mxpa-section *{box-sizing:border-box}"
    ".mxpa-section{background:#f8fafc;border-top:1px solid #e2e8f0;padding:56px 20px}"
    ".mxpa-wrap{max-width:1140px;margin:0 auto;display:grid;grid-template-columns:5fr 7fr;gap:40px;align-items:center}"
    ".mxpa-eyebrow{display:block;font-size:11.5px;font-weight:700;color:#006e24;letter-spacing:.12em;text-transform:uppercase;margin:0 0 10px}"
    ".mxpa-left h2{font-size:clamp(24px,2.6vw,32px);font-weight:800;color:#07182f;line-height:1.18;letter-spacing:-0.02em;margin:0 0 14px}"
    ".mxpa-copy{color:#33485a;font-size:15px;line-height:1.6;margin:0 0 16px}"
    ".mxpa-trust{display:inline-flex;align-items:center;gap:7px;color:#006e24;font-size:13px;font-weight:600}"
    ".mxpa-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:11px}"
    ".mxpa-tile{display:flex;align-items:center;gap:11px;padding:12px 14px;border-radius:13px;background:#ffffff;border:1px solid #e2e8f0;box-shadow:0 2px 8px rgba(7,24,47,0.03);text-decoration:none;transition:border-color .2s ease,transform .2s ease,box-shadow .2s ease}"
    ".mxpa-tile:hover,.mxpa-tile:focus-visible{border-color:var(--brand);transform:translateY(-2px);box-shadow:0 10px 22px var(--glow);outline:none}"
    ".mxpa-icon{width:34px;height:34px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;flex-shrink:0}"
    ".mxpa-meta{display:flex;flex-direction:column;min-width:0;flex:1;line-height:1.22}"
    ".mxpa-name{font-size:14px;font-weight:700;color:#07182f;white-space:nowrap}"
    ".mxpa-role{font-size:12px;font-weight:500;color:#475569;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
    ".mxpa-arrow{font-size:13.5px;font-weight:700;color:#64748b;flex-shrink:0;transition:color .2s ease,transform .2s ease}"
    ".mxpa-tile:hover .mxpa-arrow,.mxpa-tile:focus-visible .mxpa-arrow{color:var(--brand);transform:translate(2px,-2px)}"
    "@media (max-width:860px){.mxpa-wrap{grid-template-columns:1fr;gap:28px}}"
    "@media (max-width:520px){.mxpa-grid{grid-template-columns:1fr}}"
    "</style>"
)


def inject_profiles_strip(filename: str, content: str) -> str:
    if filename == "index.html":
        if 'data-movex-profiles-strip="1"' in content:
            return content

        def _render_pills(clone: bool) -> str:
            attrs = ' tabindex="-1" target="_blank" rel="noopener noreferrer"' if clone else ' target="_blank" rel="noopener noreferrer me"'
            return "".join(
                f'<a href="{url}"{attrs} class="mxp-pill" style="--brand:{brand};--glow:{glow};--ring:{ring}">'
                f'<span class="mxp-icon" style="background:{icon_bg}">{svg}</span>'
                f'<span class="mxp-meta"><span class="mxp-title">{label}</span><span class="mxp-sub">{subline}</span></span>'
                f'<span class="mxp-arrow" aria-hidden="true">↗</span>'
                f"</a>"
                for label, subline, url, brand, glow, ring, icon_bg, svg in PROFILES_STRIP_ITEMS
            )

        section_html = (
            '<section class="mxp-section" data-movex-profiles-strip="1" aria-labelledby="mxp-title">'
            '<div class="mxp-head">'
            '<span class="mxp-eyebrow"><span class="mxp-live" aria-hidden="true"></span>VERIFIED ACROSS 9 OFFICIAL PLATFORMS</span>'
            '<h2 id="mxp-title">Trusted Directories, Social Channels &amp; Publications</h2>'
            "</div>"
            '<div class="mxp-marquee"><div class="mxp-track">'
            f'<div class="mxp-group">{_render_pills(False)}</div>'
            f'<div class="mxp-group" aria-hidden="true">{_render_pills(True)}</div>'
            "</div></div>"
            "</section>"
        )

        if 'data-movex-profiles-css="1"' not in content:
            head_close = content.rfind("</head>")
            if head_close != -1:
                content = content[:head_close] + PROFILES_STRIP_CSS + "\n" + content[head_close:]

        toolkit_idx = content.find("THE MOVEX TOOLKIT")
        sec_end = content.find("</section>", toolkit_idx) if toolkit_idx != -1 else -1
        if sec_end != -1:
            insert_at = sec_end + len("</section>")
            return content[:insert_at] + "\n" + section_html + content[insert_at:]

        main_close = content.rfind("</main>")
        if main_close != -1:
            return content[:main_close] + section_html + "\n" + content[main_close:]
        footer_open = re.search(r"<footer\b", content, re.I)
        if footer_open:
            return content[:footer_open.start()] + section_html + "\n" + content[footer_open.start():]
        return content

    if filename == "about.html":
        if 'data-movex-profiles-about="1"' in content:
            return content

        tiles_html = "".join(
            f'<a href="{url}" target="_blank" rel="noopener noreferrer me" class="mxpa-tile" style="--brand:{brand};--glow:{glow}">'
            f'<span class="mxpa-icon" style="background:{icon_bg}">{svg}</span>'
            f'<span class="mxpa-meta"><span class="mxpa-name">{label}</span><span class="mxpa-role">{subline}</span></span>'
            f'<span class="mxpa-arrow" aria-hidden="true">↗</span>'
            f"</a>"
            for label, subline, url, brand, glow, ring, icon_bg, svg in PROFILES_STRIP_ITEMS
        )

        about_html = (
            '<section class="mxpa-section" data-movex-profiles-about="1" aria-labelledby="mxpa-title">'
            '<div class="mxpa-wrap">'
            '<div class="mxpa-left">'
            '<span class="mxpa-eyebrow">OFFICIAL ENTITY FOOTPRINT</span>'
            '<h2 id="mxpa-title">Verify MoveX Digital Across 9 Official Platforms</h2>'
            '<p class="mxpa-copy">Every listing, design portfolio, and technical publication below is directly maintained by Founder Ferdous Wahid Fahim and the MoveX Digital team.</p>'
            '<div class="mxpa-trust">✓ 9 Verified Channels · Direct Organization Schema</div>'
            "</div>"
            f'<div class="mxpa-grid">{tiles_html}</div>'
            "</div>"
            "</section>"
        )

        if 'data-movex-profiles-about-css="1"' not in content:
            head_close = content.rfind("</head>")
            if head_close != -1:
                content = content[:head_close] + PROFILES_ABOUT_CSS + "\n" + content[head_close:]

        cta_idx = content.rfind('<section class="cta">')
        if cta_idx != -1:
            return content[:cta_idx] + about_html + "\n" + content[cta_idx:]

        main_close = content.rfind("</main>")
        if main_close != -1:
            return content[:main_close] + about_html + "\n" + content[main_close:]
        footer_open = re.search(r"<footer\b", content, re.I)
        if footer_open:
            return content[:footer_open.start()] + about_html + "\n" + content[footer_open.start():]
        return content

    return content

WORK_CASES_CSS = """<style data-movex-work-cases-css="1">
.mxw-section{padding:64px 0;background:#f8fafc;border-top:1px solid #eef2f6;border-bottom:1px solid #eef2f6}
.mxw-inner{width:min(1200px,calc(100% - 48px));margin:0 auto}
.mxw-head{max-width:740px;margin:0 0 28px}
.mxw-eyebrow{display:inline-block;margin:0 0 10px;color:#006e24;font-size:12px;font-weight:800;letter-spacing:.12em;text-transform:uppercase}
.mxw-head h2{margin:0 0 10px;color:#07182f;font-size:clamp(26px,3.2vw,38px);line-height:1.14;font-weight:800;letter-spacing:-.02em}
.mxw-sub{margin:0;color:#33485a;font-size:16px;line-height:1.55}
.mxw-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.mxw-card{background:#ffffff;border:1px solid #e2e8f0;border-radius:18px;padding:24px;box-shadow:0 10px 28px rgba(7,24,47,.05);display:flex;flex-direction:column;gap:12px}
.mxw-badge{display:inline-flex;align-self:flex-start;padding:5px 10px;border-radius:999px;background:#ecfdf3;border:1px solid #bbf7d0;color:#006e24;font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase}
.mxw-card h3{margin:0;color:#07182f;font-size:21px;line-height:1.25;font-weight:800}
.mxw-kpis{display:flex;flex-wrap:wrap;gap:8px}
.mxw-kpi{padding:6px 11px;border-radius:999px;background:#ecfdf3;border:1px solid #bbf7d0;color:#006e24;font-size:13px;font-weight:700;white-space:nowrap}
.mxw-summary{margin:0;color:#33485a;font-size:15px;line-height:1.6}
.mxw-proof{margin-top:4px}
.mxw-proof img{width:100%;height:auto;display:block;border-radius:12px;border:1px solid #e2e8f0}
@media (max-width:820px){.mxw-grid{grid-template-columns:1fr}.mxw-section{padding:48px 0}.mxw-card{padding:20px}}
</style>"""


def inject_work_case_studies(filename: str, content: str) -> str:
    if filename != "work.html" or 'data-movex-work-cases="1"' in content:
        return content
    section_html = (
        '<section class="mxw-section" id="verified-case-studies" data-movex-work-cases="1" aria-labelledby="mxw-heading">'
        '<div class="mxw-inner">'
        '<div class="mxw-head">'
        '<span class="mxw-eyebrow">VERIFIED PERFORMANCE CASE STUDIES</span>'
        '<h2 id="mxw-heading">Real Google Ads &amp; Conversion Tracking Results</h2>'
        '<p class="mxw-sub">Audited campaign outcomes across US, UK, Canada, and international markets.</p>'
        '</div>'
        '<div class="mxw-grid">'
        '<article class="mxw-card">'
        '<span class="mxw-badge">LOCAL BUSINESS · -67% CPA DROP</span>'
        '<h3>Cutting Cost-Per-Conversion from $83.88 Down to $27.87</h3>'
        '<div class="mxw-kpis">'
        '<span class="mxw-kpi">$27.87 New CPA</span>'
        '<span class="mxw-kpi">12.93 Conversions</span>'
        '<span class="mxw-kpi">-67% CPA Drop</span>'
        '</div>'
        '<p class="mxw-summary">Restructured ad groups around high-intent local queries, added a negative keyword shield, and calibrated GA4/GTM conversion signals.</p>'
        '<div class="mxw-proof"><img src="/assets/work/case-study-cpa-drop.webp" alt="Before and After Google Ads CPA Optimization Dashboard" width="960" height="480" loading="lazy" decoding="async"></div>'
        '</article>'
        '<article class="mxw-card">'
        '<span class="mxw-badge">HIGH-VOLUME SCALE · $1.47 CPA</span>'
        '<h3>114,000 Clicks &amp; 1,200 Conversions in 30 Days</h3>'
        '<div class="mxw-kpis">'
        '<span class="mxw-kpi">114K Clicks</span>'
        '<span class="mxw-kpi">1,200 Conversions</span>'
        '<span class="mxw-kpi">$1.47 Avg. CPA</span>'
        '</div>'
        '<p class="mxw-summary">Scaled a 30-day campaign across $1.77K ad spend with full GA4/Google Ads conversion sync and daily search-term pacing.</p>'
        '<div class="mxw-proof"><img src="/assets/work/case-study-growth-dashboard.webp" alt="Google Ads 114K Clicks and 1200 Conversions Growth Dashboard" width="960" height="720" loading="lazy" decoding="async"></div>'
        '</article>'
        '<article class="mxw-card">'
        '<span class="mxw-badge">US HOME SERVICES · $67.7K SPEND</span>'
        '<h3>282 Verified Conversions in 30 Days (72% Phone Calls)</h3>'
        '<div class="mxw-kpis">'
        '<span class="mxw-kpi">282 Leads</span>'
        '<span class="mxw-kpi">203 Phone Calls</span>'
        '<span class="mxw-kpi">79 Web Forms</span>'
        '</div>'
        '<p class="mxw-summary">Separated inbound phone calls from thank-you page forms via GTM and call tracking to eliminate double-counting across $67.7K managed spend.</p>'
        '</article>'
        '<article class="mxw-card">'
        '<span class="mxw-badge">USA CAR RENTAL · 7-DAY SPRINT</span>'
        '<h3>303 Conversions &amp; 20.42% Conversion Rate in 7 Days</h3>'
        '<div class="mxw-kpis">'
        '<span class="mxw-kpi">303 Conversions</span>'
        '<span class="mxw-kpi">20.42% Conv. Rate</span>'
        '<span class="mxw-kpi">$12.90 Avg. CPA</span>'
        '</div>'
        '<p class="mxw-summary">Launched geo-fenced high-intent Search campaigns across $3.91K spend with strict day-one negative exclusions and booking conversion tracking.</p>'
        '</article>'
        '</div>'
        '</div>'
        '</section>'
    )
    if 'data-movex-work-cases-css="1"' not in content:
        head_close = content.rfind("</head>")
        if head_close != -1:
            content = content[:head_close] + WORK_CASES_CSS + "\n" + content[head_close:]
    marker = '<section class="section" id="portfolio">'
    pos = content.find(marker)
    if pos != -1:
        return content[:pos] + section_html + "\n" + content[pos:]
    main_close = content.rfind("</main>")
    if main_close != -1:
        return content[:main_close] + section_html + "\n" + content[main_close:]
    return content

def render_market_page(market: tuple[str, str, str, str], header: str, footer: str) -> str:
    slug, country, audience, intro = market
    market_context, market_checks = MARKET_CONTEXT[slug]
    check_items = "".join(f"<li>{esc(item)}</li>" for item in market_checks)
    cards = "".join(
        f'<a class="market-service-card" href="/{path}"><span> MOVEX SERVICE</span><h3>{esc(name)} for {esc(country)}</h3><p>{esc(description)}</p><b>Explore service ↗</b></a>'
        for name, path, description in MARKET_SERVICES
    )
    schema = {
        "@context": "https://schema.org", "@type": "Service",
        "name": f"Digital marketing services for businesses in {country}",
        "provider": {"@type": "Organization", "name": "MoveX Digital", "url": ORIGIN},
        "areaServed": {"@type": "Country", "name": country},
        "description": intro,
    }
    schema_text = json.dumps(schema, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#f5f8f5"><base href="/"><title>SEO, Google Ads &amp; Digital Marketing for {esc(audience)} | MoveX Digital</title><meta name="description" content="Remote SEO, Google Ads, AI search, web design, analytics, and automation support for {esc(audience)}. Explore services and request a tailored plan."><link rel="canonical" href="{ORIGIN}{slug}/"><link rel="stylesheet" href="assets/movex-header.css"><link rel="stylesheet" href="assets/movex-footer.css"><link rel="stylesheet" href="assets/movex-mobile.css"><link rel="stylesheet" href="assets/movex-service-enquiry.css"><style>
body.mx-market-page{{margin:0;background:#f7f8f5;color:#10203a;font:16px/1.65 "Segoe UI Variable",Aptos,Arial,sans-serif}}.market-main{{padding-bottom:70px}}.market-hero{{padding:clamp(50px,7vw,84px) 0 48px;background:radial-gradient(ellipse at 84% 14%,#dcefe2 0,transparent 40%),linear-gradient(130deg,#f5f8f5,#edf4ef)}}.market-shell{{width:min(1160px,calc(100% - 44px));margin:auto}}.market-kicker{{color:#147b49;font-size:10px;font-weight:850;letter-spacing:.15em;text-transform:uppercase}}.market-hero h1{{max-width:850px;margin:16px 0;color:#07152d;font-size:clamp(42px,7vw,76px);line-height:.98;letter-spacing:-.065em}}.market-hero h1 em{{color:#168447;font-style:normal}}.market-hero p{{max-width:760px;margin:0;color:#536579;font-size:18px;line-height:1.7}}.market-actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:24px}}.market-actions a{{display:inline-flex;align-items:center;min-height:46px;padding:0 18px;border-radius:999px;background:#14834b;color:#fff;font-size:12px;font-weight:850}}.market-actions a+ a{{border:1px solid #dbe5dd;background:#fff;color:#10203a}}.market-note{{margin-top:26px;padding:13px 16px;border:1px solid #dce7df;border-radius:12px;background:#ffffffa8;color:#526579;font-size:12px}}.market-services{{padding:56px 0 20px}}.market-heading{{display:flex;align-items:end;justify-content:space-between;gap:25px;margin-bottom:22px}}.market-heading h2{{margin:8px 0 0;color:#07152d;font-size:clamp(30px,4vw,46px);line-height:1.05;letter-spacing:-.05em}}.market-heading p{{max-width:440px;margin:0;color:#607087;font-size:14px}}.market-service-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px}}.market-service-card{{display:flex;flex-direction:column;min-height:195px;padding:20px;border:1px solid #dfe8e1;border-radius:16px;background:#fff;color:inherit;text-decoration:none;box-shadow:0 12px 30px #07152d08;transition:transform .18s,border-color .18s,box-shadow .18s}}.market-service-card:hover{{transform:translateY(-3px);border-color:#a7cdb1;box-shadow:0 18px 34px #07152d12}}.market-service-card span{{color:#14834b;font-size:9px;font-weight:850;letter-spacing:.12em}}.market-service-card h3{{margin:10px 0 7px;color:#0a1932;font-size:18px;line-height:1.2;letter-spacing:-.025em}}.market-service-card p{{margin:0 0 15px;color:#607087;font-size:12px;line-height:1.55}}.market-service-card b{{margin-top:auto;color:#117545;font-size:11px}}.market-next{{margin-top:24px;padding:23px;border-radius:17px;background:#0a1a33;color:#fff}}.market-next h2{{margin:0 0 6px;font-size:24px;letter-spacing:-.035em}}.market-next p{{margin:0;color:#c7d2dc;font-size:13px}}.market-next a{{display:inline-flex;margin-top:14px;color:#a7e0b9;font-weight:800}}@media(max-width:760px){{.market-shell{{width:calc(100% - 30px)}}.market-hero{{padding:43px 0 32px}}.market-hero p{{font-size:16px}}.market-services{{padding-top:38px}}.market-heading{{display:block}}.market-heading p{{margin-top:10px}}.market-service-grid{{grid-template-columns:1fr 1fr;gap:9px}}.market-service-card{{min-height:180px;padding:15px}}}}@media(max-width:480px){{.market-service-grid{{grid-template-columns:1fr}}.market-service-card{{min-height:0}}}}
</style><script type="application/ld+json">{schema_text}</script></head><body class="mx-market-page">{header}<main class="market-main"><section class="market-hero"><div class="market-shell"><span class="market-kicker">MOVEX DIGITAL · REMOTE SERVICE SUPPORT · {esc(country.upper())}</span><h1>SEO, Google Ads &amp; digital growth for <em>{esc(audience)}.</em></h1><p>{esc(intro)}</p><div class="market-actions"><a href="#market-services">Explore the service mix ↓</a><a href="/#contact">Discuss your business ↗</a></div><div class="market-note"><b>Remote-first delivery:</b> MoveX does not imply a local office in {esc(country)}. We agree service area, language and implementation scope with each business before work starts. Rankings, lead volume, and advertising returns are not guaranteed.</div></div></section><section id="market-services" class="market-services"><div class="market-shell"><header class="market-heading"><div><span class="market-kicker">ONE CONNECTED PLAN</span><h2>Choose the work that fits your next move.</h2></div><p>Start with the channel or customer-journey challenge that matters now. Each service page explains the scope, fit, and practical starting point.</p></header><div class="market-service-grid">{cards}</div><section class="market-context"><div><span class="market-kicker">HOW WE SCOPE {esc(country.upper())} WORK</span><h2>Useful local context comes before channel selection.</h2><p>{esc(market_context)} You stay involved in reviewing market wording, service coverage, offer details, and any claims before launch.</p></div><ul>{check_items}</ul></section><section class="market-next"><h2>Not sure where to begin?</h2><p>Tell us what you want to improve. We’ll help you decide which service deserves attention first.</p><a href="/#contact">Talk through your goals ↗</a></section></div></section></main>{footer}<script src="assets/movex-header.js" defer></script><script src="assets/movex-inbox-config.js"></script><script src="assets/movex-footer.js" defer></script></body></html>'''


def generate_rss(posts: list[dict]) -> bytes:
    """Create a standard RSS feed for public articles authored in GitHub."""
    rss = ET.Element("rss", {"version": "2.0", "xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "MoveX Media"
    ET.SubElement(channel, "link").text = urljoin(ORIGIN, "our-media/")
    ET.SubElement(channel, "description").text = "Practical business strategies, SEO and AI search guidance, paid media insights, platform updates, and automation playbooks from MoveX Digital."
    ET.SubElement(channel, "language").text = "en"
    ET.SubElement(channel, "lastBuildDate").text = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    ET.SubElement(channel, "{http://www.w3.org/2005/Atom}link", {"href": urljoin(ORIGIN, "feed.xml"), "rel": "self", "type": "application/rss+xml"})
    for post in posts:
        item = ET.SubElement(channel, "item")
        canonical = urljoin(ORIGIN, f"insights/{post['slug']}/")
        ET.SubElement(item, "title").text = str(post["title"])
        ET.SubElement(item, "link").text = canonical
        ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = canonical
        ET.SubElement(item, "description").text = str(post["excerpt"])
        ET.SubElement(item, "category").text = str(post["category"])
        ET.SubElement(item, "pubDate").text = datetime.combine(post["published"], datetime.min.time(), tzinfo=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    ET.indent(rss, space="  ")
    return ET.tostring(rss, encoding="utf-8", xml_declaration=True)


def extract_shared_markup() -> tuple[str, str]:
    sample = (ROOT / "index.html").read_text(encoding="utf-8")
    header_match = re.search(r'<header id="movex-global-header".*?</header>', sample, re.S)
    footer_match = re.search(r'<footer id="movex-global-footer".*?</footer>', sample, re.S)
    if not header_match or not footer_match:
        fail("could not find the current shared header/footer in index.html")
    return header_match.group(0), footer_match.group(0)


def render_thank_you(header: str, footer: str) -> str:
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f5f8f5"><meta name="robots" content="noindex,follow">
<title>Thank you | MoveX Digital</title><meta name="description" content="Your message has reached MoveX Digital.">
<link rel="stylesheet" href="/assets/movex-header.css"><link rel="stylesheet" href="/assets/movex-footer.css"><link rel="stylesheet" href="/assets/movex-mobile.css">
<style>
body.mx-thank-you{{background:#f5f8f5;color:#0a1932}}.thanks-main{{min-height:58vh;display:grid;place-items:center;padding:72px 24px 88px;background:radial-gradient(ellipse at 78% 15%,#dcefe3 0,transparent 42%),linear-gradient(135deg,#f8faf7,#eef5ef)}}
.thanks-card{{width:min(760px,100%);padding:clamp(30px,6vw,68px);background:#fff;border:1px solid #dce7df;border-radius:30px;box-shadow:0 24px 70px #0a193211;text-align:center;position:relative;overflow:hidden}}
.thanks-card:before{{content:"";position:absolute;inset:0 0 auto;height:6px;background:linear-gradient(90deg,#16844d 0 58%,#ff9f13 58% 78%,#0a1932 78%)}}
.thanks-mark{{width:76px;height:76px;margin:0 auto 25px;display:grid;place-items:center;border-radius:50%;background:#e9f5ed;color:#13844b;font-size:38px;font-weight:800;box-shadow:0 0 0 9px #f5faf6}}
.thanks-kicker{{font-size:12px;letter-spacing:.16em;font-weight:800;color:#16844d;text-transform:uppercase}}.thanks-card h1{{font-size:clamp(38px,6vw,62px);letter-spacing:-.055em;line-height:1.02;margin:14px 0 18px}}.thanks-card p{{max-width:560px;margin:0 auto;color:#596b83;font-size:18px;line-height:1.65}}
.thanks-actions{{display:flex;justify-content:center;flex-wrap:wrap;gap:12px;margin-top:30px}}.thanks-actions a{{display:inline-flex;align-items:center;justify-content:center;min-height:52px;padding:0 23px;border-radius:999px;text-decoration:none;font-weight:750}}.thanks-primary{{background:#13844b;color:white}}.thanks-secondary{{border:1px solid #dbe4de;color:#0a1932;background:#fff}}
.thanks-note{{margin-top:25px!important;font-size:13px!important}}
@media(max-width:600px){{.thanks-main{{min-height:54vh;padding:38px 18px 55px}}.thanks-card{{border-radius:23px}}.thanks-card p{{font-size:16px}}}}
</style></head><body class="mx-thank-you">{header}<main class="thanks-main"><section class="thanks-card" aria-live="polite"><div class="thanks-mark" aria-hidden="true">✓</div><span class="thanks-kicker">Message received</span><h1 id="thanks-title">Thank you for reaching out.</h1><p id="thanks-copy">Your message is safely with the MoveX team. We’ll review the details and follow up using the contact information you shared.</p><div class="thanks-actions"><a class="thanks-primary" href="/#top">Back to MoveX <span aria-hidden="true">&nbsp;↗</span></a><a class="thanks-secondary" href="/our-media/">Explore our insights</a></div><p class="thanks-note">Need to add something? Email <a href="mailto:ferdouswahidfahim24@gmail.com">ferdouswahidfahim24@gmail.com</a>.</p></section></main>{footer}<script>
const submissionType=new URLSearchParams(location.search).get('type');
if(submissionType==='newsletter'){{document.getElementById('thanks-title').textContent='You’re on the list.';document.getElementById('thanks-copy').textContent='Thanks for subscribing to MoveX Media. Look out for practical strategies, platform updates, and useful ideas in your inbox.';document.querySelector('.thanks-kicker').textContent='Subscription confirmed';}}
</script></body></html>'''


PERF_IMG_MAP = {
    "/assets/home-growth-collage.png": (
        "/assets/home-growth-collage.webp",
        'srcset="/assets/home-growth-collage-sm.webp 480w, /assets/home-growth-collage.webp 720w" sizes="(max-width: 760px) 92vw, 560px" width="720" height="627" fetchpriority="high" decoding="sync"',
    ),
    "/assets/google-ads-account-dashboard.png": (
        "/assets/google-ads-account-dashboard.webp",
        'width="320" height="240" decoding="async"',
    ),
    "/assets/movex-media-space-hero.png": (
        "/assets/movex-media-space-hero.webp",
        'srcset="/assets/movex-media-space-hero-sm.webp 560w, /assets/movex-media-space-hero.webp 1024w" sizes="(max-width: 760px) 92vw, 1024px" width="1024" height="576" fetchpriority="high" decoding="sync"',
    ),
    "/assets/team/movex-human-ai-team.png": (
        "/assets/team/movex-human-ai-team.webp",
        'srcset="/assets/team/movex-human-ai-team-sm.webp 560w, /assets/team/movex-human-ai-team.webp 1024w" sizes="(max-width: 760px) 92vw, 1024px" width="1024" height="576" loading="lazy" decoding="async"',
    ),
    "/assets/service-digital-marketing.png": (
        "/assets/service-digital-marketing.webp",
        'srcset="/assets/service-digital-marketing-sm.webp 520w, /assets/service-digital-marketing.webp 960w" sizes="(max-width: 760px) 92vw, 960px" width="960" height="640" loading="lazy" decoding="async"',
    ),
    "/assets/team/faiyaz-jusaid-fahim.png": (
        "/assets/team/ferdous-wahid-fahim.webp",
        'width="180" height="180" loading="lazy" decoding="async"',
    ),
    "/assets/team/tanvir-ahmed-roni.jpg": (
        "/assets/team/tanvir-ahmed-roni.webp",
        'width="200" height="200" loading="lazy" decoding="async"',
    ),
    "/assets/testimonials/lindsay-oleary.png": (
        "/assets/testimonials/lindsay-oleary.webp",
        'width="120" height="120" loading="lazy" decoding="async"',
    ),
    "/assets/testimonials/joe-barker.png": (
        "/assets/testimonials/joe-barker.webp",
        'width="120" height="120" loading="lazy" decoding="async"',
    ),
    "/assets/testimonials/bryan-blackwell.png": (
        "/assets/testimonials/bryan-blackwell.webp",
        'width="120" height="120" loading="lazy" decoding="async"',
    ),
}

A11Y_CONTRAST_CSS = (
    "<style>"
    ".service-count,.service-count span,.toolkit-board-head>span,.toolkit-footnote{color:#475569!important}"
    ".challenge-list>small,.services-fit>small,.progress-watch>small,.challenge-list .mobile-swipe-note,.challenge-option small{color:#475569!important}"
    ".challenge-option>span{color:#2f3e34!important;background:#dfe3d7!important}"
    ".challenge-option.active>span{color:#fff!important;background:#ffffff2e!important}"
    ".challenge-option.active small{color:#f0f9f4!important}"
    ".service-option.active{background:#12713d!important}"
    ".service-option.active .option-num,.service-option.active small{color:#fff!important}"
    "</style>"
)


def _minify_css_str(raw: str) -> str:
    mini = re.sub(r"/\*[\s\S]*?\*/", "", raw)
    mini = re.sub(r"\s+", " ", mini)
    return re.sub(r"\s*([{}:;,>~])\s*", r"\1", mini).replace(";}", "}").strip()


def optimize_performance_html(content: str, inline_css: dict[str, str]) -> str:
    content = content.replace("https://www.movexdigital.site", "https://movexagency.com")
    content = content.replace("https://movexdigital.site", "https://movexagency.com")
    content = content.replace("ferdouswahidfahim24@gmail.com", "fahim@movexagency.com")





    # 1. Logo images: header eager, footer lazy
    logo_seen = [0]

    def repl_logo(m: re.Match[str]) -> str:
        tag = m.group(0)
        logo_seen[0] += 1
        tag = tag.replace("/assets/movex-digital-logo.png", "/assets/movex-digital-logo.webp")
        if "width=" not in tag:
            attrs = ' width="280" height="80" decoding="async"' if logo_seen[0] == 1 else ' width="280" height="80" loading="lazy" decoding="async"'
            tag = tag[:-1] + attrs + ">"
        return tag

    content = re.sub(r'<img\b[^>]*src="/assets/movex-digital-logo\.png"[^>]*>', repl_logo, content)

    # 2. Raster images -> WebP + responsive srcset + dimensions + lazy/fetchpriority
    for old_src, (new_src, extra) in PERF_IMG_MAP.items():
        if old_src not in content:
            continue
        pat = re.compile(r'<img\b[^>]*src="' + re.escape(old_src) + r'"[^>]*>')

        def repl_img(m: re.Match[str], o: str = old_src, n: str = new_src, ex: str = extra) -> str:
            tag = m.group(0).replace(f'src="{o}"', f'src="{n}"')
            tag = re.sub(r'\s+(?:width|height|loading|decoding|fetchpriority|srcset|sizes)="[^"]*"', "", tag)
            return tag[:-1] + " " + ex + ">"

        content = pat.sub(repl_img, content)

    # 3. Async decode on SVG illustrations
    content = re.sub(
        r'(<img\b[^>]*src="/assets/service-art/[^"]+\.svg"(?![^>]*decoding=)[^>]*)>',
        r'\1 decoding="async">',
        content,
    )

    # 4. Preload hero LCP images in <head>
    if "/assets/home-growth-collage.webp" in content and 'rel="preload" as="image" href="/assets/home-growth-collage.webp"' not in content:
        preload = '<link rel="preload" as="image" href="/assets/home-growth-collage.webp" imagesrcset="/assets/home-growth-collage-sm.webp 480w, /assets/home-growth-collage.webp 720w" imagesizes="(max-width: 760px) 92vw, 560px" fetchpriority="high">'
        content = content.replace("</head>", f"  {preload}\n</head>", 1)
    if "/assets/movex-media-space-hero.webp" in content and 'rel="preload" as="image" href="/assets/movex-media-space-hero.webp"' not in content:
        preload = '<link rel="preload" as="image" href="/assets/movex-media-space-hero.webp" imagesrcset="/assets/movex-media-space-hero-sm.webp 560w, /assets/movex-media-space-hero.webp 1024w" imagesizes="(max-width: 760px) 92vw, 1024px" fetchpriority="high">'
        content = content.replace("</head>", f"  {preload}\n</head>", 1)

    # 5. Inline critical small stylesheets (header + mobile) to eliminate ALL render-blocking requests
    for css_name, css_body in inline_css.items():
        link_pat = re.compile(r'<link\s+rel="stylesheet"\s+href="/assets/' + re.escape(css_name) + r'(?:\?[^"]*)?"\s*/?>')
        if link_pat.search(content):
            content = link_pat.sub(lambda _m, b=css_body: f"<style>{b}</style>", content, count=1)

    # 6. Non-render-blocking footer stylesheet
    old_footer_css = '<link rel="stylesheet" href="/assets/movex-footer.css">'
    new_footer_css = '<link rel="preload" as="style" href="/assets/movex-footer.css" onload="this.onload=null;this.rel=\'stylesheet\'"><noscript><link rel="stylesheet" href="/assets/movex-footer.css"></noscript>'
    if old_footer_css in content and new_footer_css not in content:
        content = content.replace(old_footer_css, new_footer_css, 1)

    # 7. Defer movex-inbox-config.js so it does not sit on the critical path
    content = content.replace(
        '<script src="/assets/movex-inbox-config.js"></script>',
        '<script src="/assets/movex-inbox-config.js" defer></script>',
    )

    # 8. Fix ARIA roles for 100/100 Accessibility & 2/2 Agentic Browsing
    content = content.replace(
        'id="service-options" role="tablist"',
        'id="service-options"',
    )
    content = content.replace(' role="listitem"', "")
    content = content.replace('class="mobile-service-rail" role="list"', 'class="mobile-service-rail"')

    # 9. Inject WCAG AA contrast overrides
    if "A11Y_CONTRAST_CSS" not in content and ".service-count,.service-count span" not in content and "</head>" in content:
        content = content.replace("</head>", f"  {A11Y_CONTRAST_CSS}\n</head>", 1)

    # 10. Guard missing legacy #footer-newsletter-form to prevent console TypeError
    content = content.replace(
        "document.getElementById('footer-newsletter-form').addEventListener(",
        "document.getElementById('footer-newsletter-form')?.addEventListener(",
    )

    # 11. Ensure Discover/AI Search robots directive on all pages without explicit robots meta
    if (
        'http-equiv="refresh"' not in content.lower()
        and not re.search(r'<meta\b[^>]*\bname=["\']robots["\']', content, re.IGNORECASE)
        and "</head>" in content
    ):
        robots_meta = '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">'
        content = content.replace("</head>", f"  {robots_meta}\n</head>", 1)

    # 12. Inject Bing Webmaster Tools verification meta tag
    if "msvalidate.01" not in content and "</head>" in content:
        bing_meta = '<meta name="msvalidate.01" content="1B28EA15F93BB9D1BF9CDBFCF28C4C01">'
        content = content.replace("</head>", f"  {bing_meta}\n</head>", 1)

    # 13. Inject Microsoft Clarity tracking snippet (Project ID: 101qppvpaak)
    if "101qppvpaak" not in content and 'http-equiv="refresh"' not in content.lower() and "</head>" in content:
        clarity_snippet = (
            "<!-- Microsoft Clarity -->\n"
            "<script>\n"
            "(function(c,l,a,r,i,t,y){\n"
            "c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};\n"
            "t=l.createElement(r);t.async=1;t.src=\"https://www.clarity.ms/tag/\"+i+\"?ref=bwt\";\n"
            "y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);\n"
            "})(window,document,\"clarity\",\"script\",\"101qppvpaak\");\n"
            "</script>\n"
        )
        content = content.replace("</head>", f"{clarity_snippet}</head>", 1)

    return content


OFFICIAL_SAME_AS = [
    "https://www.linkedin.com/company/movexagency/",
    "https://clutch.co/profile/movex-digital-0",
    "https://www.goodfirms.co/company/movex-digital",
    "https://www.designrush.com/agency/profile/movex-digital",
    "https://dribbble.com/movexdigital",
    "https://www.facebook.com/movexdigital/",
    "https://www.instagram.com/movexdigital.co/",
    "https://medium.com/@movexdigital",
    "https://dev.to/movex_digital",
]


def _merge_org_same_as(node: object) -> bool:
    changed = False
    if isinstance(node, list):
        for item in node:
            if _merge_org_same_as(item):
                changed = True
        return changed
    if isinstance(node, dict):
        node_type = node.get("@type")
        types = node_type if isinstance(node_type, list) else ([node_type] if isinstance(node_type, str) else [])
        is_org = any(t in ("Organization", "ProfessionalService") for t in types)
        node_name = str(node.get("name", "")).strip()
        if is_org and (not node_name or "movex" in node_name.lower()):
            existing = node.get("sameAs")
            if isinstance(existing, str):
                merged = [existing.strip()] if existing.strip() else []
            elif isinstance(existing, list):
                merged = [str(u).strip() for u in existing if str(u).strip()]
            else:
                merged = []
            for url in OFFICIAL_SAME_AS:
                if url not in merged:
                    merged.append(url)
            node["sameAs"] = merged
            if not node.get("url"):
                node["url"] = ORIGIN
            changed = True
        for val in node.values():
            if isinstance(val, (dict, list)) and _merge_org_same_as(val):
                changed = True
    return changed


def ensure_organization_schema(content: str, is_homepage: bool = False) -> str:
    found_org = False

    def repl_ld(match: re.Match[str]) -> str:
        nonlocal found_org
        raw_json = match.group(2).strip()
        if not raw_json:
            return match.group(0)
        try:
            data = json.loads(raw_json)
        except Exception:
            return match.group(0)
        if _merge_org_same_as(data):
            found_org = True
            serialized = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
            return f"{match.group(1)}{serialized}{match.group(3)}"
        return match.group(0)

    ld_pat = re.compile(
        r'(<script\b[^>]*\btype=["\']application/ld\+json["\'][^>]*>)([\s\S]*?)(</script>)',
        re.IGNORECASE,
    )
    content = ld_pat.sub(repl_ld, content)

    if is_homepage and not found_org:
        org_schema = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": "MoveX Digital",
            "description": "Performance marketing, Google Ads, Meta Ads, Technical SEO, AI Search (GEO), Web Design, and Server-Side GTM tracking agency helping law firms, dental & medical clinics, and growth brands acquire customers across 10+ countries.",
            "url": ORIGIN,
            "logo": urljoin(ORIGIN, "assets/movex-digital-logo.webp"),
            "foundingDate": "2017",
            "email": "fahim@movexagency.com",
            "telephone": "+8801521724734",
            "priceRange": "$1,000+",
            "areaServed": ["United States", "United Kingdom", "Canada", "Australia", "Germany", "United Arab Emirates", "New Zealand", "Bangladesh"],
            "founder": {
                "@type": "Person",
                "name": "Ferdous Wahid Fahim",
                "jobTitle": "Founder & Paid Media Strategist",
                "url": "https://movexagency.com/ferdous-wahid-fahim/",
                "image": "https://movexagency.com/assets/team/ferdous-wahid-fahim.webp",
                "sameAs": ["https://www.linkedin.com/in/ferdous-wahid-fahim/"],
            },
            "sameAs": list(OFFICIAL_SAME_AS),
        }
        org_json = json.dumps(org_schema, ensure_ascii=False).replace("</", "<\\/")
        org_tag = f'<script type="application/ld+json">{org_json}</script>'
        head_close = re.search(r"</head\s*>", content, re.I)
        if head_close:
            content = content[:head_close.start()] + f"  {org_tag}\n" + content[head_close.start():]
    return content


def optimize_dist_assets(dist_assets: Path) -> dict[str, str]:
    inline_css: dict[str, str] = {}
    for css_file in dist_assets.glob("*.css"):
        raw = css_file.read_text(encoding="utf-8")
        if css_file.name == "movex-footer.css" and "content-visibility" not in raw:
            raw += "\n#movex-global-footer{content-visibility:auto;contain-intrinsic-size:1px 420px;}\n"
        mini = _minify_css_str(raw)
        css_file.write_text(mini, encoding="utf-8")
        if css_file.name in {"movex-header.css", "movex-mobile.css"}:
            inline_css[css_file.name] = mini
    # Remove invalid role="listitem" on <article> in movex-mobile.js (fixes Agentic Browsing 2/2)
    mobile_js = dist_assets / "movex-mobile.js"
    if mobile_js.exists():
        js_txt = mobile_js.read_text(encoding="utf-8")
        js_txt = js_txt.replace("card.setAttribute('role', 'listitem');", "")
        js_txt = js_txt.replace('card.setAttribute("role", "listitem");', "")
        js_txt = js_txt.replace("setAttribute('role','listitem')", "removeAttribute('role')")
        js_txt = js_txt.replace('setAttribute("role","listitem")', 'removeAttribute("role")')
        js_txt = js_txt.replace(' role="listitem"', "")
        js_txt = js_txt.replace(" role='listitem'", "")
        js_txt = js_txt.replace("rail.setAttribute('role', 'list');", "")
        js_txt = js_txt.replace('rail.setAttribute("role", "list");', "")
        js_txt = js_txt.replace("setAttribute('role','list')", "removeAttribute('role')")
        js_txt = js_txt.replace('setAttribute("role","list")', 'removeAttribute("role")')
        js_txt = js_txt.replace(' role="list"', "")
        js_txt = js_txt.replace(" role='list'", "")
        mobile_js.write_text(js_txt, encoding="utf-8")
    return inline_css


def build() -> None:
    posts = load_posts()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    for page in ROOT.glob("*.html"):
        if page.name in {"article.html", "portfolio-item.html"}:
            continue
        shutil.copy2(page, DIST / page.name)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    admin_source = ROOT / "admin"
    if admin_source.is_dir():
        shutil.copytree(admin_source, DIST / "admin")
    playbooks_source = ROOT / "playbooks"
    if playbooks_source.is_dir():
        shutil.copytree(playbooks_source, DIST / "playbooks")
    legacy_origin = "https://ferduswahidfahim200624-rgb.github.io/movexdigital-site/"
    for page in DIST.glob("*.html"):
        content = page.read_text(encoding="utf-8")
        if legacy_origin in content:
            content = content.replace(legacy_origin, ORIGIN)
        content = content.replace(
            '<script src="assets/movex-footer.js"',
            '<script src="assets/movex-inbox-config.js"></script><script src="assets/movex-footer.js"',
        )
        content = add_service_enquiries(page.name, content)
        content = inject_guides_hub(page.name, content, posts)
        content = inject_tier1_links(page.name, content)
        content = inject_profiles_strip(page.name, content)
        content = inject_work_case_studies(page.name, content)
        content = rewrite_pretty_urls(content)
        if page.name == "service.html":
            content = ensure_page_metadata(page, content, urljoin(ORIGIN, "seo/"))
            content = re.sub(
                r'<meta\b[^>]*name=["\']robots["\'][^>]*>',
                '<meta name="robots" content="noindex, follow">',
                content,
                flags=re.I,
            )
            if 'name="robots"' not in content.lower():
                content = content.replace("</head>", '<meta name="robots" content="noindex, follow">\n</head>', 1)
        else:
            content = ensure_page_metadata(page, content, pretty_url(page))
        page.write_text(content, encoding="utf-8")

    # Publish public pages on clean folder routes; preserve old .html URLs as
    # redirects so bookmarks and search results continue to resolve.
    for page in list(DIST.glob("*.html")):
        if page.name == "index.html":
            continue
        route = DIST / pretty_slug(page) / "index.html"
        route.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(page, route)
        page.write_text(legacy_redirect(page), encoding="utf-8")
    for public_file in ("robots.txt", "27d7f685f1856f9219ddfbcb279e2174.txt"):
        source = ROOT / public_file
        if source.exists():
            shutil.copy2(source, DIST / source.name)
    if (ROOT / "CNAME").exists():
        shutil.copy2(ROOT / "CNAME", DIST / "CNAME")

    header, footer = extract_shared_markup()
    for market in MARKETS:
        market_html = render_market_page(market, header, footer)
        market_path = DIST / market[0] / "index.html"
        market_path.parent.mkdir(parents=True, exist_ok=True)
        market_path.write_text(ensure_page_metadata(Path(market[0] + ".html"), market_html, urljoin(ORIGIN, market[0] + "/")), encoding="utf-8")
    thank_you = rewrite_pretty_urls(render_thank_you(header, footer))
    thank_you = thank_you.replace(
        '<script src="assets/movex-footer.js"',
        '<script src="assets/movex-inbox-config.js"></script><script src="assets/movex-footer.js"',
    )
    thank_you = ensure_page_metadata(Path("thank-you.html"), thank_you, urljoin(ORIGIN, "thank-you/"))
    thank_you_path = DIST / "thank-you" / "index.html"
    thank_you_path.parent.mkdir(parents=True, exist_ok=True)
    thank_you_path.write_text(thank_you, encoding="utf-8")
    for post in posts:
        out = DIST / "insights" / post["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rewrite_pretty_urls(render_post(post, header, footer)), encoding="utf-8")

    insights = DIST / pretty_slug(ROOT / "insights.html") / "index.html"
    page_html = insights.read_text(encoding="utf-8")
    marker = "<!-- GENERATED_ARTICLE_CARDS -->"
    if marker not in page_html:
        fail("insights.html is missing the <!-- GENERATED_ARTICLE_CARDS --> marker inside its article grid")
    cards = "\n".join(article_card(post, index == 0) for index, post in enumerate(posts))
    page_html = re.sub(r'<span class="media-latest-badge"[^>]*>.*?</span>', '', page_html, flags=re.S)
    page_html = page_html.replace(marker, cards)
    insights.write_text(page_html, encoding="utf-8")

    # Add Cloudflare's privacy-friendly Web Analytics beacon to all public
    # rendered pages. Keep the authenticated admin area out of public analytics.
    # Enforce one uniform global header & footer across all public pages and inject
    # our performance-optimized GTM loader cleanly before </head> (never blocking LCP).
    canonical_header = rewrite_pretty_urls(header)
    canonical_footer = rewrite_pretty_urls(footer)
    if '<a href="/about-us/">About Us</a>' in canonical_footer and '<a href="/ferdous-wahid-fahim/">Founder</a>' not in canonical_footer:
        canonical_footer = canonical_footer.replace(
            '<a href="/about-us/">About Us</a>',
            '<a href="/about-us/">About Us</a><a href="/ferdous-wahid-fahim/">Founder</a>',
            1,
        )
    if '<a href="/ferdous-wahid-fahim/">Founder</a>' in canonical_footer and '<a href="/facts/">Facts</a>' not in canonical_footer:
        canonical_footer = canonical_footer.replace(
            '<a href="/ferdous-wahid-fahim/">Founder</a>',
            '<a href="/ferdous-wahid-fahim/">Founder</a><a href="/facts/">Facts</a>',
            1,
        )
    inline_css = optimize_dist_assets(DIST / "assets")
    for page in DIST.rglob("*.html"):
        if "admin" in page.relative_to(DIST).parts:
            continue
        content = page.read_text(encoding="utf-8")
        if 'http-equiv="refresh"' not in content.lower():
            if '<header id="movex-global-header"' in content:
                content = re.sub(
                    r'<header id="movex-global-header".*?</header>',
                    lambda _m: canonical_header,
                    content,
                    count=1,
                    flags=re.S,
                )
            if '<footer id="movex-global-footer"' in content:
                content = re.sub(
                    r'<footer id="movex-global-footer".*?</footer>',
                    lambda _m: canonical_footer,
                    content,
                    count=1,
                    flags=re.S,
                )
        content = optimize_performance_html(content, inline_css)
        if 'http-equiv="refresh"' not in content.lower():
            if GTM_ID not in content:
                head_close = re.search(r"</head\s*>", content, re.I)
                if head_close:
                    content = content[:head_close.start()] + "\n" + GTM_HEAD + "\n" + content[head_close.start():]
                body_open = re.search(r"<body\b[^>]*>", content, re.I)
                if body_open:
                    content = content[:body_open.end()] + "\n" + GTM_NOSCRIPT + "\n" + content[body_open.end():]
            if "movex-data-layer.js" not in content and "</body>" in content:
                content = content.replace("</body>", '<script src="/assets/movex-data-layer.js" defer></script></body>')
            if '<a href="/about-us/">About Us</a>' in content and '<a href="/ferdous-wahid-fahim/">Founder</a>' not in content:
                content = content.replace(
                    '<a href="/about-us/">About Us</a>',
                    '<a href="/about-us/">About Us</a><a href="/ferdous-wahid-fahim/">Founder</a>',
                    1,
                )
            if page.parent.name == "about-us" and page.name == "index.html" and "<h2>Ferdous Wahid Fahim</h2>" in content:
                content = content.replace(
                    "<h2>Ferdous Wahid Fahim</h2>",
                    '<h2><a href="/ferdous-wahid-fahim/" style="color:inherit;text-decoration:none">Ferdous Wahid Fahim ↗</a></h2>',
                    1,
                )
            if page.parent.name == "about-us" and page.name == "index.html" and "<h2>Tanvir Ahmed Roni</h2>" in content:
                content = content.replace(
                    "<h2>Tanvir Ahmed Roni</h2>",
                    '<h2><a href="/tanvir-ahmed-roni/" style="color:inherit;text-decoration:none">Tanvir Ahmed Roni ↗</a></h2>',
                    1,
                )
            content = ensure_organization_schema(content, is_homepage=(page == DIST / "index.html"))
        page.write_text(content, encoding="utf-8")

    urls: dict[str, str | None] = {ORIGIN: None}
    for page in sorted(ROOT.glob("*.html")):
        if page.name in {"index.html", "thank-you.html", "article.html", "portfolio-item.html", "service.html"}:
            continue
        urls[pretty_url(page)] = None
    if (ROOT / "playbooks" / "index.html").exists():
        urls[urljoin(ORIGIN, "playbooks/")] = None
    if (ROOT / "playbooks").is_dir():
        for pb in sorted((ROOT / "playbooks").glob("*/index.html")):
            urls[urljoin(ORIGIN, f"playbooks/{pb.parent.name}/")] = None
    for slug, _country, _audience, _intro in MARKETS:
        urls[urljoin(ORIGIN, slug + "/")] = None
    for post in posts:
        urls[urljoin(ORIGIN, f"insights/{post['slug']}/")] = post.get("modified", post["published"].isoformat())
    urlset = ET.Element(f"{{{SITEMAP_NS}}}urlset")
    for location, lastmod in sorted(urls.items()):
        url = ET.SubElement(urlset, f"{{{SITEMAP_NS}}}url")
        ET.SubElement(url, f"{{{SITEMAP_NS}}}loc").text = location
        if lastmod:
            ET.SubElement(url, f"{{{SITEMAP_NS}}}lastmod").text = str(lastmod)
    ET.indent(urlset, space="  ")
    (DIST / "sitemap.xml").write_bytes(ET.tostring(urlset, encoding="utf-8", xml_declaration=True))
    (DIST / "feed.xml").write_bytes(generate_rss(posts))
    llms_lines = [
        "# MoveX Digital",
        "",
        "> MoveX Digital is a performance-focused digital marketing agency connecting SEO, AI Search (GEO), Google Ads, Paid Social, Web Design, Analytics & Tracking, and Business Automation for local, ecommerce, and B2B businesses (8+ years of experience, active since 2017–18 across 10+ countries).",
        "",
        "## Core Pages",
        f"- [Home]({ORIGIN}): Agency overview, service selector, and track record.",
        f"- [Official Facts]({urljoin(ORIGIN, 'facts/')}): Verified company entity facts, leadership, services, and official channel links.",
        f"- [What We Do]({urljoin(ORIGIN, 'what-we-do/')}): Full service breakdown across Search & AI, Paid Media, and Growth & Build.",
        f"- [About Us]({urljoin(ORIGIN, 'about-us/')}): Leadership team, methodology, and global reach.",
        f"- [Work]({urljoin(ORIGIN, 'work/')}): Client stories and verified Google Ads case studies.",
        f"- [Our Media]({urljoin(ORIGIN, 'our-media/')}): Practical guides, insights, and platform updates.",
        "",
        "## Leadership",
        f"- [Ferdous Wahid Fahim]({urljoin(ORIGIN, 'ferdous-wahid-fahim/')}): Founder & Paid Media Strategist (also known as Wahid Fahim, Ferdous Fahim, Fahim Wahid, Fahim; active since 2017–18, 8+ years experience).",
        f"- [Tanvir Ahmed Roni]({urljoin(ORIGIN, 'tanvir-ahmed-roni/')}): Co-Founder & Google Ads / Conversion Tracking Specialist.",
        "",
        "## Services",
        f"- [SEO]({urljoin(ORIGIN, 'seo/')})",
        f"- [AI Search & GEO]({urljoin(ORIGIN, 'ai-search-geo/')})",
        f"- [Google Ads]({urljoin(ORIGIN, 'google-ads/')})",
        f"- [Meta & Instagram Ads]({urljoin(ORIGIN, 'paid-social/')})",
        f"- [LinkedIn Ads]({urljoin(ORIGIN, 'linkedin-ads/')})",
        f"- [Web Design]({urljoin(ORIGIN, 'web-design/')})",
        f"- [Analytics & Tracking]({urljoin(ORIGIN, 'analytics-tracking/')})",
        f"- [Business Automation]({urljoin(ORIGIN, 'business-automation/')})",
        f"- [Growth & Build]({urljoin(ORIGIN, 'growth-build/')})",
        "",
        "## Tier-1 Client Solutions",
        f"- [Law Firm & Attorney Marketing]({urljoin(ORIGIN, 'law-firm-marketing/')}): Google Ads, LSA, and SEO for personal injury, family, and immigration law firms.",
        f"- [Dental & Implant Clinic Marketing]({urljoin(ORIGIN, 'dental-clinic-marketing/')}): Patient acquisition via Google Ads, Local SEO, and call tracking for dental & implant clinics.",
        f"- [Medical Clinic & Psychologist Marketing]({urljoin(ORIGIN, 'healthcare-clinic-marketing/')}): Compliant Google Ads and AI Search (GEO) patient growth for medical clinics and psychologists.",
        "",
        "## Verified Profiles (9 Official Platforms)",
        "- [LinkedIn](https://www.linkedin.com/company/movexagency/)",
        "- [Clutch](https://clutch.co/profile/movex-digital-0)",
        "- [GoodFirms](https://www.goodfirms.co/company/movex-digital)",
        "- [DesignRush](https://www.designrush.com/agency/profile/movex-digital)",
        "- [Dribbble](https://dribbble.com/movexdigital)",
        "- [Facebook](https://www.facebook.com/movexdigital/)",
        "- [Instagram](https://www.instagram.com/movexdigital.co/)",
        "- [Medium](https://medium.com/@movexdigital)",
        "- [Dev.to](https://dev.to/movex_digital)",
        "",
        "## Contact",
        "- Email: fahim@movexagency.com",
        "- WhatsApp: +880 1521-724734",
        "",
        "## Published Guides & Insights",
        *[
            f"- [{post['title']}]({urljoin(ORIGIN, 'insights/' + post['slug'] + '/')}): {post['excerpt']}"
            for post in posts
        ],
        "",
    ]
    (DIST / "llms.txt").write_text("\n".join(llms_lines), encoding="utf-8")
    (DIST / ".nojekyll").touch()
    print(f"Built clean-route pages and {len(posts)} published articles into {DIST}")


if __name__ == "__main__":
    build()
