#!/usr/bin/env python3
"""Builds one SEO article page per Prompt Book prompt, plus a prompts index, sitemap entries and llms.txt.
Reads the same public prompts feed the app uses. Safe to run repeatedly (idempotent)."""
import json, os, re, sys, html, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://promptbookapp.github.io'
MKA = 'https://mansoorkhanacademy.github.io/'
PLAY = 'https://play.google.com/store/apps/details?id=com.mkhanacademy.promptbookapp'
FEED = os.environ.get('PROMPTS_FEED', 'https://prompt-book-3aa95-default-rtdb.firebaseio.com/prompts.json')
FEED_FILE = os.environ.get('PROMPTS_FILE')        # local JSON, used for testing
LIMIT = int(os.environ.get('ARTICLE_LIMIT', '0'))  # 0 = all
esc = lambda s: html.escape(str(s), quote=True)

def load():
    if FEED_FILE:
        data = json.load(open(FEED_FILE))
    else:
        with urllib.request.urlopen(urllib.request.Request(FEED, headers={'User-Agent': 'pb-articles'}), timeout=30) as r:
            data = json.load(r)
    if isinstance(data, dict) and isinstance(data.get('prompts'), (dict, list)): data = data['prompts']
    return data if isinstance(data, list) else list((data or {}).values())

def truthy(v, d):
    if v is None or v == '': return d
    return v if isinstance(v, bool) else str(v).strip().lower() in ('yes', 'y', 'true', '1', 'show', 'popular')

def slugify(t):
    s = re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')
    return s[:70].strip('-') or 'prompt'

def excerpt(p, n=320):
    p = ' '.join(p.split())
    if len(p) <= n: return p
    return p[:n].rsplit(' ', 1)[0] + '…'

CSS = """:root{--bg:#fafafa;--card:#fff;--ink:#0f172a;--muted:#475569;--line:#e5e7eb;--brand:#7c3aed;--brand-dark:#5b21b6;--soft:#f3e8ff}
@media(prefers-color-scheme:dark){:root{--bg:#0b1020;--card:#131a30;--ink:#f1f5f9;--muted:#a8b3c7;--line:#243049;--soft:#2a1b4d}}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink);line-height:1.65}
a{color:var(--brand)}.wrap{max-width:760px;margin:0 auto;padding:0 18px}header{padding:16px 0;display:flex;justify-content:space-between;align-items:center}
header a{font-weight:800;text-decoration:none;color:var(--ink)}nav a{margin-left:14px;font-weight:600;font-size:.92rem;text-decoration:none;color:var(--muted)}
h1{font-size:clamp(1.6rem,5vw,2.3rem);line-height:1.15;margin:.3em 0}h2{font-size:1.25rem;margin:1.6em 0 .4em}
.crumbs{font-size:.85rem;color:var(--muted)}.tag{display:inline-block;font-size:.78rem;font-weight:700;color:var(--brand);background:var(--soft);padding:3px 10px;border-radius:999px}
.hero{width:100%;max-height:520px;object-fit:cover;border-radius:18px;border:1px solid var(--line);margin:14px 0;background:var(--soft)}
.box{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin:14px 0}
.quote{font-size:.98rem;color:var(--muted);border-left:4px solid var(--brand);padding-left:14px;margin:12px 0}
.btn{display:inline-block;background:var(--brand);color:#fff;padding:13px 20px;border-radius:14px;font-weight:700;text-decoration:none;margin:6px 0}
ol li{margin:.4em 0}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px;margin:18px 0}
.c{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;text-decoration:none;color:var(--ink)}
.c img{width:100%;aspect-ratio:9/12;object-fit:cover;display:block;background:var(--soft)}.c div{padding:10px 12px}.c b{display:block;font-size:.95rem;line-height:1.3}
.c small{color:var(--muted)}footer{padding:30px 0 44px;color:var(--muted);font-size:.88rem;text-align:center}footer a{color:var(--muted)}"""

