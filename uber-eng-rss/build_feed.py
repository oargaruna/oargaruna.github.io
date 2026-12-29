"""Build an RSS feed from the Uber engineering blog. Standard library only."""
import json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import format_datetime
from urllib.parse import unquote

BLOG = "https://www.uber.com/us/en/blog/engineering/"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "feed-builder/1.0", "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")

def find_posts(node):
    if isinstance(node, dict):
        if {"fullURL", "publishedAt", "title"} <= node.keys():
            yield node
        else:
            for v in node.values():
                yield from find_posts(v)
    elif isinstance(node, list):
        for v in node:
            yield from find_posts(v)

def extract(html):
    posts = {}
    for body in re.findall(r'<script[^>]*application/json[^>]*>(.*?)</script>', html, re.S):
        if "%22publishedAt%22" not in body:
            continue
        for p in find_posts(json.loads(unquote(body.strip()))):
            posts["https://" + p["fullURL"].removeprefix("https://")] = p
    return sorted(posts.items(), key=lambda kv: kv[1]["publishedAt"], reverse=True)

def build(posts):
    rss = ET.Element("rss", version="2.0")
    ch = ET.SubElement(rss, "channel")
    for k, v in (("title", "Uber Engineering (unofficial)"), ("link", BLOG),
                 ("description", "Unofficial feed of the Uber engineering blog")):
        ET.SubElement(ch, k).text = v
    for url, p in posts:
        it = ET.SubElement(ch, "item")
        ET.SubElement(it, "title").text = p["title"]
        ET.SubElement(it, "link").text = url
        ET.SubElement(it, "guid").text = url
        ET.SubElement(it, "pubDate").text = format_datetime(datetime.fromisoformat(p["publishedAt"].replace("Z", "+00:00")))
    ET.indent(rss)
    return ET.tostring(rss, encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    posts = extract(fetch(BLOG))
    if not posts:
        sys.exit("No posts found: the page layout has probably changed")
    with open(sys.argv[1], "wb") as f:
        f.write(build(posts))
    print(len(posts), "posts")
