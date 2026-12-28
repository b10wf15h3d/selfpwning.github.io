"""Build the blog pages from the markdown files in this folder.

Run from the repo root:  python3 _blog/build.py [preview.html]
Needs:                   pip install markdown

Writes blog/index.html and blog/<slug>/index.html. With a file name, it also
writes one self-contained page holding every draft, for viewing offline.
GitHub Pages ignores folders that start with an underscore.
"""
import base64
import html
import pathlib
import re
import sys

import markdown

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
FEATURED = "box-breathing"


def esc(text):
    return html.escape(text.replace("'", "’"), quote=True)


def smart(text):
    """Curly quotes in the finished page, straight ones in the markdown."""
    parts = re.split(r"(<[^>]+>)", text)
    for i in range(0, len(parts), 2):
        t = parts[i].replace("&quot;", '"')
        t = re.sub(r'([\s(\[])"', r"\1“", t)
        if t.startswith('"') and i and not parts[i - 1].startswith("</"):
            t = "“" + t[1:]
        t = t.replace('"', "”")
        parts[i] = t.replace("'", "’")
    return "".join(parts)


def keep(text):
    """Stop these breaking across two lines."""
    return re.sub(r"5-4-3-2-1|what-ifs", r'<i class="nb">\g<0></i>', text)


def load():
    posts = []
    for path in HERE.glob("*.md"):
        _, front, body = path.read_text().split("---\n", 2)
        post = dict(line.split(": ", 1) for line in front.strip().splitlines())
        words = len(re.sub(r"\{\{.*?\}\}", "", body).split())
        post.update(body=body, minutes=max(1, round(words / 220)))
        posts.append(post)
    return sorted(posts, key=lambda p: int(p["order"]))


def box(dark, extra):
    line, text, sub, ring = (
        ("#8fd1bd", "#f7f3ea", "#9fb8b0", "#1b2230") if dark else ("#2a7366", "#1b2230", "#5f6674", "#fffdf8")
    )
    t = f'font-family="Mono,monospace" font-size="14" font-weight="700" fill="{text}" text-anchor="middle"'
    return f"""<svg viewBox="0 0 260 260" {extra}>
<rect x="45" y="45" width="170" height="170" rx="10" fill="none" stroke="{line}" stroke-width="5"/>
<text x="130" y="30" {t}>Breathe in</text><text transform="translate(235 130) rotate(90)" {t}>Hold</text><text x="130" y="242" {t}>Breathe out</text><text transform="translate(25 130) rotate(-90)" {t}>Hold</text>
<text class="count" x="130" y="142" font-family="Archivo,sans-serif" font-weight="900" font-size="54" fill="{text}" text-anchor="middle">4</text><text class="cue" x="130" y="168" font-family="Mono,monospace" font-size="14" fill="{sub}" text-anchor="middle">seconds each</text>
<circle class="dot" cx="45" cy="45" r="10" fill="#f2c14e" stroke="{ring}" stroke-width="3"/>
</svg>"""


TIMER = f"""<section class="breathe" aria-label="Breathing timer">
{box(True, 'role="img" aria-label="A square. Breathe in along the top, hold down the right side, breathe out along the bottom, hold up the left side. Four seconds each."')}
<div><h2>Try it now</h2><p>Follow the dot around the box. Four rounds take just over a minute.</p><button type="button" class="btn primary js-go">Start</button></div>
</section>"""

TIMER_JS = """<script>(function(){
var b=document.querySelector(".js-go"),v=document.querySelector(".breathe svg"),d=v.querySelector(".dot"),n=v.querySelector(".count"),c=v.querySelector(".cue");
var cues=["breathe in","hold","breathe out","hold"],P=[[45,45],[215,45],[215,215],[45,215]],still=matchMedia("(prefers-reduced-motion:reduce)").matches,start=0,raf;
function put(x,y){d.setAttribute("cx",x);d.setAttribute("cy",y)}
function reset(m){cancelAnimationFrame(raf);start=0;put(45,45);n.textContent="4";c.textContent=m||"seconds each";b.textContent=m?"Go again":"Start"}
function tick(now){
var t=Math.max(0,now-start)/1000;if(t>=64)return reset("all done");
var i=Math.floor(t/4)%4,f=t%4/4,a=P[i],z=P[(i+1)%4];if(still)f=0;
put(a[0]+(z[0]-a[0])*f,a[1]+(z[1]-a[1])*f);n.textContent=Math.floor(t%4)+1;c.textContent=cues[i];raf=requestAnimationFrame(tick)}
b.addEventListener("click",function(){if(start)return reset();start=performance.now();b.textContent="Stop";raf=requestAnimationFrame(tick)});
})();</script>"""

