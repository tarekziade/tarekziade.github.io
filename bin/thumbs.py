#!/usr/bin/env python3
"""Makes the front page thumbnails: assets/thumbs/<post file name>.webp, a small -s.webp for the list, and _data/thumbs.json.

A post with an image gets a crop of its first image. A post without one gets a drawing: an LLM writes a small SVG
from the title and the opening. GitHub Pages can't run this, so it runs here before a commit (.githooks/pre-commit,
and /commit of the blog command) and the results are committed.

    bin/thumbs.py            only what is missing or whose image changed
    bin/thumbs.py --redo X   draw or crop again the posts whose file name contains X
    bin/thumbs.py --check    list what is missing, change nothing

The LLM is the local Qwen4. Another OpenAI-compatible server: THUMBS_URL and THUMBS_MODEL. Needs Chrome and cwebp.
"""
import hashlib, html, json, os, random, re, subprocess, sys, tempfile, time, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT, DATA = ROOT / "assets/thumbs", ROOT / "_data/thumbs.json"
URL = os.environ.get("THUMBS_URL", "http://127.0.0.1:19361/v1/chat/completions")
MODEL = os.environ.get("THUMBS_MODEL", "qwen4-35b-base")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
W, H = 640, 360
PALETTE = ["#192b3a", "#2563a6", "#087f76", "#b46b19", "#e9f1fb", "#e4f2ee", "#fbeedd", "#ffffff"]
PROMPT = f"""You draw small flat vector illustrations for a developer's blog. Answer with one SVG document and nothing else.
- viewBox="0 0 {W} {H}". The background is already painted in #f3f5f4: do not draw one.
- Pick ONE concrete object or simple scene that stands for the subject, large and centred, readable at 160 pixels wide. No abstract networks of dots.
- 8 to 30 shapes: rect, circle, ellipse, line, polyline, polygon, path, grouped with g. Rounded corners, clean alignment, nothing outside the canvas.
- Only these colours: {' '.join(PALETTE)}. Big shapes in the dark or saturated ones, details in the light ones.
- No text, no letters, no logos, no faces, no filters, no images, no style element."""
TAGS = {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}
ATTRS = set("viewBox x y x1 y1 x2 y2 cx cy r rx ry width height d points transform fill stroke opacity fill-opacity stroke-opacity stroke-width stroke-linecap stroke-linejoin stroke-dasharray fill-rule".split())


def first_image(body):
    body = re.sub(r"^```.*?^```", "", body, flags=re.S | re.M)
    m = re.search(r"!\[[^\]]*\]\(\s*<?([^)>]+?)>?(?:\s+\"[^\"]*\")?\s*\)|<img\b[^>]*?\ssrc=(?:\"([^\"]+)\"|'([^']+)')", body)
    if not m:
        return None
    src = next(g for g in m.groups() if g).strip()
    liquid = re.match(r"\{\{\s*['\"]([^'\"]+)['\"]", src)
    return liquid.group(1) if liquid else src


def clean(svg):
    """Keeps shapes and drawing attributes only, so that nothing the model writes can run or load anything."""
    root = ET.fromstring(svg)
    count = 0
    def walk(e):
        nonlocal count
        e.tag = e.tag.split("}")[-1]
        e.text = e.tail = None
        for k in list(e.attrib):
            if k not in ATTRS or re.search(r"url\(|script|:", e.attrib[k]):
                del e.attrib[k]
        for c in list(e):
            if not isinstance(c.tag, str) or c.tag.split("}")[-1] not in TAGS:
                e.remove(c)
            else:
                walk(c)
        count += e.tag not in ("svg", "g")
    walk(root)
    if root.tag != "svg" or count < 6:
        raise ValueError(f"only {count} shapes")
    root.attrib = {"xmlns": "http://www.w3.org/2000/svg", "viewBox": f"0 0 {W} {H}", "width": str(W), "height": str(H)}
    return ET.tostring(root, encoding="unicode")


