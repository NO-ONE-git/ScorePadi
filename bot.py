"""ScorePadi bot: collects JAMB and WAEC headlines into site/news.json."""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

# Add more topics here, e.g. "NECO": "NECO exam Nigeria"
TOPICS = {
    "JAMB": "JAMB UTME Nigeria",
    "WAEC": "WAEC WASSCE Nigeria",
}
LIMIT = 60  # newest stories kept per topic


def parse(xml_bytes, topic):
    items = []
    for node in ET.fromstring(xml_bytes).iter("item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        source = (node.findtext("source") or "").strip()
        if not title or not link.startswith("https://"):
            continue
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        try:
            date = parsedate_to_datetime(node.findtext("pubDate")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        items.append({"topic": topic, "title": title, "link": link,
                      "source": source, "date": date.isoformat()})
    items.sort(key=lambda i: i["date"], reverse=True)
    return items[:LIMIT]


def fetch(query):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": "en-NG", "gl": "NG", "ceid": "NG:en"})
    request = urllib.request.Request(url, headers={"User-Agent": "ScorePadi/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


API = "https://dev.aloc.com.ng/api/v1/questions"
SUBJECTS = {  # site name -> API name (check these in your ALOC dashboard)
    "English": "english-language",
    "Mathematics": "mathematics",
    "Physics": "physics",
    "Chemistry": "chemistry",
}
PAGES = 3  # requests per subject per run; each one uses API credits


def clean(text):
    text = str(text or "")
    text = re.sub(r"<sup>(.*?)</sup>", r"^(\1)", text, flags=re.I | re.S)
    text = re.sub(r"<sub>(.*?)</sub>", r"_(\1)", text, flags=re.I | re.S)
    text = re.sub(r"</?(p|br|b|i|u|em|strong|span|div)\b[^>]*>", " ", text, flags=re.I)
    return " ".join(html.unescape(text).split())


def question(raw, subject):
    """Turn one API record into our format, or None if it is unusable."""
    options = raw.get("options") or raw.get("option") or {}
    options = {str(k).upper(): clean(v) for k, v in options.items() if clean(v)}
    text = clean(raw.get("text") or raw.get("question"))
    answer = str(raw.get("correctAnswer") or raw.get("answer") or "").strip().upper()
    if not text or len(options) < 2 or answer not in options:
        return None
    image = str(raw.get("imageUrl") or raw.get("image") or "")
    return {"subject": subject, "exam": str(raw.get("examType") or raw.get("examtype") or "").upper(),
            "year": str(raw.get("year") or ""), "text": text,
            "options": dict(sorted(options.items())), "answer": answer,
            "image": image if image.startswith("https://") else ""}


def collect_questions(key):
    path = Path(__file__).parent / "site" / "questions.json"
    bank = json.loads(path.read_text(encoding="utf-8"))
    seen = {(q["subject"], q["text"].lower()) for q in bank}
    added = 0
    for subject, slug in SUBJECTS.items():
        cursor = None
        for _ in range(PAGES):
            params = {"subject": slug, "limit": 20}
            if cursor:
                params["cursor"] = cursor
            request = urllib.request.Request(
                API + "?" + urllib.parse.urlencode(params),
                headers={"X-API-Key": key, "User-Agent": "ScorePadi/1.0"})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    reply = json.load(response)
            except Exception as error:
                print(f"{subject}: failed ({error})")
                break
            for raw in reply.get("data", []):
                item = question(raw, subject)
                if item and (subject, item["text"].lower()) not in seen:
                    seen.add((subject, item["text"].lower()))
                    bank.append(item)
                    added += 1
            page = reply.get("pagination") or {}
            cursor = page.get("nextCursor")
            if not page.get("hasMore") or not cursor:
                break
        print(f"{subject}: {sum(q['subject'] == subject for q in bank)} questions")
    path.write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Added {added} new questions")
    if not added:
        sys.exit("No new questions. Check the key, subject names and credits above.")


def main():
    stories, seen = [], set()
    for topic, query in TOPICS.items():
        try:
            found = parse(fetch(query), topic)
        except Exception as error:
            print(f"{topic}: failed ({error})")
            continue
        print(f"{topic}: {len(found)} stories")
        for story in found:
            key = story["title"].lower()
            if key not in seen:
                seen.add(key)
                stories.append(story)
    if not stories:
        sys.exit("No stories fetched; keeping the last published site.")
    stories.sort(key=lambda s: s["date"], reverse=True)
    data = {"updated": datetime.now(timezone.utc).isoformat(), "stories": stories}
    out = Path(__file__).parent / "site" / "news.json"
    out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["questions"]:
        key = os.environ.get("ALOC_API_KEY")
        if not key:
            sys.exit("Add the ALOC_API_KEY secret first.")
        collect_questions(key)
    else:
        main()
