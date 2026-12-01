#!/usr/bin/env python3
"""Static site generator for Coded Cinema (film.suipce.com).

Reads data/films.json and writes index.html, films/<slug>.html, about.html,
sitemap.xml and robots.txt into the project root.
"""
import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "films.json")
SITE = "https://film.suipce.com"
BRAND = "Coded Cinema"
GA_ID = "G-01QRSQTR81"

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Coded Cinema">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="theme-color" content="#0a0a0b">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' fill='%230a0a0b'/><rect x='18' y='26' width='64' height='48' fill='none' stroke='%23d8a24a' stroke-width='6'/><circle cx='50' cy='50' r='7' fill='%23d8a24a'/></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{css}">
<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{ga}');</script>
{jsonld}
</head>
<body>
<header class="masthead"><div class="wrap">
  <a class="wordmark" href="{home}"><span class="dot"></span>Coded Cinema</a>
  <nav class="nav">
    <a href="{home}#collection">Films</a>
    <a href="{home}#toolkit">Toolkit</a>
    <a href="{home}about">About</a>
    <a href="https://game.suipce.com/" rel="noopener">Games &nearr;</a>
  </nav>
</div></header>
"""

FOOT = """<footer class="foot"><div class="wrap">
  <div>
    <div class="brand">Coded Cinema</div>
    <p class="lic" style="margin-top:12px">An index of films written as code. Every work is credited to its author and linked at source; licences differ per project and are stated on each entry. Copyright stays with the creators.</p>
  </div>
  <nav>
    <a href="{home}">Index</a>
    <a href="{home}about">About</a>
    <a href="{home}sitemap.xml">Sitemap</a>
    <a href="https://github.com/nilgpt2024" rel="noopener">GitHub</a>
  </nav>
</div></footer>
</body>
</html>
"""


def esc(s):
    return html.escape(str(s), quote=True)


def iso_duration(d):
    m = re.fullmatch(r"(\d+):(\d{2})", d or "")
    if not m:
        return None
    return "PT{}M{}S".format(int(m.group(1)), int(m.group(2)))


def poster(film, idx, cls="poster"):
    c1, c2 = film["accent"]
    return (
        '<span class="{cls}" style="--c1:{c1};--c2:{c2}">'
        '<span class="tag">{lic}</span>'
        '<span class="num">{idx:02d}</span>'
        '<span class="cardface"><span class="k">{cat}</span>'
        '<span class="t">{title}</span></span>'
        '<span class="rule">{creator}</span>'
        '<span class="clock">{dur}</span>'
        "</span>"
    ).format(
        cls=cls,
        c1=c1,
        c2=c2,
        lic=esc(film["license"]).split(":")[0],
        idx=idx,
        cat=esc(film["category"]),
        title=esc(film["title"]),
        creator=esc(film["creator"]),
        dur=esc(film["duration"]),
    )


def card(film, idx, home):
    chips = "".join('<span class="chip">{}</span>'.format(esc(s)) for s in film["stack"][:4])
    return """<a class="card" href="{home}films/{slug}">
  {poster}
  <span class="meta">
    <span class="cat">{cat} · {year}</span>
    <h3>{title}</h3>
    <span class="by">{creator}</span>
    <span class="chips">{chips}</span>
  </span>
</a>""".format(
        home=home,
        slug=film["slug"],
        poster=poster(film, idx),
        cat=esc(film["category"]),
        year=esc(film["year"]),
        title=esc(film["title"]),
        creator=esc(film["creator"]),
        chips=chips,
    )


def build():
    with open(DATA, encoding="utf-8") as f:
        films = json.load(f)

    works = [f for f in films if f["kind"] == "work"]
    rest = [f for f in films if f["kind"] != "work"]
    featured = next((f for f in works if f.get("featured")), works[0])
    gallery = [f for f in works if f["slug"] != featured["slug"]]
    creators = sorted({f["creator"] for f in films})

    os.makedirs(os.path.join(ROOT, "films"), exist_ok=True)

    # ---------- index ----------
    feat_idx = films.index(featured) + 1
    feature_block = """<a class="feature" href="./films/{slug}">
  {poster}
  <div class="feature-body">
    <span class="k">Opening film</span>
    <h3>{title}</h3>
    <p>{lede}</p>
    <span class="go">Read the entry &rarr;</span>
  </div>