# pb-cats-v1
CSS += """
.cats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:18px 0 6px}
@media(min-width:620px){.cats{grid-template-columns:repeat(3,minmax(0,1fr))}}
.cat{--a:#7c3aed;--b:#ec4899;display:flex;flex-direction:column;gap:4px;min-height:112px;padding:14px;border-radius:20px;text-decoration:none;color:#fff;background:linear-gradient(150deg,var(--a),var(--b));box-shadow:0 10px 22px -12px var(--a)}
.cat:active{transform:scale(.97)}
.cat .e{font-size:1.7rem;line-height:1}.cat b{font-size:.98rem;line-height:1.25;color:#fff;margin-top:auto}.cat small{color:#fff;opacity:.9;font-weight:600;font-size:.78rem}
.cat:nth-child(6n+2){--a:#0ea5e9;--b:#6366f1}.cat:nth-child(6n+3){--a:#f97316;--b:#e11d48}.cat:nth-child(6n+4){--a:#10b981;--b:#0891b2}.cat:nth-child(6n+5){--a:#d946ef;--b:#7c3aed}.cat:nth-child(6n+6){--a:#f59e0b;--b:#dc2626}
.catsec{display:none;scroll-margin-top:10px}.catsec:target{display:block}
.catsec h2{margin-top:1.2em}
.catsec .grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media(min-width:620px){.catsec .grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.catsec .c{--a:#7c3aed;--b:#ec4899;border:0;color:#fff;background:linear-gradient(160deg,var(--a),var(--b));border-radius:20px;display:flex;flex-direction:column}
.catsec .c:nth-child(6n+2){--a:#0ea5e9;--b:#6366f1}.catsec .c:nth-child(6n+3){--a:#f97316;--b:#e11d48}.catsec .c:nth-child(6n+4){--a:#10b981;--b:#0891b2}.catsec .c:nth-child(6n+5){--a:#d946ef;--b:#7c3aed}.catsec .c:nth-child(6n+6){--a:#f59e0b;--b:#dc2626}
.catsec .c img{width:calc(100% - 10px);margin:5px 5px 0;border-radius:15px;aspect-ratio:4/5;background:rgba(255,255,255,.2)}
.catsec .c div{padding:9px 11px 13px}.catsec .c b{color:#fff;font-size:.93rem;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.catsec .c small{display:none}
.back{display:inline-block;margin:14px 0 4px;font-weight:700;text-decoration:none;background:var(--soft);padding:8px 14px;border-radius:999px}
"""
EMO = [('car','\U0001F697'),('anime','\U0001F38C'),('cyber','\U0001F916'),('travel','\u2708\uFE0F'),('city','\U0001F306'),('nature','\U0001F33F'),('wild','\U0001F43E'),
       ('animal','\U0001F43E'),('space','\U0001F680'),('fantasy','\U0001F409'),('horror','\U0001F47B'),('food','\U0001F355'),('fashion','\U0001F457'),('beauty','\U0001F484'),
       ('music','\U0001F3B5'),('dance','\U0001F483'),('story','\U0001F4D6'),('emotion','\U0001F495'),('retro','\U0001F4FC'),('vintage','\U0001F4FC'),('architect','\U0001F3DB\uFE0F'),
       ('interior','\U0001F3E0'),('luxury','\U0001F48E'),('fact','\U0001F4A1'),('skit','\U0001F3AD'),('sport','\u26BD'),('science','\U0001F52C'),('history','\U0001F3FA'),('ocean','\U0001F30A'),('robot','\U0001F916')]
def cat_emoji(c):
    l = c.lower()
    for k, e in EMO:
        if k in l: return e
    return '\u2728'


def page(title, desc, canonical, body, ld, image=''):
    og = f'<meta property="og:image" content="{esc(image or SITE + "/og-image.png")}">'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{canonical}">
