#!/usr/bin/env node
/**
 * Static site generator for CodeFilm (codefilm.suipce.com) — Node port of build.py.
 *
 * Cloudflare Pages' build image has no Python, so this file is the builder that CI
 * can actually run:   node build.mjs
 * Output is byte-identical to build.py (verified file by file, CRLF on Windows
 * and LF on Linux, matching Python's text-mode newline handling).
 *
 * Reads data/films.json and writes index.html, films/<slug>.html for works,
 * tools/<slug>.html for toolkits and indexes, about.html, sitemap.xml and
 * robots.txt into the project root. Standard library only, no dependencies.
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const DATA = path.join(ROOT, "data", "films.json");
const SITE = "https://codefilm.suipce.com";
const BRAND = "CodeFilm";
const GA_ID = "G-01QRSQTR81";
const DESC =
  "A curated hub of films written as code — three.js, Canvas, p5.js and GLSL " +
  "rendered frame by frame — plus the toolkits that make them. Playable entries run in place.";

/* ---------- helpers that mirror the Python originals ---------- */

// html.escape(s, quote=True)
function esc(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#x27;");
}

// json.dumps(obj, ensure_ascii=False) — Python's default separators (", " and ": ")
function pyJson(value) {
  if (value === null || value === undefined) return "null";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "number") return String(value);
  if (typeof value === "string") return JSON.stringify(value);
  if (Array.isArray(value)) return "[" + value.map(pyJson).join(", ") + "]";
  const parts = Object.keys(value).map((k) => JSON.stringify(k) + ": " + pyJson(value[k]));
  return "{" + parts.join(", ") + "}";
}

// "{:02d}"
const pad2 = (n) => String(n).padStart(2, "0");

// str.rsplit(" ", 1)[0] + "…"
function truncate(escaped, n) {
  const head = escaped.slice(0, n);
  const cut = head.lastIndexOf(" ");
  return (cut >= 0 ? head.slice(0, cut) : head) + "…";
}

// duration "1:10" -> "PT1M10S"
function isoDuration(d) {
  const m = /^(\d+):(\d{2})$/.exec(d || "");
  return m ? `PT${parseInt(m[1], 10)}M${parseInt(m[2], 10)}S` : null;
}

// str.format-style filling: every occurrence of {key} is replaced, like Python's format()
function fmt(template, vars) {
  let out = template;
  for (const [k, v] of Object.entries(vars)) out = out.split("{" + k + "}").join(v);
  return out;
}

function writeOut(rel, text) {
  const file = path.join(ROOT, rel);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text.replace(/\n/g, os.EOL), "utf8");
}

/* ---------- templates ---------- */

const HEAD = `<!DOCTYPE html>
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
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','{ga}');</script>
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
`;

const FOOT = `<footer class="foot"><div class="wrap">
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
document.querySelectorAll('[data-run]').forEach(function(el){
  var b = el.querySelector('.run');
  if(!b) return;
  b.addEventListener('click', function(){
    var f = document.createElement('iframe');
    f.src = el.getAttribute('data-run');
    f.loading = 'lazy';
    f.setAttribute('allow', 'fullscreen');
    f.setAttribute('referrerpolicy', 'no-referrer');
    f.title = el.getAttribute('data-title') || 'Playable work';
    el.classList.add('live');
    el.appendChild(f);
  });
});
</script>
</body>
</html>
`;

/* ---------- entry building blocks ---------- */

const pathOf = (film) => `${film.kind === "work" ? "films" : "tools"}/${film.slug}.html`;

function poster(film, idx, cls = "poster") {
  const [c1, c2] = film.accent;
  const badge = film.play ? '<span class="live-badge">Live · runs in browser</span>' : "";
  return (
    `<span class="${cls}" style="--c1:${c1};--c2:${c2}">` +
    `<span class="tag">${esc(film.license).split(":")[0]}</span>` +
    `<span class="num">${pad2(idx)}</span>` +
    badge +
    `<span class="cardface"><span class="k">${esc(film.category)}</span>` +
    `<span class="t">${esc(film.title)}</span></span>` +
    `<span class="rule">${esc(film.creator)}</span>` +
    `<span class="clock">${esc(film.duration)}</span>` +
    "</span>"
  );
}

