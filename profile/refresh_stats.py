#!/usr/bin/env python3
"""Refresh the public-profile snapshot. Fail closed on incomplete or inconsistent data."""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
LOGIN = "SymbianDevAhmed"
API = "https://api.github.com"

def get(url, payload=None, token=None):
    headers = {"User-Agent": "SymbianDevAhmed-profile-refresh", "Accept": "application/json" if "api.github.com" in url else "text/html"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode() if payload is not None else None
    if data:
        headers["Content-Type"] = "application/json"
    with urlopen(Request(url, data=data, headers=headers), timeout=30) as response:
        return response.read().decode("utf-8")

def count_from_label(s):
    m = re.search(r"\b(No|[0-9,]+) contributions?\b", s, re.I)
    if not m:
        return None
    return 0 if m[1].lower() == "no" else int(m[1].replace(",", ""))

class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells = {}
        self.by_id = {}
        self.tips = {}
        self.tip = None
        self.text = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in {"td", "rect"} and a.get("data-date"):
            d = a["data-date"]
            date.fromisoformat(d)
            v = a.get("data-count")
            self.cells[d] = int(v) if v is not None else count_from_label(a.get("aria-label", ""))
            if a.get("id"):
                self.by_id[a["id"]] = d
        if tag == "tool-tip" and a.get("for"):
            self.tip = a["for"]
            self.tips[self.tip] = []
    def handle_data(self, data):
        self.text.append(data)
        if self.tip:
            self.tips[self.tip].append(data)
    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None
    def result(self):
        for id_, parts in self.tips.items():
            if id_ in self.by_id:
                v = count_from_label("".join(parts))
                if v is not None:
                    self.cells[self.by_id[id_]] = v
        m = re.search(r"([0-9,]+)\s+contributions?\s+in\s+the\s+last\s+year", " ".join(self.text), re.I)
        if not m:
            raise ValueError("Missing public contribution total")
        return self.cells, int(m[1].replace(",", ""))

def validate_calendar(days, total):
    if not days or not all(type(v) is int and v >= 0 for v in days.values()):
        raise ValueError("Missing contribution day values")
    start, end = min(map(date.fromisoformat, days)), max(map(date.fromisoformat, days))
    today = datetime.now(timezone.utc).date()
    if not 364 <= (end - start).days <= 371 or not today - timedelta(days=1) <= end <= today + timedelta(days=1):
        raise ValueError("Unexpected calendar window")
    expected = {(start + timedelta(days=i)).isoformat() for i in range((end-start).days+1)}
    if set(days) != expected or sum(days.values()) != total:
        raise ValueError("Incomplete or inconsistent contribution calendar")
    return start.isoformat(), end.isoformat(), {d: v for d, v in sorted(days.items()) if v}

def calendar():
    try:
        p = CalendarParser()
        p.feed(get(f"https://github.com/users/{LOGIN}/contributions"))
        days, total = p.result()
        return (*validate_calendar(days, total), total)
    except Exception as exc:
        print(f"Public calendar could not be validated ({type(exc).__name__}); trying the GitHub GraphQL API.")
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("No GraphQL token available; leaving last valid snapshot unchanged.")
    query = """query($login: String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    result = json.loads(get(API+"/graphql", {"query":query,"variables":{"login":LOGIN}}, token))
    if result.get("errors"):
        raise ValueError("GitHub GraphQL query failed")
    c = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = {d["date"]: d["contributionCount"] for w in c["weeks"] for d in w["contributionDays"]}
    return (*validate_calendar(days, c["totalContributions"]), c["totalContributions"])

def repositories():
    # Authenticate public REST reads to avoid shared-runner anonymous API rate limits.
    token = os.environ.get("GH_TOKEN")
    all_repos = []
    for page in range(1, 101):
        q = urlencode({"type":"owner","per_page":100,"page":page})
        batch = json.loads(get(f"{API}/users/{LOGIN}/repos?{q}", token=token))
        if not isinstance(batch, list):
            raise ValueError("Unexpected repository response")
        all_repos.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise ValueError("Repository pagination limit exceeded")
    profile = json.loads(get(f"{API}/users/{LOGIN}", token=token))
    if len({r["id"] for r in all_repos}) != len(all_repos) or len(all_repos) != profile["public_repos"]:
        raise ValueError("Public repository listing incomplete")
    owned = [{"name":r["name"],"language":r["language"],"stars":r["stargazers_count"]}
             for r in all_repos if not r["fork"] and not r["private"] and r["owner"]["login"].lower() == LOGIN.lower()]
    return profile, sorted(owned, key=lambda r:r["name"].lower())

def main():
    start, end, contributions, total = calendar()
    profile, repos = repositories()
    snapshot = {"date":end, "startDate":start, "profile":{"repositories":profile["public_repos"],"followers":profile["followers"],"contributions":total}, "repoSample":repos, "contributions":contributions}
    target = ROOT/"snapshot.json"
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    tmp.replace(target)
    print(f"Validated public snapshot: {total} contributions, {len(repos)} owned public non-fork repositories.")
if __name__ == "__main__":
    main()
