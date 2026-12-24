#!/usr/bin/env python3
"""Regenerate the podcast pages from podcast/episodes.json.

    python3 scripts/build-podcast.py

Writes podcast/index.html (episodes hub) and podcast/<slug>/index.html (one page
per episode), and refreshes the podcast block in sitemap.xml. Normally run by
scripts/sync-podcast.py, which also pulls new episodes from the RSS feed.
Standard library only.
"""
import hashlib
import html
import json
import pathlib
import re
from datetime import datetime, timezone
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parent.parent


def asset_version(path):
    """Fingerprint of a booking file, so pages always load its latest copy
    (the same tag booking/scripts/stamp-assets.py writes; that script is in the private booking repo checked out at booking/)."""
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:8]
SITE = "https://averywhitted.com"
DATA = json.loads((ROOT / "podcast" / "episodes.json").read_text(encoding="utf-8"))
SHOW = DATA["show"]
EPS = sorted(DATA["episodes"], key=lambda ep: ep["published"])  # oldest -> newest
BOOK = "/book/"  # opens the booking pop-up (falls back to the /book/ page)
SHOW_URL = f"{SITE}/podcast/"
HOST = {"@type": "Person", "name": "Avery Whitted", "url": f"{SITE}/"}
COVER_ALT = "90% of the Job podcast cover art: Surviving Auditions as a Working Actor, hosted by Avery Whitted"

esc = lambda s: html.escape(str(s), quote=True)