function card(film, idx) {
  const chips = film.stack.slice(0, 4).map((s) => `<span class="chip">${esc(s)}</span>`).join("");
  const live = film.play ? '<span class="chip chip-live">Playable</span>' : "";
  return `<a class="card" href="${pathOf(film)}">
  ${poster(film, idx)}
  <span class="meta">
    <span class="cat">${esc(film.category)} · ${esc(film.year)}</span>
    <h3>${esc(film.title)}</h3>
    <span class="by">${esc(film.creator)}</span>
    <span class="chips">${live}${chips}</span>
  </span>
</a>`;
}

function playerBlock(film, idx, detail = false) {
  const [c1, c2] = film.accent;
  if (film.play) {
    const url = film.play.url;
    let inner = "";
    if (detail) inner += `<span class="player-title">${esc(film.title)}</span>`;
    inner += '<button class="run" type="button"><span class="tri">&#9654;</span>Run it</button>';
    if (!detail) {
      inner += '<span class="player-note">Runs from the creator\'s own build · nothing re-hosted</span>';
    }
    return `<div class="player" data-run="${esc(url)}" data-title="${esc(film.title)}" style="--c1:${c1};--c2:${c2}">${inner}</div>`;
  }
  return (
    `<div class="player player-empty" style="--c1:${c1};--c2:${c2}">` +
    `<span class="player-empty-t">${esc(film.title)}</span>` +
    '<span class="player-note">No web build published — the film exists as a rendered file at source</span>' +
    "</div>"
  );
}

/* ---------- build ---------- */

