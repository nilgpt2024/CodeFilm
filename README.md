# CodeFilm

An index of films written as code — every frame computed, not generated.

Live site: **https://film.suipce.com**

## What this is

A curated gallery of short films whose source is a program, not a prompt.
Each entry links to the real repository, states the license, the render
pipeline, and what the creator actually claimed it took. Nothing here is
re-hosted; the source project is the work.

## Structure

```
data/films.json   # the catalogue — the only file you edit to add an entry
build.py          # static generator, standard library only
assets/style.css  # site styling
films/*.html      # generated work pages
tools/*.html      # generated tool / index pages
index.html        # generated
sitemap.xml       # generated
robots.txt        # generated
```

## Build

```
python build.py
```

Outputs the whole site in place. No dependencies beyond the Python standard
library.

## Adding a film

Add an object to `data/films.json` with `slug`, `title`, `creator`,
`creator_url`, `repo`, `license`, `year`, `duration`, `kind`, `category`,
`stack`, `blurb`, `specs`, `accent` and `featured`, then run the build.
`kind` is `work` (goes to `/films/`) or `toolkit` / `index` (goes to
`/tools/`). Add `play: {"url": "..."}` only when the creator publishes a
hosted web build; that entry then runs in an iframe on its page and appears
under "Play it here" on the home page.

Entries are only added when the repository is public, the license is stated,
and the render pipeline is described by the creator.

## License

Site code: MIT. Film stills and source code belong to their respective
creators, under the licenses noted on each entry.
