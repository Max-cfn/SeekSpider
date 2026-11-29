"""Convert SeekSpider JSON/JSONL exports to a portable list of offers."""

import json
import argparse
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

HOSTS = {"au.seek.com", "seek.com.au", "www.seek.com.au"}
JOB_PATH = re.compile(r"^/job/([0-9]+)/?$")


def columns(row, *names):
    return next((str(row[name]).strip() for name in names
                 if isinstance(row.get(name), (str, int)) and str(row[name]).strip()), "")


def normalise(row):
    if not isinstance(row, dict):
        raise ValueError("Enregistrement d’offre attendu.")
    title = columns(row, "job_title", "JobTitle", "title")
    if not title:
        raise ValueError("Titre absent.")
    url = columns(row, "url", "Url", "URL")
    job_id = columns(row, "job_id", "Id", "id")
    if url:
        path = urlsplit(url)
        ref = JOB_PATH.fullmatch(path.path)
        if path.scheme not in {"https", "http"} or path.hostname not in HOSTS or not ref:
            raise ValueError("Lien d’annonce SEEK invalide.")
        if job_id and job_id != ref[1]:
            raise ValueError("L’identifiant de l’annonce ne correspond pas à son lien.")
        job_id = ref[1]
    if not re.fullmatch("[0-9]+", job_id):
        raise ValueError("Identifiant SEEK absent ou invalide.")
    location = list(dict.fromkeys(filter(None, (
        columns(row, "suburb", "Suburb"), columns(row, "area", "Area", "location"),
        columns(row, "region", "Region"),
    ))))
    return {
        "title": title,
        "description": columns(row, "job_description", "JobDescription", "description"),
        "company": columns(row, "business_name", "BusinessName", "company"),
        "location": ", ".join(location),
        "url": "https://au.seek.com/job/" + job_id,
        "published": columns(row, "posted_date", "PostedDate", "published"),
        "salary": columns(row, "pay_range", "PayRange", "salary"),
        "work_type": columns(row, "work_type", "WorkType"),
    }


def read_export(text, limit=300):
    text = text.lstrip("\ufeff").strip()
    if not text:
        raise ValueError("L’export SeekSpider est vide.")
    if text.startswith("["):
        records = enumerate(json.loads(text), 1)
    else:
        records = ((line_number, line) for line_number, line in enumerate(text.splitlines(), 1)
                   if line.strip())
    jobs, errors = {}, []
    for entry, (position, value) in enumerate(records):
        if entry >= limit:
            errors.append(f"Import limité aux {limit} premières entrées.")
            break
        try:
            row = normalise(json.loads(value) if isinstance(value, str) else value)
        except (ValueError, TypeError) as exc:
            errors.append(f"Entrée {position} · {exc}")
            continue
        former = jobs.get(row["url"])
        if former:
            row = {field: row[field] or former[field] for field in row}
            row["description"] = max((row["description"], former["description"]), key=len)
        jobs[row["url"]] = row
    return list(jobs.values()), errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="SeekSpider JSON or JSONL file")
    parser.add_argument("--limit", type=int, default=300, help="Maximum input records")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    rows, errors = read_export(args.input.read_text(encoding="utf-8-sig"), args.limit)
    for row in rows:
        print(json.dumps(row, ensure_ascii=True))
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