</a>""".format(
        slug=featured["slug"],
        poster=poster(featured, feat_idx),
        title=esc(featured["title"]),
        lede=esc(featured["blurb"][0][:190]).rsplit(" ", 1)[0] + "…",
    )

    cards = []
    for f in gallery:
        cards.append(card(f, films.index(f) + 1, "./"))
    grid = "\n".join(cards)

    rows = []
    for f in rest:
        rows.append(
            '<a class="row" href="./films/{}"><span class="idx">{:02d}</span>'
            '<span class="t">{}, <small>{}</small></span>'
            '<span class="r">{}</span></a>'.format(
                f["slug"],
                films.index(f) + 1,
                esc(f["title"]),
                esc(f["blurb"][0][:150]).rsplit(" ", 1)[0] + "…",
                esc(f["kind"]),
            )
        )
    rows_html = "\n".join(rows)

    jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": BRAND,
            "url": SITE + "/",
            "description": "A curated index of short films written as code — three.js, Canvas, p5.js and GLSL rendered frame by frame.",
            "isPartOf": {"@type": "WebSite", "name": "suipce.com", "url": "https://suipce.com/"},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(films),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i + 1,
                        "name": f["title"],
                        "url": "{}/films/{}".format(SITE, f["slug"]),
                    }
                    for i, f in enumerate(films)
                ],
            },
        },
        ensure_ascii=False,
    )

    index_html = (
        HEAD.format(
            title="Coded Cinema — Short Films Written as Code, Rendered Frame by Frame",
            desc="A curated index of short films written as code: three.js, Canvas, p5.js and GLSL scenes rendered frame by frame into video. No video model, no stock footage.",
            canonical=SITE + "/",
            css="./assets/style.css",
            home="./",
            ga=GA_ID,
            jsonld='<script type="application/ld+json">{}</script>'.format(jsonld),
        )
        + """
<main>
<section class="hero"><div class="wrap">
  <p class="eyebrow">An index of films written as code</p>
  <h1>Every frame here was <em>computed</em>, not generated.</h1>
  <p class="lede">A short film can now be a repository: geometry, shaders, type and sound written in JavaScript, then rendered one frame at a time in a headless browser and joined by ffmpeg. No video model, no stock footage, no image assets. These are the ones worth watching — and worth reading.</p>
  <div class="figures">
    <div class="figure"><b>{nworks}</b><span>Works catalogued</span></div>
    <div class="figure"><b>{ncreators}</b><span>Creators</span></div>
    <div class="figure"><b>0</b><span>Frames from a video model</span></div>
  </div>
</div></section>

<section class="sec" style="padding:34px 0 0"><div class="wrap">
  {feature}
</div></section>

<section class="sec" id="collection"><div class="wrap">
  <div class="sec-head"><h2>The collection</h2><p>{n} entries · updated as works appear</p></div>
  <div class="grid">
  {grid}
  </div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>How a film gets made this way</h2><p>Five stages, no camera</p></div>
  <div class="pipe">
    <div class="step"><span class="n">01</span><h4>Brief</h4><p>The idea is written down as a treatment and a numbered shot list — a text file, not a storyboard image.</p></div>
    <div class="step"><span class="n">02</span><h4>Structure</h4><p>Every shot becomes a pure function of time. No clocks, no random calls that drift; a seeded generator keeps the world identical on each load.</p></div>
    <div class="step"><span class="n">03</span><h4>Code</h4><p>Geometry, shaders, typography and sound are written in JavaScript. In the strongest projects the repository contains no media files at all.</p></div>
    <div class="step"><span class="n">04</span><h4>Render</h4><p>A headless browser seeks the scene to each frame and captures it — often with several sub-frames per frame for motion blur and clean anti-aliasing.</p></div>
    <div class="step"><span class="n">05</span><h4>Encode</h4><p>ffmpeg joins the frames and the synthesised audio into an MP4. The same code that ran in your browser produced the file.</p></div>
  </div>
  <p class="note">What separates this from text-to-video is what you get besides the file: a work you can re-render at any resolution, change one constant in, fork, or read to learn how the shot was built. The film is the output; the repository is the work.</p>