<meta name="robots" content="index, follow, max-image-preview:large"><meta name="theme-color" content="#7c3aed">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="article"><meta property="og:url" content="{canonical}">{og}
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style></head><body><div class="wrap">
<header><a href="/">Prompt Book</a><nav><a href="/prompts/">All prompts</a><a href="/ai-prompt-generator/">Prompt generator</a><a href="{PLAY}">Get the app</a></nav></header>
{body}
<footer><p>Made by <a href="{MKA}"><strong>Mansoor Khan Academy</strong></a> · <a href="{MKA}apps/">More apps</a> · <a href="/">Prompt Book</a> · <a href="https://mansoorkhan8185.github.io/Prompt-BooK-Privacy-Policy/">Privacy Policy</a></p>
<p>Results may differ from the preview. Prompt Book is not affiliated with any AI tool or social platform.</p></footer></div></body></html>"""

INSTALL = f"""<h2>How to use this prompt in the Prompt Book app</h2>
<ol>
<li>Open <a href="{PLAY}" rel="noopener">Prompt Book on Google Play</a> and tap <b>Install</b> (it is free, Android only).</li>
<li>Open the app and search for <b>{{search}}</b>, or tap the <b>{{cat}}</b> category.</li>
<li>Open the prompt, then tap <b>Copy prompt</b> (or open it straight in ChatGPT or Claude).</li>
<li>Paste it into your AI video or image tool and create. Results, including faces, may differ from the preview.</li>
</ol>
<p><a class="btn" href="{PLAY}" rel="noopener">Install Prompt Book from Google Play</a></p>"""

def article(it, date, others):
    t, cat, ex = it['title'], it['category'], excerpt(it['prompt'])
    url = f"{SITE}/prompts/{it['slug']}/"
    desc = f"{t}: a ready-to-use {cat} AI video prompt. Read a preview and get the full prompt free in the Prompt Book Android app. Added {date}."
    best = f'<p class="box"><b>Best for:</b> {esc(it["bestFor"])}</p>' if it.get('bestFor') else ''
    img = f'<img class="hero" src="{esc(it["image"])}" alt="{esc(t)} preview image" loading="lazy">' if it.get('image') else ''
    paras = ''.join(f'<p>{esc(p.strip())}</p>' for p in re.split(r'\n\s*\n|(?<=\.)\s{2,}', it.get('article', '')) if p.strip())
    faqs = it.get('faq') or []
    faq_html = ('<h2>Questions</h2>' + ''.join(f'<h3>{esc(f["q"])}</h3><p>{esc(f["a"])}</p>' for f in faqs)) if faqs else ''
    rel = ''.join(f'<li><a href="/prompts/{o["slug"]}/">{esc(o["title"])}</a></li>' for o in others)
    body = f"""<p class="crumbs"><a href="/">Home</a> › <a href="/prompts/">Prompts</a> › {esc(cat)}</p>