def ld(obj):
    body = json.dumps(obj, indent=2, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{body}\n</script>'


def when(ep):
    dt = datetime.fromisoformat(ep["published"].replace("Z", "+00:00")).astimezone(timezone.utc)  # same day Apple's embed shows
    return f"{dt:%b} {dt.day}, {dt.year}"


def mins(ep):
    return f"{round(ep['duration_seconds'] / 60)} min"


def iso_duration(ep):
    m, s = divmod(ep["duration_seconds"], 60)
    return f"PT{m}M{s}S"


def num(ep):
    return f"{ep['number']:02d}"


def code(ep):
    return f"S{ep['season']} E{ep['number']}" if ep.get("season") else f"E{ep['number']}"


def label(ep):
    return f"Season {ep['season']} &middot; Episode {ep['number']}" if ep.get("season") else f"Episode {ep['number']}"


def tile(ep):
    season = f'<span class="num-season">S{ep["season"]}</span>' if ep.get("season") else ""
    return f"{season}<span>{num(ep)}</span>"


def path(ep):
    return f"/podcast/{ep['slug']}/"


def guest(ep):
    return ep.get("guest", "")


def meta_description(ep):
    if ep.get("meta_description"):
        return ep["meta_description"]
    text = ep["summary"]
    if len(text) > 130:
        text = text[:130].rsplit(" ", 1)[0].rstrip(",;:.") + "..."
    return f"{text} {SHOW['title']}, hosted by Avery Whitted."


def apple_page(ep):
    return f"https://podcasts.apple.com/us/podcast/{ep['apple_episode_slug']}/id{SHOW['apple_show_id']}?i={ep['apple_episode_id']}"


def apple_embed(ep):
    return (
        f"https://embed.podcasts.apple.com/us/podcast/{ep['apple_episode_slug']}/id{SHOW['apple_show_id']}"
        f"?i={ep['apple_episode_id']}&itscg=30200&itsct=podcast_box_player&ls=1&mttnsubad={ep['apple_episode_id']}&theme=auto"
    )


APPLE_SHOW = f"https://podcasts.apple.com/us/podcast/{SHOW['apple_show_slug']}/id{SHOW['apple_show_id']}"


SPOTIFY_SHOW = f"https://open.spotify.com/show/{SHOW['spotify_show_id']}"
YOUTUBE_CHANNEL = f"https://www.youtube.com/channel/{SHOW['youtube_channel_id']}"


def spotify_page(ep):
    return f"https://open.spotify.com/episode/{ep['spotify_episode_id']}"


def youtube_watch(ep):
    return f"https://www.youtube.com/watch?v={ep['youtube_id']}"


def listen_links(ep):
    """This episode on each app, as (name, url)."""
    links = []
    if ep.get("spotify_episode_id"):
        links.append(("Spotify", spotify_page(ep)))
    links.append(("Apple Podcasts", apple_page(ep)))
    if ep.get("youtube_id"):
        links.append(("YouTube", youtube_watch(ep)))
    return links


def link_row(links):
    return "".join(f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{name}</a>' for name, url in links)


def player_panel(ep):
    """Spotify's video player, so plays here can count in Spotify for Creators (plays in Apple's web
    player never reach Apple Podcasts Connect). Apple's player stands in until the Spotify id is known."""
    if ep.get("spotify_episode_id"):
        slot, frame = "video-slot", f"""<iframe
                  title="Play: {esc(ep['title'])}"
                  src="https://open.spotify.com/embed/episode/{esc(ep['spotify_episode_id'])}/video"
                  loading="lazy"
                  allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"
                  allowfullscreen
                ></iframe>"""
    else:
        slot, frame = "player-slot", f"""<iframe
                  title="Play: {esc(ep['title'])}"
                  src="{esc(apple_embed(ep))}"
                  loading="lazy"
                  sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation"
                  allow="autoplay *; encrypted-media *; clipboard-write"
                ></iframe>"""
    return f"""            <section class="panel player" aria-label="Episode player">
              <div class="{slot}">
                {frame}
              </div>
              <p class="listen-on"><span class="label">Listen and watch on</span>{link_row(listen_links(ep))}</p>
            </section>
"""


def sort_control(target, small=False):
    """Newest/oldest toggle, wired up by podcast.js. Hidden until JS is available."""
    cls = "sort sort-sm" if small else "sort"
    heading = "" if small else '<span class="sort-label">Sort by date</span>'
    return (
        f'<div class="{cls}" role="group" aria-label="Sort episodes by date" data-sort-for="{target}">{heading}'
        f'<button type="button" class="sort-btn" data-order="newest" aria-pressed="true">Newest</button>'
        f'<button type="button" class="sort-btn" data-order="oldest" aria-pressed="false">Oldest</button></div>'
    )


def share_image(ep=None):
    """(url, width, height, alt) for link previews: the video's thumbnail, or the show's own card."""
    if ep and ep.get("youtube_id"):
        return f"https://i.ytimg.com/vi/{ep['youtube_id']}/maxresdefault.jpg", 1280, 720, f"{SHOW['title']}: {ep['title']}"
    return f"{SITE}/podcast/img/share.jpg?v={asset_version('podcast/img/share.jpg')}", 1200, 630, COVER_ALT


def head(title, description, canonical, jsonld, og_type="website", ep=None, hub=False):
    image, image_w, image_h, image_alt = share_image(ep)
    fonts = "family=Inter:wght@400;500;600;700;800;900&family=" + (
        "Montserrat:wght@400;600;700;800&family=Courier+Prime:ital,wght@1,700" if hub else "JetBrains+Mono:wght@400;500;700"
    )
    extra_css = f'\n    <link rel="stylesheet" href="/podcast/hub.css?v={asset_version("podcast/hub.css")}" />' if hub else ""
    script = "podcast/hub.js" if hub else "podcast/podcast.js"
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}" />
    <meta name="author" content="Avery Whitted" />
    <meta name="robots" content="index, follow" />
    <link rel="canonical" href="{canonical}" />
    <meta name="theme-color" content="#f6f7f9" />

    <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
    <link rel="icon" href="/favicon.ico" sizes="48x48" />
    <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
    <link rel="alternate" type="application/rss+xml" title="{esc(SHOW['title'])}" href="{esc(SHOW['rss'])}" />

    <meta property="og:title" content="{esc(title)}" />
    <meta property="og:description" content="{esc(description)}" />
    <meta property="og:image" content="{esc(image)}" />
    <meta property="og:image:width" content="{image_w}" />
    <meta property="og:image:height" content="{image_h}" />
    <meta property="og:image:alt" content="{esc(image_alt)}" />
    <meta property="og:url" content="{canonical}" />
    <meta property="og:type" content="{og_type}" />
    <meta property="og:site_name" content="Avery Whitted" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{esc(title)}" />
    <meta name="twitter:description" content="{esc(description)}" />
    <meta name="twitter:image" content="{esc(image)}" />

    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?{fonts}&display=swap"
      rel="stylesheet"
    />
    <link rel="stylesheet" href="/podcast/podcast.css?v={asset_version("podcast/podcast.css")}" />{extra_css}
    <link rel="stylesheet" href="/book/booking.css?v={asset_version("book/booking.css")}" />
    <script>document.documentElement.classList.add("js");</script>
    <script src="/{script}?v={asset_version(script)}" defer></script>
    <script src="/book/booking.js?v={asset_version("book/booking.js")}" defer></script>
    {jsonld}
  </head>
"""


def header(hub_current):
    cur = ' aria-current="page"' if hub_current else ""
    return f"""      <header>
        <div class="brand">
          <a href="/">
            <span class="brand-name">Avery Whitted</span>
            <span class="brand-sub">Acting Workshops + Private Coaching</span>
          </a>
        </div>
        <nav aria-label="Site">
          <a class="pill" href="/">Home</a>
          <a class="pill is-active" href="/podcast/"{cur}>Podcast</a>
          <a class="pill pill-cta" href="{BOOK}">Book a Session</a>
        </nav>
      </header>
"""


FOOTER = """      <footer class="footer">
        <div>&copy; <span id="year"></span> Avery Whitted &middot; <a class="footer-link" href="/">Home</a> &middot; <a class="footer-link" href="/policies.html">Policies</a></div>
        <div>
          <a class="social-icon" href="https://www.broadwayworld.com/people/Avery-Whitted/" target="_blank" rel="noreferrer" aria-label="BroadwayWorld (BW)">
            <svg width="22" height="22" viewBox="0 0 48 48" fill="none" aria-hidden="true">
              <rect x="3.5" y="3.5" width="41" height="41" rx="20.5" stroke="currentColor" stroke-width="2" />
              <text x="24" y="28" text-anchor="middle" font-family="Source Sans 3, Arial, sans-serif" font-size="13" font-weight="700" fill="currentColor">BW</text>
            </svg>
          </a>
          <a class="social-icon" href="https://www.imdb.com/name/nm10031930/" target="_blank" rel="noreferrer" aria-label="IMDb">
            <svg width="24" height="24" viewBox="0 0 64 40" fill="none" aria-hidden="true">
              <rect x="2.5" y="2.5" width="59" height="35" rx="8" stroke="currentColor" stroke-width="3" />
              <text x="32" y="26" text-anchor="middle" font-family="Source Sans 3, Arial, sans-serif" font-size="15" font-weight="700" letter-spacing=".06em" fill="currentColor">IMDb</text>
            </svg>
          </a>
          <a class="social-icon" href="https://www.instagram.com/avery_whitted" target="_blank" rel="noreferrer" aria-label="Instagram">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <rect x="2.5" y="2.5" width="19" height="19" rx="5.5" stroke="currentColor" stroke-width="1.8" />
              <circle cx="12" cy="12" r="4.5" stroke="currentColor" stroke-width="1.8" />
              <circle cx="17.6" cy="6.4" r="1.2" fill="currentColor" />
            </svg>
          </a>
        </div>
      </footer>
"""


def page(head_html, header_html, main_html, hub=False):
    """The hub runs edge to edge; episode pages sit in the site's centered column."""
    body, wrap = ('<body class="hub">', "hub-wrap") if hub else ("<body>", "wrap")
    return f"""{head_html}
  {body}
    <div class="{wrap}">
{header_html}
      <main>
{main_html}
      </main>

{FOOTER}    </div>
    <script>
      document.getElementById("year").textContent = new Date().getFullYear();
    </script>
  </body>
</html>
"""


def breadcrumbs(*crumbs):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": item}
            for i, (name, item) in enumerate(crumbs, 1)
        ],
    }


