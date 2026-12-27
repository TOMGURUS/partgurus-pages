"""Turn data/<shop>.json into plain HTML pages: one per shop, one per video.

Run: python3 build.py     (writes shops/<shop>/index.html and shops/<shop>/<video>/index.html)
LISTED = True lets Google list the pages (the page maker reads it from here).
Every run also rewrites sitemap.xml with every page in shops/.

The page maker in the PartGurus admin builds the same pages from base44/shared/shopPages.ts.
Change both together, because each one rebuilds pages the other one made.
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
LISTED = True
SITE = "https://partgurus.com"
PAGES = "https://shops.partgurus.com"
e = html.escape

CSS = """:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#0d1117;color:#fff;font:17px/1.65 Inter,system-ui,sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}header .wrap{display:flex;justify-content:space-between;align-items:center;padding-top:20px;padding-bottom:20px;border-bottom:1px solid #2a313b}
header img{height:44px;width:auto;display:block}h1,h2,h3{font-family:"Space Grotesk",Inter,sans-serif;line-height:1.2;text-wrap:balance}h1{font-size:clamp(30px,5vw,44px);margin:14px 0 16px;max-width:820px}
h2{font-size:25px;margin:52px 0 16px}h3{font-size:17px;margin:20px 0 8px}p{max-width:70ch;margin:0 0 16px;overflow-wrap:break-word}a{color:#a3ff12}a:focus-visible{outline:2px solid #a3ff12;outline-offset:3px}
.crumb{font-size:15px;color:#aab3bf;margin:32px 0 0}.lead{font-size:20px}.cta{display:flex;flex-wrap:wrap;gap:12px 18px;align-items:center;margin:24px 0}
.btn{background:#a3ff12;color:#0d1117;font-weight:700;padding:13px 22px;text-decoration:none}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,280px),1fr));gap:18px}
.card{background:#151b23;border:1px solid #2a313b;color:#fff;text-decoration:none;display:block}.card:hover{border-color:#a3ff12}.card img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;background:#222a34}
.card b,.card small{display:block;padding:12px 16px 0;line-height:1.35}.card small{padding:6px 16px 16px;color:#aab3bf}.tags{display:flex;flex-wrap:wrap;gap:8px;list-style:none;margin:0;padding:0}
.tags li{border:1px solid #2a313b;background:#151b23;padding:4px 11px;font-size:15px}.qa{border-top:1px solid #2a313b;padding:4px 0}.qa h3{margin-top:14px}
.video{aspect-ratio:16/9;width:100%;border:1px solid #2a313b;display:block;background:#000}.note{border:1px solid #a3ff12;padding:14px 18px;margin:20px 0}
.times{list-style:none;padding:0;margin:0}.times li{display:grid;grid-template-columns:64px 1fr;gap:8px;padding:7px 0;max-width:75ch}
footer{margin-top:64px;color:#aab3bf;font-size:15px}footer .wrap{border-top:1px solid #2a313b;padding-top:22px;padding-bottom:40px}"""


def clock(s):
    return f"{s // 60}:{s % 60:02d}"


def short(text, limit=155):
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0].rstrip(",.;") + "..."


def paragraphs(text):
    return "".join(f"<p>{e(p.strip())}</p>" for p in re.split(r"\n\s*\n", text) if p.strip())


def keep(d):
    return {k: x for k, x in d.items() if x}


def faq(qa):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}


def page(title, desc, body, data, image, root, path):
    robots = "" if LISTED else '<meta name="robots" content="noindex">\n'
    ld = "".join('<script type="application/ld+json">%s</script>\n' % json.dumps(d, ensure_ascii=False).replace("<", "\\u003c") for d in data)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{PAGES}/{path}">
{robots}<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{e(image)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700&amp;family=Space+Grotesk:wght@700&amp;display=swap">
<style>{CSS}</style>
{ld}</head>
<body>
<header><div class="wrap"><a href="{SITE}/"><img src="{root}assets/logo.png" alt="PartGurus"></a><a href="{SITE}/shops">All shops</a></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">PartGurus shows American contract manufacturers at work. <a href="{SITE}/about">About</a> · <a href="{SITE}/contact">Contact</a></div></footer>
</body>
</html>
"""


def thumb(v):
    if v.get("image"):
        return f"{PAGES}/{v['image']}"
    return f"https://image.mux.com/{v['mux']}/thumbnail.jpg?width=960" if v.get("mux") else f"https://i.ytimg.com/vi/{v['yt']}/hqdefault.jpg"


def embed(v):
    return f"https://player.mux.com/{v['mux']}?accent-color=%23a3ff12" if v.get("mux") else f"https://www.youtube-nocookie.com/embed/{v['yt']}"


def cards(videos, prefix):
    return '<div class="grid">' + "".join(
        f'<a class="card" href="{prefix}{v["page"]}/"><img src="{(prefix or './') + '../../' + v['image'] if v.get('image') else thumb(v)}" alt="" loading="lazy"><b>{e(v["title"])}</b><small>{clock(v["seconds"]) if v.get("seconds") else "Watch"}</small></a>'
        for v in videos) + "</div>"


def qa_html(qa):
    return "".join(f'<div class="qa"><h3>{e(q)}</h3><p>{e(a)}</p></div>' for q, a in qa)


def cta(s):
    links = []
    if s.get("phone"):
        links.append(f'<a href="tel:+{"".join(c for c in s["phone"] if c.isdigit())}">{e(s["phone"])}</a>')
    if s.get("website_url"):
        links.append(f'<a href="{e(s["website_url"])}">{e(s["name"])}\'s own website</a>')
    return (f'<div class="cta"><a class="btn" href="{SITE}/shops/{s["slug"]}?quote=1">Request a quote</a>'
            f'<span>{" · ".join(links)}</span></div>')


def shop_page(s, videos, qa):
    tags = "".join(f'<h3>{label}</h3><ul class="tags">' + "".join(f"<li>{e(x)}</li>" for x in s[key]) + "</ul>"
                   for label, key in (("Processes", "processes"), ("Materials", "materials"), ("Industries", "industries"), ("Certifications", "certifications")) if s.get(key))
    body = f"""<p class="crumb"><a href="{SITE}/shops">Shops</a> / {e(s['name'])}</p>
<h1>{e(s['name'])}</h1>
<p class="lead">{e(s['card_blurb'])}</p>
{cta(s)}
<h2>Watch {e(s['name'])} at work</h2>
{cards(videos, '')}
<h2>What they do</h2>
{''.join(f'<p>{e(p)}</p>' for p in s['about'])}
{tags}"""
    if qa:
        body += "\n<h2>Questions buyers ask</h2>\n" + qa_html(qa)
    biz = keep({"@context": "https://schema.org", "@type": "LocalBusiness", "name": s["name"], "description": s["card_blurb"],
                "url": s.get("website_url"), "telephone": s.get("phone"), "foundingDate": str(s.get("year_founded") or ""), "slogan": s.get("tagline"), "knowsAbout": s["processes"],
                "address": keep({"@type": "PostalAddress", "addressLocality": s.get("city"), "addressRegion": s.get("state"), "addressCountry": "US"})})
    place = ", ".join(x for x in (s.get("city"), s.get("state")) if x)
    title = " | ".join(x for x in (s["name"], place, "PartGurus") if x)
    return page(title, short(s["card_blurb"]), body, [biz, faq(qa)] if qa else [biz], thumb(videos[0]), "../../", f"shops/{s['slug']}/")


def video_page(s, v, videos, shop_qa):
    # A video carries its own questions, or True to show the shop's.
    qa = v["qa"] if isinstance(v.get("qa"), list) else shop_qa if v.get("qa") else []
    parts = [f"""<p class="crumb"><a href="{SITE}/shops">Shops</a> / <a href="../">{e(s['name'])}</a></p>
<h1>{e(v['title'])}</h1>
<iframe class="video" src="{embed(v)}" title="{e(v['title'])}" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>"""]
    if v.get("note"):
        parts.append(f'<p class="note">{e(v["note"])}</p>')
    if v.get("problem"):
        parts.append(f'<h2>What this video answers</h2><p>{e(v["problem"])}</p>')
    if v.get("summary"):
        parts.append(f'<h2>In short</h2>{paragraphs(v["summary"])}')
    elif s["about"]:
        parts.append(f'<h2>About {e(s["name"])}</h2><p>{e(s["about"][0])}</p>')
    parts.append(cta(s))
    if qa:
        parts.append("<h2>Questions buyers ask</h2>" + qa_html(qa))
    if v.get("notes") and v.get("yt"):
        rows = ""
        for t, n in v["notes"]:
            m, sec = map(int, t.split(":"))
            rows += f'<li><a href="https://www.youtube.com/watch?v={v["yt"]}&amp;t={m * 60 + sec}s">{t}</a><span>{e(n)}</span></li>'
        parts.append(f'<h2>What\'s in the video, minute by minute</h2><ul class="times">{rows}</ul>')
    if v.get("transcript"):
        parts.append(f'<h2>Transcript</h2>{paragraphs(v["transcript"])}')
    others = [o for o in videos if o is not v]
    if others:
        parts.append(f'<h2>More from {e(s["name"])}</h2>' + cards(others, "../"))
    else:
        parts.append(f'<p style="margin-top:40px"><a href="../">See everything {e(s["name"])} does</a></p>')
    blurb = f", {s['card_blurb'][0].lower()}{s['card_blurb'][1:]}" if s["card_blurb"] else ""
    desc = short(" ".join(v["summary"].split()) if v.get("summary") else f"{v['title']}. A video from {s['name']}{blurb}")
    obj = keep({"@context": "https://schema.org", "@type": "VideoObject", "name": v["title"], "description": desc, "thumbnailUrl": thumb(v),
           "duration": f"PT{v['seconds'] // 60}M{v['seconds'] % 60}S" if v.get("seconds") else None, "embedUrl": embed(v),
           "publisher": {"@type": "Organization", "name": "PartGurus", "url": SITE},
           "about": keep({"@type": "Organization", "name": s["name"], "url": s.get("website_url")}),
           "transcript": v.get("transcript")})
    name = v["title"] if s["name"] in v["title"] else f"{v['title']} | {s['name']}"
    return page(f"{name} | PartGurus", desc, "\n".join(parts), [obj] + ([faq(qa)] if qa else []), thumb(v), "../../../", f"shops/{s['slug']}/{v['page']}/")


for f in sorted((ROOT / "data").glob("*.json")):
    d = json.loads(f.read_text())
    s, videos, qa = d["shop"], d["videos"], d["qa"]
    out = ROOT / "shops" / s["slug"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(shop_page(s, videos, qa))
    for v in videos:
        (out / v["page"]).mkdir(exist_ok=True)
        (out / v["page"] / "index.html").write_text(video_page(s, v, videos, qa))
    print(s["name"], "1 company page,", len(videos), "video pages")

paths = sorted(p.parent.relative_to(ROOT).as_posix() for p in (ROOT / "shops").rglob("index.html"))
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                  + "".join(f"<url><loc>{PAGES}/{p}/</loc></url>\n" for p in paths) + "</urlset>\n")