<span class="tag">{esc(cat)}</span><h1>{esc(t)}</h1><p class="crumbs">Added {esc(date)} · by <a href="{MKA}">Mansoor Khan Academy</a></p>
{img}
{paras or f'<p>This is a <b>{esc(cat)}</b> prompt for AI video and image generators. It describes the scene in detail so the AI tool does not start from a blank page.</p>'}
<p>Here is the start of the prompt:</p>
<blockquote class="quote">{esc(ex)}</blockquote>
<p>The full prompt is free inside the Prompt Book app, where you can copy it in one tap.</p>
{best}
{faq_html}
{INSTALL.format(search=esc(t.split(':')[0][:40]), cat=esc(cat))}
<h2>Tips</h2><ul><li>Keep the prompt as it is first, then change one detail at a time (setting, lighting or camera movement).</li>
<li>Most prompts are written for vertical 9:16 video, the format used by Shorts, Reels and TikTok.</li><li>Try the same prompt in more than one AI tool and keep the result you like best.</li></ul>
{('<h2>More ' + esc(cat) + ' prompts</h2><ul>' + rel + '</ul>') if rel else ''}"""
    ld = ([{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f['q'], "acceptedAnswer": {"@type": "Answer", "text": f['a']}} for f in faqs]}] if faqs else []) + [{"@context": "https://schema.org", "@type": "Article", "headline": t, "description": desc, "datePublished": date,
           "author": {"@type": "Organization", "name": "Mansoor Khan Academy", "url": MKA}, "publisher": {"@type": "Organization", "name": "Prompt Book by Mansoor Khan Academy", "url": SITE + "/"}, "mainEntityOfPage": url,
           **({"image": it['image']} if it.get('image') else {})},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Prompts", "item": SITE + "/prompts/"},
              {"@type": "ListItem", "position": 3, "name": t, "item": url}]}]
    return page(f"{t} | AI {cat} Prompt | Prompt Book", desc, url, body, ld, it.get('image', ''))

def card(it):
    img = f'<img src="{esc(it["image"])}" alt="" loading="lazy">' if it.get('image') else ''
    return f'<a class="c" href="/prompts/{it["slug"]}/">{img}<div><b>{esc(it["title"])}</b><small>{esc(it["category"])}</small></div></a>'

PLAYLIST_ID = os.environ.get('PLAYLIST_ID', 'PLOLUDFcKa2gU')

def build_videos():
    """Reads the public YouTube playlist feed and writes videos.json for the app (kept as it was if YouTube cannot be reached)."""
    import xml.etree.ElementTree as ET
    url = 'https://www.youtube.com/feeds/videos.xml?playlist_id=' + PLAYLIST_ID
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 pb-articles'}), timeout=30) as r:
            root = ET.fromstring(r.read())
    except Exception as e:
        print('Playlist feed not available (%s) - videos.json left unchanged.' % e)
        return
    ns = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
    vids = []
    for en in root.findall('a:entry', ns):
        vid = en.findtext('yt:videoId', default='', namespaces=ns)
        title = (en.findtext('a:title', default='', namespaces=ns) or '').strip()
        date = (en.findtext('a:published', default='', namespaces=ns) or '')[:10]
        if vid and title:
            vids.append({'id': vid, 'title': title, 'date': date})
    if vids:
        json.dump(vids[:20], open(os.path.join(ROOT, 'videos.json'), 'w'), ensure_ascii=False, indent=1)
        print('%d playlist videos' % len(vids))

def main():
    raw = load(); items, seen = [], set()
    for x in raw:
        if not isinstance(x, dict): continue
        prompt = str(x.get('prompt') or x.get('text') or '').strip(); title = str(x.get('title') or x.get('name') or '').strip()
        if not prompt or not title or not truthy(x.get('show'), True): continue
        s = slugify(title); base = s; n = 2
        while s in seen: s = f'{base}-{n}'; n += 1
        seen.add(s)
        image = str(x.get('image') or '').strip()
        if not re.match(r'^https?:', image) or 'pollinations.ai' in image: image = ''
        bf = x.get('bestFor') or x.get('tools') or ''
        items.append({'slug': s, 'title': title, 'category': str(x.get('category') or 'General').strip() or 'General', 'image': image,
                      'prompt': prompt, 'article': str(x.get('article') or '').strip(),
                      'faq': [f for f in (x.get('faq') or []) if isinstance(f, dict) and f.get('q') and f.get('a')][:3] if isinstance(x.get('faq'), list) else [], 'bestFor': ', '.join(bf) if isinstance(bf, list) else str(bf), 'addedAt': str(x.get('addedAt') or '')})
    if not items: sys.exit('no prompts found - nothing changed')
    # newest first: the feed lists oldest first, same as the app (NEWEST_FIRST reverses it)
    items.reverse()
    if LIMIT: items = items[:LIMIT]
    mpath = os.path.join(ROOT, 'prompts', 'manifest.json'); os.makedirs(os.path.dirname(mpath), exist_ok=True)
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    today = datetime.date.today().isoformat()
    for it in items:
        key = re.sub(r'\W+', '', it['title'].lower())[:80] + '|' + re.sub(r'\W+', '', it['prompt'].lower())[:40]
        rec = man.setdefault(key, {'date': it['addedAt'][:10] if re.match(r'\d{4}-\d{2}-\d{2}', it['addedAt']) else today, 'slug': it['slug']})
        it['date'] = rec['date']; it['slug'] = rec['slug']   # a slug never changes once published
    live = {it['slug'] for it in items}
    for it in items:
        others = [o for o in items if o['category'] == it['category'] and o['slug'] != it['slug']][:5]
        d = os.path.join(ROOT, 'prompts', it['slug']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(article(it, it['date'], others))
    json.dump(man, open(mpath, 'w'), indent=1)
    # hide pages of prompts removed from the app
    pdir = os.path.join(ROOT, 'prompts')
    for name in os.listdir(pdir):
        p = os.path.join(pdir, name)
        if os.path.isdir(p) and name not in live:
            import shutil; shutil.rmtree(p)
    # index page
    cats = {}
    for it in items: cats.setdefault(it['category'], []).append(it)
    _cs = {c: slugify(c) for c in cats}
    _cards = ''.join(f'<a class="cat" href="#c-{_cs[c]}"><span class="e">{cat_emoji(c)}</span><b>{esc(c)}</b><small>{len(v)} prompts</small></a>' for c, v in cats.items())
    secs = '<h2>Browse by category</h2><p>Tap a category to see its prompts.</p><div class="cats">' + _cards + '</div>' + ''.join(
        f'<section class="catsec" id="c-{_cs[c]}"><a class="back" href="#top">\u2190 All categories</a><h2>{esc(c)}</h2><div class="grid">{"".join(card(i) for i in v)}</div><a class="back" href="#top">\u2190 All categories</a></section>' for c, v in cats.items())
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "AI video prompts", "url": SITE + "/prompts/",
          "hasPart": [{"@type": "Article", "headline": i['title'], "url": f"{SITE}/prompts/{i['slug']}/"} for i in items[:50]]}
    open(os.path.join(pdir, 'index.html'), 'w', encoding='utf-8').write(page('AI Video Prompts, Updated Daily | Prompt Book',
        'Browse AI video prompts by category. New prompts are added every day. Install the free Prompt Book app to copy them.', SITE + '/prompts/',
        f'<h1>AI video prompts, updated daily</h1><p>New prompts are added every day. Open any prompt to read a preview, then get the full prompt in the free Prompt Book app.</p><p><a class="btn" href="{PLAY}">Install from Google Play</a></p>{secs}', ld))
    # feed used by other sites (for example Mansoor Khan Academy) to show the latest prompts
    json.dump([{'title': i['title'], 'slug': i['slug'], 'url': f"{SITE}/prompts/{i['slug']}/", 'category': i['category'], 'image': i['image'], 'date': i['date']} for i in items[:12]],
              open(os.path.join(pdir, 'latest.json'), 'w'), ensure_ascii=False, indent=1)
    # home page "latest" block between markers
    hp = os.path.join(ROOT, 'index.html'); s = open(hp, encoding='utf-8').read()
    block = '<!--LATEST-->' + ''.join(card(i) for i in items[:12]) + '<!--/LATEST-->'
    if '<!--LATEST-->' in s: s = re.sub(r'<!--LATEST-->.*?<!--/LATEST-->', lambda m: block, s, flags=re.S); open(hp, 'w', encoding='utf-8').write(s)
    # sitemap + llms.txt
    urls = [(SITE + '/', today), (SITE + '/prompts/', today), (SITE + '/ai-prompt-book/', today), (SITE + '/ai-prompt-generator/', today), (SITE + '/ai-prompt-book-pdf/', today)] + [(f"{SITE}/prompts/{i['slug']}/", i['date']) for i in items]
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        ''.join(f'<url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in urls) + '</urlset>\n')
    open(os.path.join(ROOT, 'llms.txt'), 'w').write('# Prompt Book: AI Video Prompts\n\n> A daily updated library of ready-to-use AI video and image prompts. Free Android app by Mansoor Khan Academy.\n\n'
        f'- App: {PLAY}\n- Website: {SITE}/\n- All prompts: {SITE}/prompts/\n- AI prompt book: {SITE}/ai-prompt-book/\n- AI prompt generator: {SITE}/ai-prompt-generator/\n- AI prompt book PDF: {SITE}/ai-prompt-book-pdf/\n\n## Latest prompts\n' + ''.join(f"- [{i['title']}]({SITE}/prompts/{i['slug']}/)\n" for i in items[:50]))
    print(f'{len(items)} articles generated')
main()
build_videos()
