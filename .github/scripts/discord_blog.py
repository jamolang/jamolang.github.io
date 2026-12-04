"""Posts new jamolang.online blog posts to Discord through a webhook. Run by .github/workflows/discord.yml.
With BEFORE and AFTER (commits), posts every blog page added between them. With TEST=1, posts the newest post."""
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

SITE = "https://jamolang.online"
LOGO = f"{SITE}/img/jamo_logo.png"


def added_posts(before, after):
    if not before or set(before) == {"0"}:
        return []
    names = subprocess.run(["git", "diff", "--name-only", "--diff-filter=A", before, after, "--", "blog/"],
                           capture_output=True, text=True, check=True).stdout.split()
    return [name for name in names if name.endswith(".html") and not name.endswith("index.html")]


def newest_post():
    index = Path("blog/index.html").read_text(encoding="utf-8")
    first = re.search(r'class="post-card" href="([^"]+)"', index)
    return [f"blog/{first.group(1)}"] if first else []


def read_post(path):
    page = Path(path).read_text(encoding="utf-8")
    title = html.unescape(re.search(r"<title>(.*?)</title>", page).group(1)).removesuffix(" - Jamo blog")
    summary = re.search(r'<meta name="description" content="(.*?)">', page)
    return title, html.unescape(summary.group(1)) if summary else ""


def message(path):
    title, summary = read_post(path)
    url = f"{SITE}/{path.removesuffix('.html')}"
    return {
        "username": "Jamo",
        "avatar_url": LOGO,
        "embeds": [{
            "author": {"name": "New on the Jamo blog"},
            "title": title,
            "url": url,
            "description": f"{summary}\n\n**Read it:** {url}",
            "color": 0x8B9BFF,
            "thumbnail": {"url": LOGO},
        }],
    }


def send(webhook, payload):
    request = urllib.request.Request(webhook, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "User-Agent": "jamo-blog-poster"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        return reply.status


def main():
    webhook = os.environ.get("DISCORD_WEBHOOK", "")
    if not webhook:
        print("No DISCORD_WEBHOOK secret, so nothing to post.")
        return
    posts = newest_post() if os.environ.get("TEST") == "1" else added_posts(os.environ.get("BEFORE", ""), os.environ.get("AFTER", "HEAD"))
    if not posts:
        print("No new blog posts.")
    for path in posts:
        status = send(webhook, message(path))
        print(f"Posted {path} to Discord ({status}).")
        if status >= 300:
            sys.exit(1)


if __name__ == "__main__":
    main()
