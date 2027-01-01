#!/usr/bin/env python3
"""check-links.py  v1.1  2027-01-01
Opens every outside source on the References pages and says which ones are dead.

Why it exists: the first check of the References pages used saved copies of some
pages, so a leaflet that had already been taken down still looked fine. This
script asks each website directly, every time it runs. It keeps no saved copies.

Run it (Python 3.9 or later, nothing to install):
  python3 tools/check-links.py                  the References pages
  python3 tools/check-links.py --all            every page in this repo as well
  python3 tools/check-links.py --all ../other   more repos beside this one
  python3 tools/check-links.py --only uhcw      only addresses holding this text

Results go to reference_link_check.csv (change with --out). link_result is one of:
  ok        the page opened
  dead      not found (404 or 410) three times in a row, no such website, or
            the page says "not found"
  moved     the old address now lands on a home page or on an unrelated page
  review    the page opened, but its title doesn't look like the cited one
  doi_ok    the DOI is registered and its title matches the citation, but the
            publisher's page turned the script away
  blocked   the site turned the script away or timed out. Not proof of a dead
            link: open it in a browser, then note it in tools/links-opened-by-hand.csv
  by_hand   blocked here, and opened in a browser on the date in that file

Exit code 1 when a link is dead or moved, so the check on a pull request fails.
"""
import argparse, collections, concurrent.futures as cf, csv, datetime, glob, html, http.cookiejar
import json, os, re, ssl, sys, threading, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = "Mozilla/5.0 (compatible; reference-link-check/1.0; checks that cited sources still open)"
OWN = {"michaelnocito.github.io", "mnocito.itch.io", "michaelnocito.gumroad.com"}
SKIP = re.compile(r"^(fonts\.(googleapis|gstatic)\.com|www\.googletagmanager\.com|localhost|.*example\..*|yourname\.github\.io)$")
GONE = re.compile(r"\b(404|410)\b|page (was |is |has )?(not|no longer|can.?t be|cannot be|could not be|couldn.?t be) (found|available|exist)|not found|page unavailable|no longer exists|doesn.?t exist|page missing", re.I)
WALL = re.compile(r"just a moment|attention required|access denied|are you a robot|captcha|verify you are|human verification|security check|request rejected|pardon our interruption|client challenge|checking your browser|bot verification|validate user", re.I)
STOP = set("the a an of and for in on to with from by at is are be or as your you how what why its it this that into vs home page pdf www com org nhs trust foundation university hospital hospitals".split())
FIELDS = ["source_id", "listed_on", "address", "link_result", "http_status", "final_address", "found_title", "is_title_match", "note", "tested_at"]


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP}


def plain(markup):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def collect(roots, everything):
    """address -> {ids, pages, cite}"""
    found = collections.OrderedDict()

    def add(address, page, source_id="", cite=""):
        address = html.unescape(address).replace("\\/", "/")
        host = urllib.parse.urlsplit(address).hostname or ""
        if not host or host in OWN or SKIP.match(host):
            return
        entry = found.setdefault(address, {"ids": [], "pages": [], "cite": ""})
        if source_id and source_id not in entry["ids"]:
            entry["ids"].append(source_id)
        if page not in entry["pages"]:
            entry["pages"].append(page)
        if len(cite) > len(entry["cite"]):
            entry["cite"] = cite

    for path in sorted(glob.glob(os.path.join(HERE, "references", "**", "index.html"), recursive=True)):
        page = os.path.relpath(path, HERE)
        text = open(path, encoding="utf8").read()
        for item in re.finditer(r'<li id="([^"]+)"[^>]*>(.*?)</li>', text, re.S):
            body = item[2].split('<span class="cited">')[0]
            cite = plain(body)
            for link in re.finditer(r'href="(https?://[^"]+)"', body):
                add(link[1], page, item[1], cite)
        data = re.search(r"window\.REFS\s*=\s*", text)
        for ref in json.JSONDecoder().raw_decode(text, data.end())[0] if data else []:
            for address in re.findall(r"https?://\S+", ref["t"]):
                add(address.rstrip(".,;]"), page, ref["i"], ref["t"])
    if everything:
        for root in [HERE] + roots:
            for path in sorted(glob.glob(os.path.join(root, "**", "*.html"), recursive=True)):
                page = os.path.join(os.path.basename(root), os.path.relpath(path, root))
                if "/references/" in page or "Archive" in page:
                    continue
                text = open(path, encoding="utf8", errors="replace").read()
                for link in re.finditer(r'href=\\?["\'](https?://[^"\'\\<>\s$]+)', text):
                    add(link[1], page)
    return found