SHARE = '<button type="button" class="btn ghost"><svg class="ic" viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 12V2.5M6.5 5.5 10 2l3.5 3.5M5 9H4v8.5h12V9h-1"/></svg>Share this post</button>'

FOOT = """<footer>
  <div class="wrap">
    <div>
      <div class="tagline">Don't self pwn.<br><span>Patch. Rest. Repeat.</span></div>
      <strong>Sam Macdonald</strong> · <a href="https://www.linkedin.com/in/sam-macdonald-66967642/" rel="noopener">LinkedIn</a> · <a href="/about/">About</a> · <a href="/blog/">Blog</a> · <a href="/contact/">Contact</a>
    </div>
    <div class="fr">
      Self Pwning · Blog<br>
      Licensed under <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/" rel="license noopener">CC BY-NC-ND 4.0</a><br>
      Not a substitute for professional help
    </div>
  </div>
</footer>"""


def page(title, description, path, body, script=""):
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- DRAFT, built by _blog/build.py. Before launch: remove noindex, add share tags, structured data, analytics and the share button's script. -->
<meta name="robots" content="noindex">
<title>{esc(title)} · Self Pwning</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="https://selfpwning.com{path}">
<meta name="theme-color" content="#1b2230">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/blog.css">
</head>
<body>
{body}{script}
</body>
</html>
"""


def bar(href, label):
    return f'<div class="bar"><div class="wrap"><a href="{href}" style="color:var(--sage);font-weight:400">← {label}</a><a href="/#help">Need help now?</a></div></div>'


def card(p, level):
    return f"""<article class="post"><div class="topic">{esc(p['topic'])}</div><{level}><a href="/blog/{p['slug']}/">{keep(esc(p['title']))}</a></{level}><p>{keep(esc(p['summary']))}</p><div class="when">{p['minutes']} min read</div></article>"""


def body_html(p):
    text = p["body"].replace("{{timer}}", "TIMERBLOCK")
    text = re.sub(r"\{\{sam: (.*?)\}\}", r'<div class="yours" markdown="1"><b>Sam, your turn:</b> \1</div>', text, flags=re.S)
    # {{me: Handwritten label | What Sam says}}
    text = re.sub(
        r"\{\{me: (.*?) \| (.*?)\}\}",
        r'<aside class="me" markdown="1"><img src="/assets/sam.webp" width="380" height="380" alt="Sam Macdonald"><div markdown="1"><p class="hi">\1</p>\n\n\2\n\n</div></aside>',
        text,
        flags=re.S,
    )
    out = markdown.markdown(text, extensions=["tables", "md_in_html"])
    out = keep(smart(out))
    out = out.replace("<p>TIMERBLOCK</p>", TIMER)
    out = out.replace("<ol>", '<ol class="steps">').replace("<ul>", '<ul class="chev">')
    out = out.replace("<table>", '<table class="cmp">')
    out = re.sub(r"<blockquote>\s*<p>(.*?)</p>\s*</blockquote>", r'<div class="co">\1</div>', out, flags=re.S)
    return re.sub(r'<a href="(https?:)', r'<a target="_blank" rel="noopener" href="\1', out)


def post_body(p, posts):
    title = esc(p["title"])
    mark = esc(p["highlight"])
    assert mark in title, p["slug"]
    title = title.replace(mark, f"<span>{mark}{'.' if title.endswith(mark) else ''}</span>")
    by_slug = {q["slug"]: q for q in posts}
    related = "".join(card(by_slug[s.strip()], "h3") for s in p["related"].split(","))
    return f"""{bar('/blog/', 'All posts')}
<header class="hero"><div class="wrap">
  <p class="tag">// {esc(p['topic'])}</p>
  <h1>{keep(title)}</h1>
  <p class="lede">{keep(esc(p['summary']))}</p>
  <p class="meta">By <a href="/about/">Sam Macdonald</a> · {p['minutes']} min read</p>
