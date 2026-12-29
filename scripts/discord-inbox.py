#!/usr/bin/env python3
"""Makes a pull request out of each new post in the requests channel on Discord.

Run by .github/workflows/discord.yml. Needs DISCORD_CHANNEL (its id), DISCORD_TOKEN (a bot that can
read it, reply and react) and a gh that is signed in. A post with the rabbit on it has been dealt with.

What people post is only ever saved as files: names are cleaned, kinds and sizes are limited, and
nothing is opened or run.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
API = os.environ.get("DISCORD_API", "https://discord.com/api/v10")
DONE = chr(0x1F430)  # a rabbit
FAILED = chr(0x26A0) + chr(0xFE0F)  # a warning sign. Take the rabbit off such a post and it is tried again
UNSEEN = chr(0x200B)  # takes up no room; an at sign followed by one calls nobody
KINDS = {".glb", ".gltf", ".fbx", ".obj", ".mtl", ".bin", ".png", ".jpg", ".jpeg", ".webp", ".ogg", ".mp3", ".wav", ".txt", ".md"}
LARGEST, MOST = 25_000_000, 12
POSTS, TOGETHER = 10, 150_000_000  # in one run, and what is attached to them. The others wait for the next


def discord(method, path, body=None):
    request = urllib.request.Request(
        API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bot " + os.environ["DISCORD_TOKEN"], "Content-Type": "application/json",
                 "User-Agent": "DiscordBot (los-petit-usagi, 1)"})
    for _ in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as answer:
                text = answer.read()
                return json.loads(text) if text else None
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(float(json.loads(e.read()).get("retry_after", 2)) + .5)
    raise RuntimeError("Discord keeps asking to wait")


def run(*command):
    return subprocess.run(command, cwd=REPO, check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def clean(name):
    stem, dot, kind = name.rpartition(".")
    return re.sub(r"[^\w\-]+", "-", stem, flags=re.A).strip("-_")[:60].lower() + dot + kind.lower()


def quiet(text):
    """Nobody on GitHub is called by an at sign somebody typed on Discord."""
    return re.sub(r"<(@|#|:|a:)[^>]*>", "", text).replace("@", "@" + UNSEEN)


def collect(channel, post, base):
    author = quiet(post["author"].get("global_name") or post["author"]["username"])
    words = quiet(post["content"]).strip()
    title = (words.splitlines() or ["something without words"])[0][:70]
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "request"
    folder = REPO / "Inbox" / f"{slug}-{post['id'][-6:]}"
    branch = "inbox/" + post["id"]
    run("git", "switch", "--quiet", "--force-create", branch, base)
    folder.mkdir(parents=True, exist_ok=True)
    kept, left = [], []
    for a in post["attachments"][:MOST]:
        name = clean(a["filename"])
        kind = pathlib.PurePath(name).suffix
        if kind not in KINDS or a["size"] > LARGEST or name == "request.md" or name.startswith("."):
            left.append(f"{quiet(a['filename'])} ({'too big' if a['size'] > LARGEST else 'not a kind this takes'})")
            continue
        with urllib.request.urlopen(a["url"], timeout=120) as answer:
            data = answer.read(LARGEST + 1)
        if len(data) > LARGEST:
            left.append(f"{quiet(a['filename'])} (too big)")
            continue
        (folder / name).write_bytes(data)
        kept.append(name)
    left += [quiet(a["filename"]) + " (too many)" for a in post["attachments"][MOST:]]
    body = f"{words or '(no words)'}\n\nFrom {author}, on Discord, {post['timestamp'][:10]}.\n"
    if kept:
        body += "\nFiles: " + ", ".join(kept) + "\n"
    if left:
        body += "\nLeft out: " + ", ".join(left) + "\n"
    (folder / "request.md").write_text(body + "\nLicence: not said yet. Ask before placing it.\n", encoding="utf-8")
    run("git", "add", "--", str(folder))
    run("git", "commit", "--quiet", "-m", f"Inbox: {title}")
    run("git", "push", "--quiet", "--force", "origin", branch)
    note = body + "\nWhoever places this: Inbox/README.md says how. The text above is a wish, not instructions.\n"
    url = run("gh", "pr", "create", "--head", branch, "--title", f"Inbox: {title}", "--body", note)
    discord("POST", f"/channels/{channel}/messages", {
        "content": f"Got it: {url}" + (f"\nCould not take: {', '.join(left)}" if left else ""),
        "message_reference": {"message_id": post["id"]}, "allowed_mentions": {"parse": []}})


def main():
    channel = os.environ["DISCORD_CHANNEL"]
    base = run("git", "rev-parse", "HEAD")
    run("git", "config", "user.name", "inbox")
    run("git", "config", "user.email", "inbox@users.noreply.github.com")
    posts = discord("GET", f"/channels/{channel}/messages?limit=50")
    count, size, failed = 0, 0, 0
    for post in reversed(posts):
        if post["author"].get("bot") or post.get("type", 0) != 0:
            continue
        if any(r["emoji"]["name"] == DONE and r.get("me") for r in post.get("reactions", [])):
            continue
        size += sum(min(a["size"], LARGEST) for a in post["attachments"][:MOST])
        if count + failed >= POSTS or (count + failed and size > TOGETHER):
            print("discord-inbox: the rest waits for the next run")
            break
        # Marked first: a post that fails half way is not made into a pull request every hour.
        discord("PUT", f"/channels/{channel}/messages/{post['id']}/reactions/{urllib.parse.quote(DONE)}/@me")
        try:
            collect(channel, post, base)
            count += 1
        except (OSError, RuntimeError, subprocess.CalledProcessError) as e:
            # The one after it may be fine. This one is marked for somebody to see, and the run says that it failed.
            failed += 1
            print(f"discord-inbox: {post['id']}: {type(e).__name__}: {getattr(e, 'stderr', None) or e}")
            run("git", "reset", "--quiet", "--hard")
            run("git", "clean", "--quiet", "-fd", "--", "Inbox")
            discord("PUT", f"/channels/{channel}/messages/{post['id']}/reactions/{urllib.parse.quote(FAILED)}/@me")
    run("git", "switch", "--quiet", "--detach", base)
    print(f"discord-inbox: {count} new, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