host_slots = collections.defaultdict(lambda: threading.Semaphore(2))
host_slots["doi.org"] = threading.Semaphore(12)


def fetch(address, limit=600000):
    """Ask the website itself. Returns status, final address, content type, first bytes."""
    split = urllib.parse.urlsplit(address)
    safe = urllib.parse.urlunsplit((split.scheme, split.netloc, urllib.parse.quote(split.path, safe="/%:@!$&'()*+,;=~-._"),
                                    urllib.parse.quote(split.query, safe="/%:@!$&'()*+,;=~-._?"), ""))
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    ask = urllib.request.Request(safe, headers={"User-Agent": AGENT, "Accept": "text/html,application/pdf,application/json,*/*;q=0.8",
                                                "Accept-Language": "en-US,en;q=0.9", "Cache-Control": "no-cache"})
    with host_slots[split.hostname]:
        time.sleep(0.3)
        try:
            with opener.open(ask, timeout=25) as reply:
                return reply.status, reply.geturl(), reply.headers.get("Content-Type", ""), reply.read(limit)
        except urllib.error.HTTPError as error:
            body = b""
            try:
                body = error.read(60000)
            except Exception:
                pass
            return error.code, error.geturl() or address, error.headers.get("Content-Type", "") if error.headers else "", body


def look(address):
    """Some sites (Apple's guides, Jan 1, 2027) now and then say 404 for a page that is there, so a
    404 or 410 only counts when three tries agree. A page that is really gone still fails."""
    problem = ""
    for wait in (0, 4, 12):
        time.sleep(wait)
        try:
            answer = fetch(address)
            if (answer[0] in (429, 500, 502, 503, 504) and not wait) or (answer[0] in (404, 410) and wait < 12):
                continue
            return answer, ""
        except Exception as error:
            problem = f"{type(error).__name__}: {getattr(error, 'reason', error)}"
    return None, problem


def doi_record(address):
    """Title registered for a DOI, or '' when there is none, or None when it couldn't be read."""
    doi = urllib.parse.unquote(address.split("doi.org/", 1)[1])
    path = urllib.parse.quote(doi, safe="/")
    try:
        status, _, _, body = fetch("https://doi.org/api/handles/" + path)
        if status == 404:
            return ""
        if json.loads(body).get("responseCode") != 1:
            return ""
    except Exception:
        return None
    for api, dig in (("https://api.crossref.org/works/", lambda d: d["message"]["title"][0]),
                     ("https://api.datacite.org/dois/", lambda d: d["data"]["attributes"]["titles"][0]["title"])):
        for wait in (0, 3, 8):
            time.sleep(wait)
            try:
                status, _, _, body = fetch(api + urllib.parse.quote(doi, safe=""), 3000000)
                if status == 200:
                    return plain(dig(json.loads(body)))
                if status == 404:
                    break
            except Exception:
                pass
    return None