function build() {
  const films = JSON.parse(fs.readFileSync(DATA, "utf8"));

  const works = films.filter((f) => f.kind === "work");
  const tools = films.filter((f) => f.kind !== "work");
  const playable = films.filter((f) => f.play);
  const featured = works.find((f) => f.featured) || works[0];
  const gallery = works.filter((f) => f.slug !== featured.slug);
  const creators = [...new Set(films.map((f) => f.creator))].sort();

  fs.mkdirSync(path.join(ROOT, "films"), { recursive: true });
  fs.mkdirSync(path.join(ROOT, "tools"), { recursive: true });

  // ---------- index ----------
  const featIdx = films.indexOf(featured) + 1;
  const featureBlock = `<a class="feature" href="${pathOf(featured)}">
  ${poster(featured, featIdx)}
  <div class="feature-body">
    <span class="k">Opening film</span>
    <h3>${esc(featured.title)}</h3>
    <p>${truncate(esc(featured.blurb[0]), 190)}</p>
    <span class="go">Read the entry &rarr;</span>
  </div>
</a>`;

  const playTiles = playable
    .map(
      (f) => `<div class="play-tile">
  <div class="play-head"><span class="t">${esc(f.title)}</span><span class="by">${esc(f.creator)} · ${esc(f.duration)}</span></div>
  ${playerBlock(f, films.indexOf(f) + 1)}
  <a class="play-link" href="${pathOf(f)}">Entry &amp; technical record &rarr;</a>
</div>`
    )
    .join("\n");

  const grid = gallery.map((f) => card(f, films.indexOf(f) + 1)).join("\n");

  const toolCards = tools
    .map(
      (f) => `<a class="tool" href="${pathOf(f)}">
  <span class="tool-kind">${esc(f.category)}</span>
  <h3>${esc(f.title)}</h3>
  <p>${truncate(esc(f.blurb[0]), 180)}</p>
  <span class="tool-by">${esc(f.creator)} · ${esc(f.license).split(":")[0]}</span>
</a>`
    )
    .join("\n");

  const jsonld = pyJson({
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    name: BRAND,
    url: SITE + "/",
    description: DESC,
    isPartOf: { "@type": "WebSite", name: "suipce.com", url: "https://suipce.com/" },
    mainEntity: {
      "@type": "ItemList",
      numberOfItems: films.length,
      itemListElement: films.map((f, i) => ({
        "@type": "ListItem",
        position: i + 1,
        name: f.title,
        url: `${SITE}/${pathOf(f)}`,
      })),
    },
  });

  const indexHtml =
    fmt(HEAD, {
      title: "CodeFilm — Films Written as Code by AI, Playable in the Browser",
      desc: DESC,
      canonical: SITE + "/",
      css: "./assets/style.css",
      home: "./",
      ga: GA_ID,
      jsonld: `<script type="application/ld+json">${jsonld}</script>`,
    }) +
    `
<main>
<section class="hero"><div class="wrap">
  <p class="eyebrow">An index of films written as code</p>
  <h1>Every frame here was <em>computed</em>, not sampled.</h1>
  <p class="lede">A film can now be a repository: geometry, shaders, type and sound written in JavaScript, then rendered one frame at a time in a headless browser and joined by ffmpeg. No video model, no stock footage, no image assets. This hub collects the works worth watching, the toolkits that make them, and — where the creator published a web build — lets you run it without leaving the page.</p>
  <div class="figures">
    <div class="figure"><b>${pad2(works.length)}</b><span>Films catalogued</span></div>
    <div class="figure"><b>${pad2(tools.length)}</b><span>Toolkits &amp; indexes</span></div>
    <div class="figure"><b>${pad2(playable.length)}</b><span>Playable in browser</span></div>
    <div class="figure"><b>${pad2(creators.length)}</b><span>Creators</span></div>
  </div>
</div></section>

<section class="sec" id="playable"><div class="wrap">
  <div class="sec-head"><h2>Play it here</h2><p>Not a trailer — the work itself, running</p></div>
  <div class="play-grid">
  ${playTiles}
  </div>
  <p class="note">These load the creator's own hosted build, so what you see is exactly what they rendered — no re-encoding, no screen capture. Everything else in the collection is a rendered file at source.</p>
</div></section>

<section class="sec" style="padding:34px 0 0"><div class="wrap">
  ${featureBlock}
</div></section>

<section class="sec" id="collection"><div class="wrap">
  <div class="sec-head"><h2>The collection</h2><p>${pad2(works.length)} films · updated as works appear</p></div>
  <div class="grid">
  ${grid}
  </div>
</div></section>

<section class="sec" id="tools"><div class="wrap">
  <div class="sec-head"><h2>Tools</h2><p>What the films are made with</p></div>
  <div class="tools">
  ${toolCards}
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
` +
    FOOT.replaceAll("{home}", "./");

  writeOut("index.html", indexHtml);

  // ---------- entry pages ----------
  films.forEach((film, i) => {
    const prevF = i > 0 ? films[i - 1] : null;
    const nextF = i < films.length - 1 ? films[i + 1] : null;

    const body = film.blurb.map((p) => `<p>${esc(p)}</p>`).join("\n");
    const specs = Object.entries(film.specs)
      .map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`)
      .join("");

    const ld = {
      "@context": "https://schema.org",
      "@type": "CreativeWork",
      name: film.title,
      url: `${SITE}/${pathOf(film)}`,
      description: film.blurb[0],
      creator: { "@type": "Person", name: film.creator, url: film.creator_url },
      datePublished: film.year,
      genre: film.category,
      license: film.repo,
      isAccessibleForFree: true,
      isPartOf: { "@type": "CollectionPage", name: BRAND, url: SITE + "/" },
    };
    const iso = isoDuration(film.duration);
    if (iso) ld.duration = iso;

    let pager = '<div class="pager">';
    if (prevF) {
      pager += `<a href="../${pathOf(prevF)}"><span>&larr; Previous</span><b>${esc(prevF.title)}</b></a>`;
    }
    if (nextF) {
      pager += `<a class="nxt" href="../${pathOf(nextF)}"><span>Next &rarr;</span><b>${esc(nextF.title)}</b></a>`;
    }
    pager += "</div>";

    let stage;
    let cta;
    if (film.play) {
      stage =
        playerBlock(film, i + 1, true) +
        '<p class="cap">Loaded live from the creator\'s own hosted build — ' +
        "the same files that produced their render. Nothing is re-hosted on this site.</p>";
      cta = "Run it above, then read the code &nearr;";
    } else {
      stage =
        poster(film, i + 1) +
        '<p class="cap">Title card generated from this project\'s own colour palette. ' +
        "Poster stills are published by the source repository, not restaged here.</p>";
      cta = "Watch at source &amp; read the code &nearr;";
    }

    const head = fmt(HEAD, {
      title: `${film.title} — ${film.category} | CodeFilm`,
      desc: film.blurb[0].slice(0, 158),
      canonical: `${SITE}/${pathOf(film)}`,
      css: "../assets/style.css",
      home: "../",
      ga: GA_ID,
      jsonld: `<script type="application/ld+json">${pyJson(ld)}</script>`,
    });

    const page =
      head +
      `
<main>
<div class="wrap"><div class="crumb"><a href="../">Index</a> / ${film.kind === "work" ? "Films" : "Tools"} / ${esc(film.category)}</div></div>

<section class="film-head"><div class="wrap">
  <p class="eyebrow">${esc(film.category)}</p>
  <h1>${esc(film.title)}</h1>
  <div class="film-meta">
    <span>By <b>${esc(film.creator)}</b></span>
    <span><b>${esc(film.duration)}</b></span>
    <span><b>${esc(film.year)}</b></span>
    <span>Licence <b>${esc(film.license)}</b></span>
  </div>
</div></section>

<div class="wrap"><div class="film-stage">
  ${stage}
</div></div>

<section><div class="wrap"><div class="film-body">
  <div class="prose">
    ${body}
    <a class="cta" href="${film.repo}" target="_blank" rel="noopener noreferrer">${cta}</a>
  </div>
  <aside class="side">
    <h4>Technical record</h4>
    <dl class="spec">${specs}</dl>
    <h4 style="margin-top:26px">Source</h4>
    <div class="spec">
      <div><dt>Repository</dt><dd><a href="${film.repo}" target="_blank" rel="noopener noreferrer" style="color:var(--acc)">GitHub &nearr;</a></dd></div>
      <div><dt>Author</dt><dd><a href="${film.creator_url}" target="_blank" rel="noopener noreferrer">Profile &nearr;</a></dd></div>
    </div>
  </aside>
</div>

${pager}
</div></section>
</main>
` +
      FOOT.replaceAll("{home}", "../");

    writeOut(pathOf(film), page);
  });

  // ---------- about ----------
  const about =
    fmt(HEAD, {
      title: "About — CodeFilm",
      desc: "What CodeFilm is, why these films are code rather than generated video, how entries are chosen, credited and played, and how to submit or correct one.",
      canonical: SITE + "/about.html",
      css: "./assets/style.css",
      home: "./",
      ga: GA_ID,
      jsonld: "",
    }) +
    `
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
`;
  writeOut("about.html", about);

  // ---------- sitemap + robots ----------
  const urls = [`<url><loc>${SITE}/</loc><priority>1.0</priority></url>`];
  urls.push(`<url><loc>${SITE}/about.html</loc><priority>0.6</priority></url>`);
  for (const film of films) {
    urls.push(`<url><loc>${SITE}/${pathOf(film)}</loc><priority>0.8</priority></url>`);
  }
  const sitemap =
    '<?xml version="1.0" encoding="UTF-8"?>\n' +
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    urls.join("\n") +
    "\n</urlset>\n";
  writeOut("sitemap.xml", sitemap);

  writeOut("robots.txt", `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`);

  console.log(`built: index, about, ${films.length} entries, sitemap, robots`);
  console.log(
    `works=${works.length} tools=${tools.length} playable=${playable.length} creators=${creators.length}`
  );
}

build();