FOLLOW = [
    ("Spotify", SPOTIFY_SHOW, "M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"),
    ("Apple Podcasts", APPLE_SHOW, "M5.34 0A5.328 5.328 0 000 5.34v13.32A5.328 5.328 0 005.34 24h13.32A5.328 5.328 0 0024 18.66V5.34A5.328 5.328 0 0018.66 0zm6.525 2.568c2.336 0 4.448.902 6.056 2.587 1.224 1.272 1.912 2.619 2.264 4.392.12.59.12 2.2.007 2.864a8.506 8.506 0 01-3.24 5.296c-.608.46-2.096 1.261-2.336 1.261-.088 0-.096-.091-.056-.46.072-.592.144-.715.48-.856.536-.224 1.448-.874 2.008-1.435a7.644 7.644 0 002.008-3.536c.208-.824.184-2.656-.048-3.504-.728-2.696-2.928-4.792-5.624-5.352-.784-.16-2.208-.16-3 0-2.728.56-4.984 2.76-5.672 5.528-.184.752-.184 2.584 0 3.336.456 1.832 1.64 3.512 3.192 4.512.304.2.672.408.824.472.336.144.408.264.472.856.04.36.03.464-.056.464-.056 0-.464-.176-.896-.384l-.04-.03c-2.472-1.216-4.056-3.274-4.632-6.012-.144-.706-.168-2.392-.03-3.04.36-1.74 1.048-3.1 2.192-4.304 1.648-1.737 3.768-2.656 6.128-2.656zm.134 2.81c.409.004.803.04 1.106.106 2.784.62 4.76 3.408 4.376 6.174-.152 1.114-.536 2.03-1.216 2.88-.336.43-1.152 1.15-1.296 1.15-.023 0-.048-.272-.048-.603v-.605l.416-.496c1.568-1.878 1.456-4.502-.256-6.224-.664-.67-1.432-1.064-2.424-1.246-.64-.118-.776-.118-1.448-.008-1.02.167-1.81.562-2.512 1.256-1.72 1.704-1.832 4.342-.264 6.222l.413.496v.608c0 .336-.027.608-.06.608-.03 0-.264-.16-.512-.36l-.034-.011c-.832-.664-1.568-1.842-1.872-2.997-.184-.698-.184-2.024.008-2.72.504-1.878 1.888-3.335 3.808-4.019.41-.145 1.133-.22 1.814-.211zm-.13 2.99c.31 0 .62.06.844.178.488.253.888.745 1.04 1.259.464 1.578-1.208 2.96-2.72 2.254h-.015c-.712-.331-1.096-.956-1.104-1.77 0-.733.408-1.371 1.112-1.745.224-.117.534-.176.844-.176zm-.011 4.728c.988-.004 1.706.349 1.97.97.198.464.124 1.932-.218 4.302-.232 1.656-.36 2.074-.68 2.356-.44.39-1.064.498-1.656.288h-.003c-.716-.257-.87-.605-1.164-2.644-.341-2.37-.416-3.838-.218-4.302.262-.616.974-.966 1.97-.97z"),
    ("YouTube", YOUTUBE_CHANNEL, "M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"),
]
PLAY = '<path d="M4.5 2.5v11l9-5.5z" fill="currentColor" />'
FULL_LENGTH = 600  # seconds; anything shorter is an update or trailer, not an episode with a guest
SHOWN_ON_PHONES = 4  # the rest sit behind "Show all"