</div></section>

<section class="sec" id="toolkit"><div class="wrap">
  <div class="sec-head"><h2>Toolkit &amp; index</h2><p>Where the rest of it lives</p></div>
  <div class="rows">
  {rows}
  </div>
</div></section>
</main>
""".format(
            nworks="{:02d}".format(len(works)),
            ncreators="{:02d}".format(len(creators)),
            feature=feature_block,
            n=len(films),
            grid=grid,
            rows=rows_html,
        )
        + FOOT.format(home="./")
    )

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)

    # ---------- film pages ----------
    for i, film in enumerate(films):
        prev_f = films[i - 1] if i > 0 else None
        next_f = films[i + 1] if i < len(films) - 1 else None

        body = "\n".join("<p>{}</p>".format(esc(p)) for p in film["blurb"])
        specs = "".join(
            "<div><dt>{}</dt><dd>{}</dd></div>".format(esc(k), esc(v))
            for k, v in film["specs"].items()
        )

        ld = {
            "@context": "https://schema.org",
            "@type": "CreativeWork",
            "name": film["title"],
            "url": "{}/films/{}".format(SITE, film["slug"]),
            "description": film["blurb"][0],
            "creator": {"@type": "Person", "name": film["creator"], "url": film["creator_url"]},
            "datePublished": film["year"],
            "genre": film["category"],
            "license": film["repo"],
            "isPartOf": {"@type": "CollectionPage", "name": BRAND, "url": SITE + "/"},
        }
        iso = iso_duration(film["duration"])
        if iso:
            ld["duration"] = iso

        pager = '<div class="pager">'
        if prev_f:
            pager += '<a href="./{s}"><span>&larr; Previous</span><b>{t}</b></a>'.format(
                s=prev_f["slug"], t=esc(prev_f["title"])
            )
        if next_f:
            pager += '<a class="nxt" href="./{s}"><span>Next &rarr;</span><b>{t}</b></a>'.format(
                s=next_f["slug"], t=esc(next_f["title"])
            )
        pager += "</div>"

        page = (
            HEAD.format(
                title="{} — {} | Coded Cinema".format(film["title"], film["category"]),
                desc=film["blurb"][0][:158],
                canonical="{}/films/{}".format(SITE, film["slug"]),
                css="../assets/style.css",
                home="../",
                ga=GA_ID,
                jsonld='<script type="application/ld+json">{}</script>'.format(
                    json.dumps(ld, ensure_ascii=False)
                ),
            )
            + """
<main>
<div class="wrap"><div class="crumb"><a href="../">Index</a> / {cat}</div></div>

<section class="film-head"><div class="wrap">
  <p class="eyebrow">{cat}</p>
  <h1>{title}</h1>
  <div class="film-meta">
    <span>By <b>{creator}</b></span>
    <span><b>{dur}</b></span>
    <span><b>{year}</b></span>
    <span>Licence <b>{lic}</b></span>
  </div>
</div></section>

<div class="wrap"><div class="film-stage">
  {poster}
  <p class="cap">Title card generated from this project's own colour palette. Poster stills are published by the source repository, not restaged here.</p>
</div></div>

<section><div class="wrap"><div class="film-body">
  <div class="prose">
    {body}
    <a class="cta" href="{repo}" target="_blank" rel="noopener noreferrer">Watch at source &amp; read the code &nearr;</a>
  </div>
  <aside class="side">
    <h4>Technical record</h4>
    <dl class="spec">{specs}</dl>
    <h4 style="margin-top:26px">Source</h4>
    <div class="spec">
      <div><dt>Repository</dt><dd><a href="{repo}" target="_blank" rel="noopener noreferrer" style="color:var(--acc)">GitHub &nearr;</a></dd></div>
      <div><dt>Author</dt><dd><a href="{curl}" target="_blank" rel="noopener noreferrer">Profile &nearr;</a></dd></div>
    </div>
  </aside>
