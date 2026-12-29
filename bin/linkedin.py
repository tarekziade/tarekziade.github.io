#!/usr/bin/env python3
"""Links posts to the LinkedIn posts that promote them (_data/linkedin.json), for the badge at the top right of a post.

    bin/linkedin.py add POST URL [LIKES]   POST is a part of the file name in _posts
    bin/linkedin.py likes POST LIKES       update the count
    bin/linkedin.py import Shares.csv      find past ones in LinkedIn's data export
                                           (Settings > Data privacy > Get a copy of your data)

LinkedIn offers no API for the likes of a personal post and forbids scraping, so the count is typed in.
"""
import csv, datetime as dt, http.client, json, re, sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "_data/linkedin.json"
POSTS = sorted(p.stem for p in (ROOT / "_posts").glob("*.md"))


def find(part):
    hits = [s for s in POSTS if part in s]
    if len(hits) != 1:
        sys.exit(f"{part!r} matches {len(hits)} posts: {', '.join(hits) or 'none'}")
    return hits[0]


def number(n):
    if not re.fullmatch(r"\d+", n):
        sys.exit(f"not a number of likes: {n}")
    return int(n)


def link(u):
    if u.startswith("https://lnkd.in/"):  # the share button's short link: keep the real address, without its tracking codes
        c = http.client.HTTPSConnection("lnkd.in", timeout=10)
        c.request("HEAD", u[len("https://lnkd.in"):])
        u = c.getresponse().getheader("Location") or u
    u = unquote(u).split("?")[0]
    if not re.match(r"https://([a-z]+\.)?linkedin\.com/", u):
        sys.exit(f"not a LinkedIn address: {u}")
    return u


def norm(t):
    return re.sub(r"\W+", " ", t.lower()).strip()


def main(a):
    data = json.loads(DATA.read_text()) if DATA.exists() else {}
    if len(a) in (3, 4) and a[0] == "add":
        s = find(a[1]); data[s] = {"url": link(a[2])}
        if len(a) == 4:
            data[s]["likes"] = number(a[3])
        print(s, data[s])
    elif len(a) == 3 and a[0] == "likes":
        s = find(a[1])
        if s not in data:
            sys.exit(f"no LinkedIn post for {s} yet: use add")
        data[s]["likes"] = number(a[2]); print(s, data[s])
    elif len(a) == 2 and a[0] == "import":
        with open(a[1], encoding="utf-8-sig", newline="") as f:
            rows = sorted((r for r in csv.DictReader(f) if r.get("ShareLink")), key=lambda r: r["Date"])
        for s in POSTS:
            if s in data:
                continue
            title = re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", (ROOT / "_posts" / f"{s}.md").read_text(), re.M).group(1)
            day = dt.date.fromisoformat(s[:10]); near = []
            for r in rows:
                text = unquote(" ".join(r.get(k) or "" for k in ("ShareCommentary", "SharedUrl", "MediaUrl")))
                late = (dt.date.fromisoformat(r["Date"][:10]) - day).days
                if s[11:] in text or norm(title) in norm(text):
                    data[s] = {"url": link(r["ShareLink"])}; print(f"found  {s}  {data[s]['url']}"); break
                if 0 <= late <= 4 and "lnkd.in" in text:  # shortened link: he decides
                    near.append(r)
            else:
                print(f"none   {s}")
                for r in near:
                    print(f"       maybe {r['Date'][:10]} {link(r['ShareLink'])}  {' '.join(r['ShareCommentary'].split())[:80]}")
    else:
        sys.exit(__doc__)
    DATA.write_text(json.dumps(dict(sorted(data.items())), indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