def versioned(rel):
    return f"/{rel}?v={asset_version(rel)}"


def has(rel):
    return (ROOT / rel).exists()


def photo(ep):
    rel = f"podcast/guests/{ep['slug']}.webp"
    return versioned(rel) if has(rel) else ""


def thumbnail(ep, lazy=True):
    """The episode's YouTube thumbnail, or a card drawn to match when it isn't on YouTube."""
    rel = f"podcast/thumbs/{ep['slug']}.webp"
    attrs = 'width="1280" height="720" decoding="async"' + (' loading="lazy"' if lazy else "")
    if has(rel):
        return f'<img src="{versioned(rel)}" alt="" {attrs} />'
    faces = ""
    if photo(ep):
        faces = (
            f'<img class="solo" src="{photo(ep)}" alt="" loading="lazy" decoding="async" />'
            f'<img class="duo" src="{versioned("podcast/img/host-thumb.webp")}" alt="" loading="lazy" decoding="async" />'
            '<span class="dv"></span>'
        )
    line = f"Episode {ep['number']}" + (f" - {esc(guest(ep))}" if guest(ep) else "")
    return (
        f'{faces}<span class="hz lg" aria-hidden="true">90%<br />of the<br />job</span>'
        f'<span class="au" aria-hidden="true"><span class="cour">{line}</span><span class="hz">{esc(ep["headline"])}</span></span>'
    )


def day(ep):
    return when(ep).rsplit(",", 1)[0]


def episode_card(ep, position, latest):
    """position counts the listed episodes; the latest one has its own spot above, so search is the only way to it here."""
    if ep.get("hook"):
        lead, sub = esc(ep["hook"]), f"<b>{esc(guest(ep))}</b>: {esc(ep['headline'])}" if guest(ep) else esc(ep["headline"])
    else:
        lead, sub = esc(ep["headline"]), f"with <b>{esc(guest(ep))}</b>" if guest(ep) else ""
    cls = "is-latest" if ep is latest else "late" if position >= SHOWN_ON_PHONES else ""
    words = " ".join([guest(ep), ep["headline"], ep.get("hook", ""), ep.get("guest_credit", ""), ep["summary"]]).lower()
    sub_line = f'<span class="nm">{sub}</span>' if sub else ""
    return f"""          <li class="{cls}" data-date="{esc(ep['published'])}" data-words="{esc(words)}">
            <a class="ep" href="{path(ep)}">
              <span class="th">{thumbnail(ep)}</span>
              <span class="tx"><span class="hk">{lead}</span>{sub_line}<span class="mt">{label(ep) if ep.get("season", 1) > 1 else f"Episode {ep['number']}"} &middot; {day(ep)} &middot; {mins(ep)}</span></span>
            </a>
          </li>"""


