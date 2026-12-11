#!/usr/bin/env python3
"""Parse public Coursera course syllabus & textbook mentions from HTML or URL."""
import argparse
import json
import re
import sys
import urllib.request


def fetch_html(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def parse_apollo_state(html: str) -> dict:
    m = re.search(r"window\.__APOLLO_STATE__\s*=\s*", html)
    if not m:
        raise ValueError("Could not locate window.__APOLLO_STATE__ in HTML.")
    obj, _ = json.JSONDecoder().raw_decode(html, m.end())
    return obj


def resolve_refs(obj: dict, refs) -> list[str]:
    out = []
    for r in refs or []:
        if isinstance(r, dict) and "__ref" in r:
            item = obj.get(r["__ref"], {})
            if item.get("name"):
                out.append(item["name"])
        elif isinstance(r, dict) and r.get("name"):
            out.append(r["name"])
    return out


def extract_course(obj: dict) -> dict:
    description = ""
    modules = []
    for _, v in obj.items():
        if not isinstance(v, dict):
            continue
        if v.get("__typename") == "DescriptionPage_CoursePage" and isinstance(
            v.get("description"), str
        ):
            description = v["description"]
        if v.get("__typename") == "DescriptionPage_WeeklyMaterial":
            modules.append(
                {
                    "name": (v.get("name") or "").strip(),
                    "description": (v.get("description") or "").strip(),
                    "lectures": resolve_refs(obj, v.get("lectures")),
                    "readings": resolve_refs(obj, v.get("supplements")),
                    "assessments": resolve_refs(obj, v.get("assessments")),
                }
            )
    textbook_lines = [
        line.strip()
        for line in description.splitlines()
        if re.search(r"textbook|reading|openstax|edition|resource|book", line, re.I)
    ]
    return {
        "description": description,
        "textbook_mentions": textbook_lines,
        "module_count": len(modules),
        "modules": modules,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract public Coursera course syllabus.")
    ap.add_argument("target", help="Coursera course URL (or dummy label if --html is used)")
    ap.add_argument("--html", help="Path to a previously fetched HTML file")
    ap.add_argument("--json", action="store_true", help="Output raw JSON")
    args = ap.parse_args()

    html = (
        open(args.html, encoding="utf-8", errors="ignore").read()
        if args.html
        else fetch_html(args.target)
    )
    data = extract_course(parse_apollo_state(html))

    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0

    print(f"Modules found: {data['module_count']}")
    if data["textbook_mentions"]:
        print("\n=== TEXTBOOK / READING MENTIONS ===")
        for line in data["textbook_mentions"]:
            print(f"- {line}")

    print("\n=== MODULES ===")
    for idx, mod in enumerate(data["modules"], 1):
        print(f"\nModule {idx}: {mod['name']}")
        print(f"  Lectures ({len(mod['lectures'])}): {mod['lectures']}")
        if mod["readings"]:
            print(f"  Readings ({len(mod['readings'])}): {mod['readings']}")
        if mod["assessments"]:
            print(f"  Assessments ({len(mod['assessments'])}): {mod['assessments']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