</div>

{pager}
</div></section>
</main>
""".format(
                cat=esc(film["category"]),
                title=esc(film["title"]),
                creator=esc(film["creator"]),
                dur=esc(film["duration"]),
                year=esc(film["year"]),
                lic=esc(film["license"]),
                poster=poster(film, i + 1),
                body=body,
                repo=film["repo"],
                curl=film["creator_url"],
                specs=specs,
                pager=pager,
            )
            + FOOT.format(home="../")
        )

        with open(
            os.path.join(ROOT, "films", film["slug"] + ".html"), "w", encoding="utf-8"
        ) as f:
            f.write(page)

    # ---------- about ----------
    about = (
        HEAD.format(
            title="About — Coded Cinema",
            desc="What Coded Cinema is, why these films are code rather than generated video, how entries are chosen and credited, and how to get one corrected.",
            canonical=SITE + "/about",
            css="./assets/style.css",
            home="./",
            ga=GA_ID,
            jsonld="",
        )
        + """
<main>
<section class="film-head"><div class="wrap">
  <p class="eyebrow">About</p>
  <h1>An index, not a feed.</h1>
</div></section>
<div class="wrap"><div class="long">
  <p>Coded Cinema collects short films that were written as programs. The screen is a web page; a headless browser renders it frame by frame; ffmpeg joins the frames and the audio into a file. The creators use three.js, Canvas, SVG, p5.js, WebGL shaders, Remotion or Blender scripts — but in every case the image is computed, not sampled from a diffusion model.</p>

  <p>That distinction is the whole point of this site. A text-to-video model gives you a file. A code-rendered film gives you a file plus a reproducible world: you can re-render it at a different resolution, change one constant and shoot the scene again, read the shader that made the light, or fork it and make a different film. The repository is the work; the MP4 is one of its outputs.</p>

  <h2>What gets listed</h2>
  <p>Entries are chosen on three criteria, in this order. First, the film itself has to be worth watching — this is a cinema index before it is a technical one. Second, the code has to be readable: a repository that ships a treatment, shot list or revision history is worth more here than one that ships only a minified bundle. Third, the licence has to be stated, or its absence has to be stated plainly.</p>

  <p>We do not list prompt screenshots, marketing claims about what a model can do, or videos whose source is unavailable. If a work exists only as a post, it goes to the index section rather than the collection.</p>

  <h2>Credit and licensing</h2>
  <p>Every entry names its author and links to the original repository. Copyright stays with the creator; the licences differ per project, from MIT to mixed terms where code, documentation and demo films are released under separate conditions. The licence shown on each entry is the one declared by the project, not an interpretation — check it before reusing anything.</p>

  <p>If you are a creator and want an entry corrected, re-credited or removed, open an issue on the repository behind this site or write to the address in the footer of <a href="https://game.suipce.com/" style="color:var(--acc)">game.suipce.com</a>. Corrections are handled first; removal requests are handled without argument.</p>

  <h2>Who runs this</h2>
  <p>The same person who runs <a href="https://game.suipce.com/" style="color:var(--acc)">AIGameHub</a>, a curated collection of AI-generated browser games. Both sites come from the same observation: the interesting thing about machine-made work is not that a machine made it, but whether the result is any good, and whether you can learn from how it was built.</p>
</div></div>
</main>
"""
    )
    with open(os.path.join(ROOT, "about.html"), "w", encoding="utf-8") as f:
        f.write(about)

    # ---------- sitemap + robots ----------
    urls = ['<url><loc>{}/</loc><priority>1.0</priority></url>'.format(SITE)]
    urls.append('<url><loc>{}/about</loc><priority>0.6</priority></url>'.format(SITE))
    for film in films:
        urls.append(
            "<url><loc>{}/films/{}</loc><priority>0.8</priority></url>".format(
                SITE, film["slug"]
            )
        )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap)

    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: {}/sitemap.xml\n".format(SITE))

    print("built: index.html, about.html, {} film pages, sitemap.xml, robots.txt".format(len(films)))
    print("works={} creators={} total={}".format(len(works), len(creators), len(films)))


if __name__ == "__main__":
    build()