def hub_page():
    full = [ep for ep in EPS if ep["duration_seconds"] >= FULL_LENGTH]
    latest = full[-1]
    listed = [ep for ep in reversed(full) if ep is not latest]
    seasons = {ep.get("season") for ep in full}

    # Hero line: the next season's start date, until its first episode is out.
    upcoming = SHOW.get("next_season")
    if upcoming and max(ep.get("season", 1) for ep in full) < upcoming["number"]:
        season_line = f"Season {upcoming['number']} starts {upcoming['starts']}"
    else:
        season_line = f"Season {latest.get('season', 1)}"

    follow = "".join(
        f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer" aria-label="Follow on {name}">'
        f'<svg width="32" height="32" viewBox="0 0 24 24" aria-hidden="true"><path d="{d}" fill="currentColor" /></svg></a>'
        for name, url, d in FOLLOW
    )
    laurel = versioned("podcast/img/laurel.svg")

    if latest.get("spotify_episode_id"):
        play_url, play_data = spotify_page(latest), f' id="play-latest" data-episode="{esc(latest["spotify_episode_id"])}"'
    else:
        play_url, play_data = path(latest), ""

    cards = [episode_card(latest, 0, latest)] + [episode_card(ep, i, latest) for i, ep in enumerate(listed)]
    newest = EPS[-1]
    if newest is not latest:  # a short update posted since the last full episode
        cards.append(f"""          <li class="late upd-item">
            <a class="upd" href="{path(newest)}"><span class="hz">{esc(newest.get("hook") or newest["headline"])}</span><b>Hear the {round(newest["duration_seconds"] / 60) or 1}-minute update</b></a>
          </li>""")
    if len(seasons) == 1 and listed:
        count = f"The rest of Season {latest.get('season', 1)}, {day(listed[-1])} to {when(listed[0])}"
    else:
        count = f"{len(listed)} more episodes"

    wall = [ep for ep in full if guest(ep) and photo(ep)]
    wall_seasons = {ep.get("season", 1) for ep in wall}
    wall_title = f"Season {wall_seasons.pop()} guests" if len(wall_seasons) == 1 else "Guests"
    guests = "\n".join(
        f"""          <li><a href="{path(ep)}"><img src="{photo(ep)}" alt="" loading="lazy" decoding="async" style="object-position: {esc(ep.get("photo_position", "50% 10%"))}" /><b>{esc(guest(ep))}</b><span>{esc(ep.get("guest_credit", ""))}</span></a></li>"""
        for ep in wall
    )

    mail = lambda subject: f"mailto:{SHOW['email']}?subject={quote(subject)}"
    kit = "podcast/90-of-the-job-media-kit.pdf"
    kit_button = "" if not has(kit) else f"""
              <a class="btn" href="{versioned(kit)}" target="_blank" rel="noopener"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><path d="M8 2v9M4 7l4 4 4-4M2 14h12" /></svg>Media kit (PDF)</a>"""

    main = f"""        <section class="hero" id="top" aria-labelledby="show-title">
          <div class="in hrow">
            <div>
              <p class="eye">{season_line}</p>
              <h1 class="hz ttl" id="show-title">90% of<br />the job</h1>
              <p class="cour hook">Working actors tell us about their worst audition ever, and whether they learned anything from it.</p>
              <div class="acts">
                <a class="btn dark" href="#latest" data-play><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">{PLAY}</svg>Watch the latest episode</a>
                <a class="btn" href="#sponsor">Sponsor the show</a>
              </div>
              <div class="fol"><p class="eye">Follow on</p><div class="fi">{follow}</div></div>
            </div>
            <div>
              <img class="cover" src="{versioned("podcast/cover.webp")}" width="600" height="600" alt="{esc(COVER_ALT)}" decoding="async" />
              <div class="award">
                <img src="{laurel}" width="25" height="52" alt="" />
                <div><p class="hz aw1">Spotify Wrapped 2026</p><p class="hz aw2">Breakout Show<br />Longform Fave<br />Highly Recommended</p></div>
                <img class="flip" src="{laurel}" width="25" height="52" alt="" />
              </div>
            </div>
          </div>
        </section>

        <section class="sec" id="latest" aria-labelledby="latest-title">
          <div class="in lat">
            <div class="vid">
              <a href="{esc(play_url)}"{play_data} aria-label="Play {esc(latest['title'])}, {mins(latest)}">
                {thumbnail(latest, lazy=False)}
                <span class="play"><svg width="34" height="34" viewBox="0 0 16 16" aria-hidden="true">{PLAY}</svg></span>
              </a>
            </div>
            <div>
              <p class="eye soft">Latest full episode, {mins(latest)}</p>
              <h2 class="hz lat-title" id="latest-title"><a href="{path(latest)}">{esc(latest['headline'])}</a></h2>
              {f'<p class="cour lat-guest">with {esc(guest(latest))}</p>' if guest(latest) else ""}
              <p class="lat-text">{esc(latest.get('blurb') or latest['summary'])}</p>
              <p class="soft lat-on">Listen and watch on</p>
              <div class="apps">{link_row(listen_links(latest))}</div>
            </div>
          </div>
        </section>

        <section class="sec sky" id="episodes" aria-labelledby="eps-title">
          <div class="in">
            <div class="bar">
              <div><h2 class="hz h2" id="eps-title">More episodes</h2><p class="soft count" id="ep-count" aria-live="polite">{count}</p></div>
              <div class="tools">
                <input class="q" id="ep-search" type="search" aria-label="Search episodes" placeholder="Search" autocomplete="off" />
                <div class="seg" role="group" aria-label="Sort by date">
                  <button type="button" data-order="newest" aria-pressed="true">Newest</button>
                  <button type="button" data-order="oldest" aria-pressed="false">Oldest</button>
                </div>
              </div>
            </div>
            <ol class="list" id="ep-list">
{chr(10).join(cards)}
            </ol>
            <button type="button" class="btn more" id="ep-more">Show all {len(listed)} episodes</button>
          </div>
        </section>

        <section class="sec" id="guests" aria-labelledby="guests-title">
          <div class="in">
            <h2 class="hz h2" id="guests-title">{wall_title}</h2>
            <ul class="wall">
{guests}
            </ul>
          </div>
        </section>

        <section class="sec cream" aria-labelledby="how-title">
          <div class="in">
            <h2 class="hz h2" id="how-title">How an episode works</h2>
            <p class="how">A weekly video podcast about the biggest part of an actor's job: auditioning. Host Avery Whitted, a working actor (AEA, SAG-AFTRA) and audition coach, talks with a fellow working actor about their life, their career and the audition they'd most like to forget.</p>
            <div class="chips"><span class="chip">Weekly</span><span class="chip">Video + audio</span><span class="chip">35 to 70 min</span><span class="chip">Recorded remotely</span></div>
            <div class="three">
              <div class="act"><p class="eye soft">Act one</p><h3 class="hz">Life right now</h3><p>Where the guest is right now, in work and in life, outside the audition room.</p></div>
              <div class="act"><p class="eye soft">Act two</p><h3 class="hz">The career</h3><p>How they got here: the training, the breaks, the detours, and the moments that changed the plan.</p></div>
              <div class="act"><p class="eye soft">Act three</p><h3 class="hz">The worst audition ever</h3><p>The audition they still think about, start to finish. Then the question the show is built on: did they learn anything from it?</p></div>
            </div>
          </div>
        </section>

        <section class="sec" aria-labelledby="host-title">
          <div class="in host">
            <img src="{versioned("podcast/img/host.webp")}" width="500" height="750" alt="Avery Whitted" loading="lazy" decoding="async" />
            <div class="hd"><p class="eye soft">About the host</p><h2 class="hz h2" id="host-title">Avery Whitted</h2></div>
            <div class="bd">
              <p>Avery Whitted is a working actor and audition coach with about a decade in the business, most of it spent auditioning. Avery now coaches other actors on preparing for the room, and hosts the show to hear how other working actors handle it.</p>
              <p class="soft">Credits: <i>In the Tall Grass</i> (Netflix), <i>FBI: Most Wanted</i> and <i>Magnum P.I.</i> (CBS), and lots of theater.</p>
            </div>
          </div>
        </section>

        <section class="sec chairs" id="sponsor" aria-labelledby="sponsor-title">
          <div class="in">
            <h2 class="hz chair" id="sponsor-title">Pull up a chair</h2>
            <p class="booking">We're booking Season 2 now. No self&#8209;tape required.</p>
            <div class="sp">
              <div>
                <h3 class="hz">Sponsor</h3>
                <p class="pitch">Come in early as a founding sponsor and put your brand in front of working actors.</p>
                <div class="acts">
                  <a class="btn dark" href="{esc(mail("Sponsoring 90% of the Job"))}">Email about sponsoring</a>{kit_button}
                </div>
              </div>
              <div>
                <p class="eye soft">Who's listening</p>
                <ul class="facts">
                  <li><b>Working and aspiring actors</b>, plus people across the industry who work with them.</li>
                  <li><b>The average listener stays for 33 minutes</b>, about 60% of a typical episode.</li>
                  <li><b>65% of Spotify listeners are 28 to 34</b>, and 60% are women.</li>
                </ul>
                <p class="soft source">Spotify for Creators, as of December 4, 2026. Average listen is over an episode's first 30 days.</p>
              </div>
            </div>
            <div class="two">
              <div class="sm"><h3 class="hz">Guest</h3><p>A working actor with a worst audition story and the nerve to tell it.</p><a href="{esc(mail("Guest for Season 2"))}">Tell us your story</a></div>
              <div class="sm"><h3 class="hz">Show swap</h3><p>A fellow podcast host who wants to trade guest spots and audiences.</p><a href="{esc(mail("Show swap"))}">Suggest a swap</a></div>
            </div>
          </div>
        </section>"""
    jsonld = ld({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": f"{SHOW_URL}#page",
                "url": SHOW_URL,
                "name": f"{SHOW['title']}: Podcast Episodes",
                "description": SHOW["meta_description"],
                "isPartOf": {"@id": f"{SITE}/#website"},
                "about": {"@id": f"{SITE}/#podcast"},
                "mainEntity": {
                    "@type": "ItemList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": i, "url": f"{SITE}{path(ep)}", "name": ep["title"]}
                        for i, ep in enumerate(reversed(EPS), 1)
                    ],
                },
            },
            breadcrumbs(("Home", f"{SITE}/"), ("Podcast", SHOW_URL)),
        ],
    })
    title = f"{SHOW['title']}: Podcast Episodes | Avery Whitted"
    return page(head(title, SHOW["meta_description"], SHOW_URL, jsonld, hub=True), header(True), main, hub=True)


