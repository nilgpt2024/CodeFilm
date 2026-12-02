#!/usr/bin/env python3
"""Static site generator for CodeFilm (codefilm.suipce.com).

Reads data/films.json and writes index.html, films/<slug>.html for works,
tools/<slug>.html for toolkits and indexes, about.html, sitemap.xml and
robots.txt into the project root.
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "films.json")
SITE = "https://codefilm.suipce.com"
BRAND = "CodeFilm"
GA_ID = "G-01QRSQTR81"
DESC = ("A curated hub of films written as code — three.js, Canvas, p5.js and GLSL "
        "rendered frame by frame — plus the toolkits that make them. Playable entries run in place.")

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
<meta property="og:site_name" content="CodeFilm">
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
  <a class="wordmark" href="{home}"><span class="dot"></span>CodeFilm<span class="sub">AI-written, code-rendered</span></a>
  <nav class="nav">
    <a href="{home}#playable">Play</a>
    <a href="{home}#collection">Films</a>
    <a href="{home}#tools">Tools</a>
    <a href="{home}about.html">About</a>
    <a href="https://game.suipce.com/" rel="noopener">Games &nearr;</a>
  </nav>
</div></header>
"""

FOOT = """<footer class="foot"><div class="wrap">
  <div>
    <div class="brand">CodeFilm <em>AI-written, code-rendered</em></div>
    <p class="lic" style="margin-top:12px">An index of films written as code, and the tools that make them. Every work is credited to its author and linked at source; licences differ per project and are stated on each entry. Copyright stays with the creators. Nothing is re-hosted.</p>
  </div>
  <nav>
    <a href="{home}">Index</a>
    <a href="{home}about.html">About</a>
    <a href="{home}sitemap.xml">Sitemap</a>
    <a href="https://github.com/nilgpt2024" rel="noopener">GitHub</a>
  </nav>
</div></footer>
<script>
document.querySelectorAll('[data-run]').forEach(function(el){{
  var b = el.querySelector('.run');
  if(!b) return;
  b.addEventListener('click', function(){{
    var f = document.createElement('iframe');
    f.src = el.getAttribute('data-run');
    f.loading = 'lazy';
    f.setAttribute('allow', 'fullscreen');
    f.setAttribute('referrerpolicy', 'no-referrer');
    f.title = el.getAttribute('data-title') || 'Playable work';
    el.classList.add('live');
    el.appendChild(f);
  }});
}});
</script>
</body>
</html>
"""

FALLBACK_BODY = ""


def esc(s):
    return html.escape(str(s), quote=True)


def iso_duration(d):
    m = re.fullmatch(r"(\d+):(\d{2})", d or "")
    if not m:
        return None
    return "PT{}M{}S".format(int(m.group(1)), int(m.group(2)))


def path_of(film):
    """Relative path (from site root) of an entry's own page."""
    folder = "films" if film["kind"] == "work" else "tools"
    return "{}/{}.html".format(folder, film["slug"])


def poster(film, idx, cls="poster"):
    c1, c2 = film["accent"]
    badge = '<span class="live-badge">Live · runs in browser</span>' if film.get("play") else ""
    return (
        '<span class="{cls}" style="--c1:{c1};--c2:{c2}">'
        '<span class="tag">{lic}</span>'
        '<span class="num">{idx:02d}</span>'
        '{badge}'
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
        badge=badge,
        cat=esc(film["category"]),
        title=esc(film["title"]),
        creator=esc(film["creator"]),
        dur=esc(film["duration"]),
    )


def card(film, idx):
    chips = "".join('<span class="chip">{}</span>'.format(esc(s)) for s in film["stack"][:4])
    live = '<span class="chip chip-live">Playable</span>' if film.get("play") else ""
    return """<a class="card" href="{href}">
  {poster}
  <span class="meta">
    <span class="cat">{cat} · {year}</span>
    <h3>{title}</h3>
    <span class="by">{creator}</span>
    <span class="chips">{live}{chips}</span>
  </span>
</a>""".format(
        href=path_of(film),
        poster=poster(film, idx),
        cat=esc(film["category"]),
        year=esc(film["year"]),
        title=esc(film["title"]),
        creator=esc(film["creator"]),
        live=live,
        chips=chips,
    )


