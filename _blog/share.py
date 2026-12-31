"""Draw the pictures shown when a page is shared on LinkedIn, WhatsApp or Slack.

build.py runs this. Blog posts use their own title, highlight, topic and summary.
The blog list and the three guide pages are listed below. An image is only redrawn when its words
or DESIGN change; the words are kept in the file's JPEG comment to tell.
"""
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent.parent
OUT = ROOT / "assets/share"
DESIGN = "1"  # raise this after changing the design, to redraw every image

BLOG = {
    "slug": "blog",
    "topic": "Blog",
    "title": "Coping tips for cyber security",
    "highlight": "cyber security",
    "summary": "One technique at a time, for stress, burnout and imposter syndrome.",
}

GUIDE = [
    {
        "slug": "stress-and-anxiety",
        "topic": "Field guide · Part 1",
        "title": "Stress & anxiety in cyber security",
        "highlight": "cyber security",
        "summary": "The signs to watch for, why our industry is exposed, and everyday controls that help.",
    },
    {
        "slug": "burnout",
        "topic": "Field guide · Part 2",
        "title": "Burnout in cyber security",
        "highlight": "cyber security",
        "summary": "How to spot it, how it differs from stress, and how to recover.",
    },
    {
        "slug": "imposter-syndrome",
        "topic": "Field guide · Part 3",
        "title": "Imposter syndrome in cyber security",
        "highlight": "cyber security",
        "summary": "Why it thrives in our industry, and two worksheets to fight back.",
    },
]

WIDTH, HEIGHT, LEFT, RIGHT = 1200, 630, 70, 1130
INK, PAPER, AMBER, MINT, SAGE, PALE = "#1b2230", "#f7f3ea", "#f2c14e", "#8fd1bd", "#9fb8b0", "#d6e7e0"
BLACK, MEDIUM = "archivo-latin-900-normal", "archivo-latin-500-normal"
MONO, MONO_BOLD = "jetbrains-mono-latin-400-normal", "jetbrains-mono-latin-700-normal"


def font(name, size):
    return ImageFont.truetype(str(ROOT / f"assets/fonts/{name}.woff2"), size)


def curly(text):
    return text.replace("'", "’")


def alt(item):
    """What the image says, for people who can't see it."""
    return f"{curly(item['title'])}. {curly(item['summary'])} By Sam Macdonald, selfpwning.com"


def wrap(words, face, limit, size):
    """Split words over as few lines as fit, keeping the lines close in length."""

    def split(room):
        lines = [[]]
        for word in words:
            if lines[-1] and face.getlength(" ".join([*lines[-1], word])) > room:
                lines.append([])
            lines[-1].append(word)
        return lines

    fewest = len(split(limit))
    room = max(face.getlength(word) for word in words)
    while room < limit and len(split(room)) > fewest:
        room += size / 10
    return split(min(room, limit))


def draw(item):
    image = Image.new("RGB", (WIDTH, HEIGHT), INK)
    pen = ImageDraw.Draw(image)
    pen.rectangle((0, 0, 13, HEIGHT), fill=AMBER)

    x = LEFT
    for letter in f"// {item['topic']}".upper():
        pen.text((x, 90), letter, font=font(MONO_BOLD, 26), fill=MINT, anchor="ls")
        x += 26 * 0.6 + 3

    # The highlighted words are yellow, like the heading on the page.
    title, mark = curly(item["title"]).upper(), curly(item["highlight"]).upper()
    first = len(title[: title.index(mark)].split())
    yellow = range(first, first + len(mark.split()))
    words = (f"{title}." if title.endswith(mark) and title[-1].isalnum() else title).split()
    small = font(MEDIUM, 32)
    summary = wrap(curly(item["summary"]).split(), small, 960, 32)

    for size in range(112, 48, -2):
        face = font(BLACK, size)
        lines = wrap(words, face, RIGHT - LEFT, size)
        step = round(size * 0.94)
        end = 116 + step * len(lines)  # bottom of the title
        fits = all(face.getlength(" ".join(line)) <= RIGHT - LEFT for line in lines)
        if fits and end + 22 + 42 * len(summary) <= 520:
            break
    else:
        raise SystemExit(f"{item['slug']}: the title or summary is too long for its share image")

    count = 0
    for n, line in enumerate(lines):
        x, y = LEFT, 116 + step * n + round(size * 0.82)
        for word in line:
            pen.text((x, y), word, font=face, fill=AMBER if count in yellow else PAPER, anchor="ls")
            x += face.getlength(f"{word} ")
            count += 1
    for n, line in enumerate(summary):
        pen.text((LEFT, end + 22 + 42 * n + 30), " ".join(line), font=small, fill=PALE, anchor="ls")

    pen.text((LEFT, 566), "selfpwning.com", font=font(MONO_BOLD, 26), fill=AMBER, anchor="ls")
    pen.text((RIGHT, 566), "Sam Macdonald", font=font(MONO, 26), fill=SAGE, anchor="rs")
    return image


def make(item):
    """Draw one image if it's new or its words have changed."""
    path = OUT / f"{item['slug']}.jpg"
    note = "|".join([DESIGN, *(item[k] for k in ("topic", "title", "highlight", "summary"))]).encode()
    if path.exists():
        with Image.open(path) as old:
            if old.info.get("comment") == note:
                return
    OUT.mkdir(exist_ok=True)
    draw(item).save(path, quality=90, subsampling=0, optimize=True, comment=note)
    print(f"drew {path.relative_to(ROOT)}")