def episode_page(i, ep):
    older = EPS[i - 1] if i > 0 else None
    newer = EPS[i + 1] if i < len(EPS) - 1 else None

    def pager(other, side):
        if other is None:
            label = "First episode" if side == "prev" else "Latest episode"
            return f'          <div class="pager {side} is-empty"><span class="pager-dir">{label}</span></div>'
        arrow = f"&larr; Previous &middot; {code(other)}" if side == "prev" else f"Next &middot; {code(other)} &rarr;"
        with_line = f'\n            <span class="pager-guest">with {esc(guest(other))}</span>' if guest(other) else ""
        return f"""          <a class="pager {side}" href="{path(other)}" rel="{'prev' if side == 'prev' else 'next'}">
            <span class="pager-dir">{arrow}</span>
            <span class="pager-title">{esc(other['headline'])}</span>{with_line}
          </a>"""

    rail_items = []
    for other in reversed(EPS):
        sub = f"{esc(guest(other))} &middot; {when(other)}" if guest(other) else when(other)
        inner = (
            f'<span class="rail-num" aria-hidden="true">{tile(other)}</span>'
            f'<span class="rail-text"><strong>{esc(other["headline"])}</strong><em>{sub}</em></span>'
        )
        if other is ep:
            rail_items.append(f'            <li data-date="{esc(other["published"])}"><div class="rail-item is-current" aria-current="page">{inner}</div></li>')
        else:
            rail_items.append(f'            <li data-date="{esc(other["published"])}"><a class="rail-item" href="{path(other)}">{inner}</a></li>')

    links = ""
    if ep.get("links"):
        rows = "".join(
            "\n              <li>"
            + (f'<span class="lk">{esc(l["label"])}:</span>' if l.get("label") else "")
            + f'<a href="{esc(l["url"])}" target="_blank" rel="noopener noreferrer">{esc(l["text"])}</a></li>'
            for l in ep["links"]
        )
        links = f'          <div class="notes-group">\n            <h3>Links</h3>\n            <ul>{rows}\n            </ul>\n          </div>'

    guest_line = f'\n              <p class="ep-guest">with <span class="hl">{esc(guest(ep))}</span></p>' if guest(ep) else ""
    rail_sort = sort_control("#rail-list", small=True) if len(EPS) > 1 else ""

    main = f"""        <a class="back" href="/podcast/">&larr; All episodes</a>
        <div class="ep-layout">
          <article class="ep-main">
            <section class="panel ep-hero" aria-labelledby="ep-title">
              <p class="eyebrow">{esc(SHOW['title'])} &middot; {label(ep)}</p>
              <h1 class="ep-title" id="ep-title">{esc(ep['headline'])}</h1>{guest_line}
              <p class="ep-meta"><span>{when(ep)}</span><span>{mins(ep)}</span></p>
            </section>
{player_panel(ep)}
            <section class="panel notes" aria-labelledby="notes-title">
              <h2 class="h2" id="notes-title">About this episode</h2>
              <div class="prose"><p>{esc(ep['summary'])}</p></div>
              <p class="hosted">Hosted by <strong>Avery Whitted</strong></p>
{links}
            </section>

            <nav class="ep-pager" aria-label="Previous and next episode">
{pager(older, 'prev')}
{pager(newer, 'next')}
            </nav>

            <section class="panel cta" aria-labelledby="cta-title">
              <h2 class="cta-title" id="cta-title">Private coaching</h2>
              <p>If you're interested in audition coaching, scene work, or guidance in navigating the industry, one-on-one sessions are available on Zoom or in person.</p>
              <div class="cta-actions">
                <a class="btn lime" href="{BOOK}">Book a Session</a>
              </div>
            </section>
          </article>

          <aside class="ep-rail" aria-label="All episodes">
            <div class="panel rail">
              <div class="rail-head">
                <h2 class="rail-title">All episodes</h2>
                {rail_sort}
              </div>
              <ol class="rail-list" id="rail-list">
{chr(10).join(rail_items)}
              </ol>
              <a class="rail-all" href="/podcast/">&larr; Back to episodes</a>
            </div>
          </aside>
        </div>"""

    canonical = f"{SITE}{path(ep)}"
    jsonld = ld({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "PodcastEpisode",
                "@id": f"{canonical}#episode",
                "url": canonical,
                "name": ep["title"],
                "description": ep["summary"],
                "datePublished": ep["published"],
                "episodeNumber": ep["number"],
                **({"partOfSeason": {"@type": "PodcastSeason", "seasonNumber": ep["season"], "partOfSeries": {"@type": "PodcastSeries", "name": SHOW["title"], "url": SHOW_URL}}} if ep.get("season") else {}),
                "timeRequired": iso_duration(ep),
                "inLanguage": "en-US",
                "author": HOST,
                "sameAs": [url for _, url in listen_links(ep)],
                "partOfSeries": {"@type": "PodcastSeries", "name": SHOW["title"], "url": SHOW_URL},
            },
            breadcrumbs(("Home", f"{SITE}/"), ("Podcast", SHOW_URL), (ep["title"], canonical)),
        ],
    })
    title = f"{ep['title']} | {SHOW['title']}"
    return page(head(title, meta_description(ep), canonical, jsonld, og_type="article", ep=ep), header(False), main)