def player_block(film, idx, detail=False):
    """Live, click-to-run embed of the creator's own hosted build."""
    c1, c2 = film["accent"]
    if film.get("play"):
        url = film["play"]["url"]
        inner = ""
        if detail:
            inner += '<span class="player-title">{}</span>'.format(esc(film["title"]))
        inner += ('<button class="run" type="button"><span class="tri">&#9654;</span>'
                  'Run it</button>')
        if not detail:
            inner += ('<span class="player-note">Runs from the creator\'s own build '
                      '· nothing re-hosted</span>')
        return (
            '<div class="player" data-run="{url}" data-title="{title}" '
            'style="--c1:{c1};--c2:{c2}">{inner}</div>'
        ).format(url=esc(url), title=esc(film["title"]), c1=c1, c2=c2, inner=inner)
    return (
        '<div class="player player-empty" style="--c1:{c1};--c2:{c2}">'
        '<span class="player-empty-t">{title}</span>'
        '<span class="player-note">No web build published — the film exists as a rendered file at source</span>'
        "</div>"
    ).format(c1=c1, c2=c2, title=esc(film["title"]))


def build():
    with open(DATA, encoding="utf-8") as f:
        films = json.load(f)

    works = [f for f in films if f["kind"] == "work"]
    tools = [f for f in films if f["kind"] != "work"]
    playable = [f for f in films if f.get("play")]
    featured = next((f for f in works if f.get("featured")), works[0])
    gallery = [f for f in works if f["slug"] != featured["slug"]]
    creators = sorted({f["creator"] for f in films})

    os.makedirs(os.path.join(ROOT, "films"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "tools"), exist_ok=True)

    # ---------- index ----------
    feat_idx = films.index(featured) + 1
    feature_block = """<a class="feature" href="{href}">
  {poster}
  <div class="feature-body">
    <span class="k">Opening film</span>
    <h3>{title}</h3>
    <p>{lede}</p>
    <span class="go">Read the entry &rarr;</span>
  </div>
</a>""".format(
        href=path_of(featured),
        poster=poster(featured, feat_idx),
        title=esc(featured["title"]),
        lede=esc(featured["blurb"][0][:190]).rsplit(" ", 1)[0] + "…",
    )

    play_tiles = "\n".join(
        """<div class="play-tile">
  <div class="play-head"><span class="t">{title}</span><span class="by">{creator} · {dur}</span></div>
  {pl}
  <a class="play-link" href="{href}">Entry &amp; technical record &rarr;</a>
</div>""".format(
            title=esc(f["title"]),
            creator=esc(f["creator"]),
            dur=esc(f["duration"]),
            pl=player_block(f, films.index(f) + 1),
            href=path_of(f),
        )
        for f in playable
    )

    grid = "\n".join(card(f, films.index(f) + 1) for f in gallery)

    tool_cards = "\n".join(
        """<a class="tool" href="{href}">
  <span class="tool-kind">{kind}</span>
  <h3>{title}</h3>
  <p>{lede}</p>
  <span class="tool-by">{creator} · {lic}</span>
</a>""".format(
            href=path_of(f),
            kind=esc(f["category"]),
            title=esc(f["title"]),
            lede=esc(f["blurb"][0][:180]).rsplit(" ", 1)[0] + "…",
            creator=esc(f["creator"]),
            lic=esc(f["license"]).split(":")[0],
        )
        for f in tools
    )

    jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": BRAND,
            "url": SITE + "/",
            "description": DESC,
            "isPartOf": {"@type": "WebSite", "name": "suipce.com", "url": "https://suipce.com/"},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(films),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i + 1,
                        "name": f["title"],
                        "url": "{}/{}".format(SITE, path_of(f)),
                    }
                    for i, f in enumerate(films)
                ],
            },
        },
        ensure_ascii=False,
    )

    index_html = (
        HEAD.format(
            title="CodeFilm — Films Written as Code by AI, Playable in the Browser",
            desc=DESC,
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
  <h1>Every frame here was <em>computed</em>, not sampled.</h1>
  <p class="lede">A film can now be a repository: geometry, shaders, type and sound written in JavaScript, then rendered one frame at a time in a headless browser and joined by ffmpeg. No video model, no stock footage, no image assets. This hub collects the works worth watching, the toolkits that make them, and — where the creator published a web build — lets you run it without leaving the page.</p>
  <div class="figures">
    <div class="figure"><b>{nworks}</b><span>Films catalogued</span></div>
    <div class="figure"><b>{ntools}</b><span>Toolkits &amp; indexes</span></div>
    <div class="figure"><b>{nplay}</b><span>Playable in browser</span></div>
    <div class="figure"><b>{ncreators}</b><span>Creators</span></div>
  </div>
</div></section>

<section class="sec" id="playable"><div class="wrap">
  <div class="sec-head"><h2>Play it here</h2><p>Not a trailer — the work itself, running</p></div>
  <div class="play-grid">
  {tiles}
  </div>
  <p class="note">These load the creator's own hosted build, so what you see is exactly what they rendered — no re-encoding, no screen capture. Everything else in the collection is a rendered file at source.</p>
</div></section>

<section class="sec" style="padding:34px 0 0"><div class="wrap">
  {feature}
</div></section>

<section class="sec" id="collection"><div class="wrap">
  <div class="sec-head"><h2>The collection</h2><p>{nworks} films · updated as works appear</p></div>
  <div class="grid">
  {grid}
  </div>
</div></section>

<section class="sec" id="tools"><div class="wrap">
  <div class="sec-head"><h2>Tools</h2><p>What the films are made with</p></div>
  <div class="tools">
  {tool_cards}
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
  <p class="note">What separates this from text-to-video is what you get besides the file: a work you can re-render at any resolution, change one constant in, fork, or read to learn how the shot was built. The film is an output; the repository is the work. That is also why some of them can be played above — a film that is a program can be executed.</p>
</div></section>
</main>
""".format(
            nworks="{:02d}".format(len(works)),
            ntools="{:02d}".format(len(tools)),
            nplay="{:02d}".format(len(playable)),
            ncreators="{:02d}".format(len(creators)),
            tiles=play_tiles,
            feature=feature_block,
            grid=grid,
            tool_cards=tool_cards,
        )
        + FOOT.format(home="./")
    )

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)

    # ---------- entry pages ----------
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
            "url": "{}/{}".format(SITE, path_of(film)),
            "description": film["blurb"][0],
            "creator": {"@type": "Person", "name": film["creator"], "url": film["creator_url"]},
            "datePublished": film["year"],
            "genre": film["category"],
            "license": film["repo"],
            "isAccessibleForFree": True,
            "isPartOf": {"@type": "CollectionPage", "name": BRAND, "url": SITE + "/"},
        }
        iso = iso_duration(film["duration"])
        if iso:
            ld["duration"] = iso

        up = "../"
        pager = '<div class="pager">'
        if prev_f:
            pager += '<a href="../{p}"><span>&larr; Previous</span><b>{t}</b></a>'.format(
                p=path_of(prev_f), t=esc(prev_f["title"])
            )
        if next_f:
            pager += '<a class="nxt" href="../{p}"><span>Next &rarr;</span><b>{t}</b></a>'.format(
                p=path_of(next_f), t=esc(next_f["title"])
            )
        pager += "</div>"

        if film.get("play"):
            stage = player_block(film, i + 1, detail=True) + (
                '<p class="cap">Loaded live from the creator\'s own hosted build — '
                'the same files that produced their render. Nothing is re-hosted on this site.</p>'
            )
            cta = "Run it above, then read the code &nearr;"
            cta_href = film["repo"]
            cta_target = '_blank" rel="noopener noreferrer'
        else:
            stage = poster(film, i + 1) + (
                '<p class="cap">Title card generated from this project\'s own colour palette. '
                'Poster stills are published by the source repository, not restaged here.</p>'
            )
            cta = "Watch at source &amp; read the code &nearr;"
            cta_href = film["repo"]
            cta_target = '_blank" rel="noopener noreferrer'

        page = (
            HEAD.format(
                title="{} — {} | CodeFilm".format(film["title"], film["category"]),
                desc=film["blurb"][0][:158],
                canonical="{}/{}".format(SITE, path_of(film)),
                css="../assets/style.css",
                home="../",
                ga=GA_ID,
                jsonld='<script type="application/ld+json">{}</script>'.format(
                    json.dumps(ld, ensure_ascii=False)
                ),
            )
            + """
<main>
<div class="wrap"><div class="crumb"><a href="../">Index</a> / {section} / {cat}</div></div>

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
  {stage}
</div></div>

<section><div class="wrap"><div class="film-body">
  <div class="prose">
    {body}
    <a class="cta" href="{repo}" target="{tgt}">{cta}</a>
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
                section="Films" if film["kind"] == "work" else "Tools",
                cat=esc(film["category"]),
                title=esc(film["title"]),
                creator=esc(film["creator"]),
                dur=esc(film["duration"]),
                year=esc(film["year"]),
                lic=esc(film["license"]),
                stage=stage,
                body=body,
                repo=film["repo"],
                tgt=cta_target,
                cta=cta,
                curl=film["creator_url"],
                specs=specs,
                pager=pager,
            )
            + FOOT.format(home="../")
        )

        with open(os.path.join(ROOT, path_of(film)), "w", encoding="utf-8") as f:
            f.write(page)

    # ---------- about ----------
    about = (
        HEAD.format(
            title="About — CodeFilm",
            desc="What CodeFilm is, why these films are code rather than generated video, how entries are chosen, credited and played, and how to submit or correct one.",
            canonical=SITE + "/about.html",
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
  <p>CodeFilm collects films that were written as programs. The screen is a web page; a headless browser renders it frame by frame; ffmpeg joins the frames and the audio into a file. The creators use three.js, Canvas, SVG, p5.js, WebGL shaders, Remotion or Blender scripts — but in every case the image is computed, not sampled from a diffusion model.</p>

  <p>That distinction is the whole point of this site. A text-to-video model gives you a file. A code-rendered film gives you a file plus a reproducible world: you can re-render it at a different resolution, change one constant and shoot the scene again, read the shader that made the light, or fork it and make a different film. The repository is the work; the MP4 is one of its outputs.</p>

  <p>And because the work is a program, some of it can be executed. Where a creator published a hosted web build, this site runs it in place rather than sending you elsewhere — the entry is the film, not a description of it.</p>

  <h2>What gets listed</h2>
  <p>Entries are chosen on three criteria, in this order. First, the work itself has to be worth watching — this is a cinema index before it is a technical one. Second, the code has to be readable: a repository that ships a treatment, shot list or revision history is worth more here than one that ships only a minified bundle. Third, the licence has to be stated, or its absence has to be stated plainly.</p>

  <p>We do not list prompt screenshots, marketing claims about what a model can do, or videos whose source is unavailable. If a work exists only as a post, it goes under tools and indexes rather than into the collection.</p>

  <h2>Tools, not just films</h2>
  <p>Half of what makes this field move is the machinery: render harnesses, QA scripts that measure duration and frame determinism, style libraries, prompt indexes. Those are catalogued under Tools and given the same treatment as the films — what it does, who made it, what licence it carries.</p>

  <h2>Credit and licensing</h2>
  <p>Every entry names its author and links to the original repository. Copyright stays with the creator; licences differ per project, from MIT to mixed terms where code, documentation and demo films are released under separate conditions. The licence shown on each entry is the one declared by the project, not an interpretation — check it before reusing anything. Playable entries load the creator's own hosted build; nothing is copied, re-encoded or re-hosted here.</p>

  <p>If you are a creator and want an entry corrected, re-credited or removed, open an issue on <a href="https://github.com/nilgpt2024/CodeFilm" style="color:var(--acc)">the repository behind this site</a>. Corrections are handled first; removal requests are handled without argument.</p>

  <h2>Who runs this</h2>
  <p>The same person who runs <a href="https://game.suipce.com/" style="color:var(--acc)">AI Game Hub</a>, a curated collection of AI-generated browser games. Both sites come from the same observation: the interesting thing about machine-made work is not that a machine made it, but whether the result is any good, and whether you can learn from how it was built. This one is the film arm of that idea.</p>
</div></div>
</main>
"""
    )
    with open(os.path.join(ROOT, "about.html"), "w", encoding="utf-8") as f:
        f.write(about)

    # ---------- sitemap + robots ----------
    urls = ['<url><loc>{}/</loc><priority>1.0</priority></url>'.format(SITE)]
    urls.append('<url><loc>{}/about.html</loc><priority>0.6</priority></url>'.format(SITE))
    for film in films:
        urls.append(
            "<url><loc>{}/{}</loc><priority>0.8</priority></url>".format(SITE, path_of(film))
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

    print("built: index, about, {} entries, sitemap, robots".format(len(films)))
    print("works={} tools={} playable={} creators={}".format(
        len(works), len(tools), len(playable), len(creators)))


if __name__ == "__main__":
    build()