def test(address, entry):
    row = dict.fromkeys(FIELDS, "")
    row.update(source_id="; ".join(entry["ids"][:6]), listed_on="; ".join(entry["pages"][:6]), address=address,
               tested_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
    cited = words(entry["cite"].replace(address, ""))
    is_doi = "://doi.org/" in address
    registered = doi_record(address) if is_doi else None
    if is_doi and registered == "":
        row.update(link_result="dead", note="This DOI is not registered")
        return row
    answer, problem = look(address)
    if registered:
        share = len(words(registered) & cited) / max(1, len(words(registered)))
        row["is_title_match"] = str(share >= 0.6 or not cited).lower()
        row["found_title"] = registered
        row["note"] = "Title from the DOI record"
    if answer is None:
        no_site = re.search(r"Name or service not known|No address associated|nodename nor servname", problem)
        row.update(link_result="dead" if no_site else "blocked", note=(row["note"] + ". " if row["note"] else "") + problem[:160])
    else:
        status, final, kind, body = answer
        is_pdf = body[:1024].lstrip()[:5] == b"%PDF-"
        text = "" if is_pdf else body.decode("utf8", "replace")
        title = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
        title = plain(title[1])[:200] if title else ""
        head = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S | re.I)
        head = plain(head[1])[:200] if head else ""
        row.update(http_status=status, final_address=final)
        if not registered:
            row["found_title"] = "(PDF file)" if is_pdf else (title or head)
        start, end = urllib.parse.urlsplit(address), urllib.parse.urlsplit(final)
        if status in (404, 410):
            row["link_result"] = "dead"
        elif status >= 400 or WALL.search(title):
            row["link_result"] = "doi_ok" if registered and row["is_title_match"] == "true" else "blocked"
        elif not is_pdf and (GONE.search(title) or GONE.search(head)):
            row.update(link_result="dead", note="The page loads but says it was not found")
        elif address.lower().split("?")[0].endswith(".pdf") and not is_pdf:
            row.update(link_result="moved", note="Cited as a PDF, opens a web page")
        elif len(start.path.strip("/")) > 3 and not end.path.strip("/") and not end.query:
            row.update(link_result="moved", note="Lands on a home page")
        else:
            row["link_result"] = "ok"
            if cited and not registered and not is_pdf:
                body_words = words(plain(re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S | re.I))[:6000])
                shown = words(title) | words(head)
                share = max(len(words(t) & cited) / max(1, len(words(t))) for t in (title, head)) if shown else 0
                row["is_title_match"] = str(share >= 0.5).lower()
                if share < 0.5:
                    row.update(link_result="review", note="Page title differs from the citation")
            if registered and row["is_title_match"] == "false":
                row["link_result"] = "review"
    return row


def main():
    ask = argparse.ArgumentParser(description="Open every outside source and report dead links.")
    ask.add_argument("roots", nargs="*")
    ask.add_argument("--all", action="store_true")
    ask.add_argument("--only", default="")
    ask.add_argument("--out", default="reference_link_check.csv")
    args = ask.parse_args()
    found = {a: e for a, e in collect([os.path.abspath(r) for r in args.roots], args.all).items() if args.only.lower() in a.lower()}
    by_hand = {}
    hand_file = os.path.join(HERE, "tools", "links-opened-by-hand.csv")
    if os.path.exists(hand_file):
        for row in csv.DictReader(open(hand_file, encoding="utf8")):
            by_hand[row["address"]] = row
    print(f"Opening {len(found)} outside links...", flush=True)
    rows = []
    with cf.ThreadPoolExecutor(32) as pool:
        for row in pool.map(lambda pair: test(*pair), found.items()):
            hand = by_hand.get(row["address"])
            if hand and row["link_result"] in ("blocked", "review"):
                row["link_result"] = "by_hand"
                row["note"] = f"Opened in a browser on {hand['opened_on']}: {hand['title_seen']}"
            rows.append(row)
    with open(args.out, "w", encoding="utf8", newline="") as out:
        sheet = csv.DictWriter(out, FIELDS)
        sheet.writeheader()
        sheet.writerows(rows)
    count = collections.Counter(r["link_result"] for r in rows)
    print("Results: " + ", ".join(f"{count[k]} {k}" for k in ("ok", "doi_ok", "by_hand", "blocked", "review", "moved", "dead")))
    for kind in ("dead", "moved", "review", "blocked"):
        for r in rows:
            if r["link_result"] == kind:
                print(f"{kind.upper():8} {r['http_status'] or '-'} {r['address']}\n         {r['source_id']} | {r['found_title'][:90]} | {r['note']}")
    sys.exit(1 if count["dead"] + count["moved"] else 0)


if __name__ == "__main__":
    main()