def write(rel, text):
    out = ROOT / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.read_text(encoding="utf-8") == text:
        return
    out.write_text(text, encoding="utf-8")
    print("wrote", rel)


def update_sitemap():
    """Rewrite the block between the podcast markers in sitemap.xml."""
    p = ROOT / "sitemap.xml"
    s = p.read_text(encoding="utf-8")
    pattern = re.compile(r"(<!-- podcast:start -->).*?(<!-- podcast:end -->)", re.S)
    if not pattern.search(s):
        print("warning: podcast markers not found in sitemap.xml; sitemap not updated")
        return
    entries = [(SHOW_URL, "0.7")] + [(f"{SITE}{path(ep)}", "0.6") for ep in reversed(EPS)]
    block = "\n".join(f"  <url>\n    <loc>{u}</loc>\n    <priority>{pr}</priority>\n  </url>" for u, pr in entries)
    new = pattern.sub(lambda m: f"{m.group(1)}\n{block}\n  {m.group(2)}", s)
    if new != s:
        p.write_text(new, encoding="utf-8")
        print("wrote sitemap.xml")


if __name__ == "__main__":
    write("podcast/index.html", hub_page())
    for i, ep in enumerate(EPS):
        write(f"podcast/{ep['slug']}/index.html", episode_page(i, ep))
    update_sitemap()