</div></header>
<main><div class="wrap"><article class="doc">
{body_html(p)}
<div class="next"><h2>{esc(p['guide_title'])}</h2><p>{esc(p['guide_text'])}</p><div class="cta"><a class="btn primary" href="{p['guide_link']}">{esc(p['guide_button'])}</a>{SHARE}</div></div>
<div class="gethelp" role="note"><h2>Need to talk now?</h2><p>If you’re in immediate danger, call your local emergency number: 999 (UK) · 911 (US/Canada) · 112 (EU) · 000 (Australia). For free, confidential support, see the <a href="/#help">helplines on the home page</a>.</p></div>
<p class="disc">Not medical advice. This blog is written by a security person, not a mental health professional. If you’re struggling, talk to a GP, doctor or therapist.</p>
<h2>More tips</h2>
<div class="related">{related}</div>
</article></div></main>
{FOOT}"""


def list_body(posts):
    first = next(p for p in posts if p["slug"] == FEATURED)
    rest = [p for p in posts if p is not first]
    # One post from each topic near the top, so the list doesn't open with a single subject.
    rest.sort(key=lambda p: (sum(q["topic"] == p["topic"] for q in posts[: posts.index(p)]), int(p["order"])))
    return f"""{bar('/', 'Self Pwning')}
<header class="hero"><div class="wrap">
  <p class="tag">// Blog</p>
  <h1>Coping tips for <span>cyber security.</span></h1>
  <p class="lede">One technique at a time, for stress, burnout and imposter syndrome. Each takes a few minutes to read, and you can try it the same day.</p>
</div></header>
<main class="list"><div class="wrap">
<article class="post latest"><div><div class="topic">Start here · {esc(first['topic'])}</div><h2><a href="/blog/{first['slug']}/">{esc(first['title'])}</a></h2><p>{esc(first['summary'])}</p><div class="when">{first['minutes']} min read</div></div>{box(False, 'aria-hidden="true"')}</article>
<div class="grid five">
{chr(10).join(card(p, 'h2') for p in rest)}
</div>
<div class="guide"><div><h2>New here? Start with the guide</h2><p>The free field guide covers stress, anxiety, burnout and imposter syndrome from the beginning.</p></div><a class="btn primary" href="/stress-and-anxiety/">Start reading</a></div>
</div></main>
{FOOT}"""


def preview(posts):
    """Every draft in one file. Blog links switch page, other links go to the live site."""
    css = (ROOT / "assets/blog.css").read_text()
    css = re.sub(
        r"url\((/?assets/fonts/[^)]+)\)",
        lambda m: "url(data:font/woff2;base64," + base64.b64encode((ROOT / m[1].lstrip("/")).read_bytes()).decode() + ")",
        css,
    )
    pages = {"blog": list_body(posts)} | {p["slug"]: post_body(p, posts) for p in posts}
    out = ""
    for name, content in pages.items():
        content = re.sub(r'href="/blog/([a-z-]+)/"', r'href="#\1"', content).replace('href="/blog/"', 'href="#blog"')
        content = content.replace('href="/', 'target="_blank" rel="noopener" href="https://selfpwning.com/')
        out += f'<div class="pv" data-page="{name}"{"" if name == "blog" else " hidden"}>{content}</div>\n'
    script = """<script>(function(){function go(){var h=location.hash.slice(1)||"blog",a=document.querySelectorAll(".pv"),ok=document.querySelector('[data-page="'+CSS.escape(h)+'"]');if(!ok)h="blog";
a.forEach(function(e){e.hidden=e.dataset.page!==h});scrollTo({top:0,behavior:"instant"})}addEventListener("hashchange",go);go()})();</script>"""
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Blog preview · Self Pwning</title><style>{css}[hidden]{{display:none!important}}</style></head><body>
{out}{TIMER_JS}{script}</body></html>
"""


def main():
    posts = load()
    (ROOT / "blog").mkdir(exist_ok=True)
    (ROOT / "blog/index.html").write_text(
        page("Coping Tips for Cyber Security", "Short, practical coping techniques for stress, burnout and imposter syndrome in cyber security.", "/blog/", list_body(posts))
    )
    for p in posts:
        folder = ROOT / "blog" / p["slug"]
        folder.mkdir(exist_ok=True)
        script = TIMER_JS if "{{timer}}" in p["body"] else ""
        (folder / "index.html").write_text(page(p["title"], p["description"], f"/blog/{p['slug']}/", post_body(p, posts), script))
        print(f"{p['slug']}: {p['minutes']} min")
    if len(sys.argv) > 1:
        pathlib.Path(sys.argv[1]).write_text(preview(posts))


if __name__ == "__main__":
    main()