def draw(title, body):
    text = re.sub(r"```.*?```|<[^>]+>|\]\([^)]*\)|[\[#*`>]", " ", body, flags=re.S)
    error = None
    for _ in range(3):
        req = {"model": MODEL, "temperature": 0.7, "max_tokens": 3000, "seed": random.randrange(1 << 30), "reasoning_effort": "off",
               "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": f"Title: {title}\n\nOpening: {' '.join(text.split())[:1200]}"}]}
        r = urllib.request.Request(URL, json.dumps(req).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=240) as f:
            answer = json.load(f)["choices"][0]["message"]["content"]
        m = re.search(r"<svg\b.*</svg>", answer, re.S)
        try:
            return clean(m.group(0) if m else "")
        except (ET.ParseError, ValueError) as e:
            error = e
    raise RuntimeError(f"no usable drawing after 3 tries: {error}")


def shoot(content, out):
    """Renders a page in Chrome, which handles every image format, and saves it as webp."""
    with tempfile.TemporaryDirectory() as d:
        page, png = Path(d, "p.html"), Path(d, "p.png")
        page.write_text(f"<!doctype html><meta charset=utf-8><style>html,body{{margin:0;background:#f3f5f4;overflow:hidden}}img,svg{{display:block;width:{W}px;height:{H}px;object-fit:cover;object-position:top}}</style>{content}")
        # Chrome may not exit by itself after the screenshot
        p = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={d}/profile",
                              "--no-first-run", f"--window-size={W},{H}", "--force-device-scale-factor=2", f"--screenshot={png}", page.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if p.poll() is not None or (png.exists() and png.stat().st_size):
                    break
                time.sleep(0.2)
            time.sleep(0.3)
        finally:
            p.kill(); p.wait()
        if not png.exists():
            raise RuntimeError("Chrome made no screenshot")
        subprocess.run(["cwebp", "-quiet", "-q", "82", str(png), "-o", str(out)], check=True)


def small(out):
    """The version for the list, from the big one."""
    with tempfile.TemporaryDirectory() as d:
        png = Path(d, "p.png")
        subprocess.run(["dwebp", "-quiet", str(out), "-o", str(png)], check=True)
        subprocess.run(["cwebp", "-quiet", "-q", "80", "-resize", "320", "180", str(png), "-o", str(out.with_name(f"{out.stem}-s.webp"))], check=True)


def main():
    args = sys.argv[1:]
    check, redo = "--check" in args, args[args.index("--redo") + 1] if "--redo" in args else None
    old = json.loads(DATA.read_text()) if DATA.exists() else {}
    new, failed = {}, 0
    OUT.mkdir(parents=True, exist_ok=True)
    def save(d):
        DATA.write_text(json.dumps(dict(sorted(d.items())), indent=1) + "\n")
    for post in sorted((ROOT / "_posts").glob("*.md"), reverse=True):
        stem, text = post.stem, post.read_text()
        fm = re.match(r"---\n(.*?)\n---\n", text, re.S)
        body = text[fm.end():] if fm else text
        t = re.search(r"^title:\s*(.+)$", fm.group(1) if fm else "", re.M)
        title = html.unescape(t.group(1).strip().strip("\"'")) if t else stem
        src, out = first_image(body), OUT / f"{stem}.webp"
        file = ROOT / src.lstrip("/") if src and not re.match(r"\w+:", src) else None
        if src and not (file and file.is_file()):
            print(f"{stem}: can't read {src}, drawing instead", file=sys.stderr); src = file = None
        key = {"from": src, "sha": hashlib.sha256(file.read_bytes()).hexdigest()[:12]} if src else {"from": "drawing"}
        if out.exists() and old.get(stem) == key and not (redo and redo in stem):
            if not check and not out.with_name(f"{stem}-s.webp").exists():
                small(out)
            new[stem] = key; continue
        if check:
            print(f"missing: {stem} ({key['from']})"); failed += 1; continue
        try:
            shoot(f'<img src="{html.escape(file.as_uri())}">' if src else draw(title, body), out)
            small(out)
            new[stem] = key; print(f"{stem}: {key['from']}", flush=True); save({**old, **new})
        except Exception as e:  # the front page shows the post without a thumbnail
            print(f"{stem}: no thumbnail, {e}", file=sys.stderr); failed += 1
            if out.exists() and stem in old:
                new[stem] = old[stem]
    if not check:
        for f in OUT.glob("*.webp"):  # posts that were renamed or removed
            if re.sub(r"-s$", "", f.stem) not in new:
                f.unlink()
        if new != old:
            save(new)
    return failed


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
