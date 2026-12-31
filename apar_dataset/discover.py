from __future__ import annotations

import csv
import os
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
import json


DEFAULT_QUERIES: tuple[str, ...] = (
    "openapi-typescript language:TypeScript",
    "openapi-generator typescript language:TypeScript",
    "orval openapi language:TypeScript",
    "swagger-typescript-api language:TypeScript",
    "openapi.yaml typescript",
)


@dataclass
class CandidateRepo:
    full_name: str
    html_url: str
    clone_url: str
    default_branch: str
    stars: int
    forks: int
    open_issues: int
    archived: bool
    fork: bool
    size_kb: int
    pushed_at: str
    updated_at: str
    license_spdx: str
    language: str
    topics: str
    matched_queries: str
    description: str


def _github_get_json(url: str, token: str | None, timeout: int = 30) -> tuple[dict, dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "apar-dataset-discover/0.1",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = Request(url, headers=headers)
    try:
        with urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return payload, resp_headers
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API HTTP {exc.code} for {url}: {body[:300]}") from exc
    except URLError as exc:
        raise RuntimeError(f"Network error for {url}: {exc.reason}") from exc


def _respect_rate_limit(headers: dict, min_sleep: float = 1.0) -> None:
    remaining = headers.get("x-ratelimit-remaining")
    reset = headers.get("x-ratelimit-reset")
    if remaining is not None and remaining.isdigit() and int(remaining) <= 1 and reset and reset.isdigit():
        wait_sec = max(0.0, int(reset) - time.time()) + 1.0
        time.sleep(min(wait_sec, 65.0))
    else:
        time.sleep(min_sleep)


def discover_candidates(
    queries: Iterable[str] = DEFAULT_QUERIES,
    target_count: int = 200,
    per_page: int = 50,
    sort: str = "updated",
    token: str | None = None,
    include_archived: bool = False,
    include_forks: bool = False,
) -> list[CandidateRepo]:
    token = token or os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    per_page = max(1, min(per_page, 100))

    repos_by_name: dict[str, CandidateRepo] = {}
    query_hits: dict[str, set[str]] = {}

    for raw_query in queries:
        query = raw_query.strip()
        if not query:
            continue

        page = 1
        while len(repos_by_name) < target_count and page <= 5:
            encoded_q = quote(query)
            url = (
                f"https://api.github.com/search/repositories"
                f"?q={encoded_q}&sort={quote(sort)}&order=desc&per_page={per_page}&page={page}"
            )
            data, headers = _github_get_json(url, token=token)
            items = data.get("items") or []
            if not items:
                break

            for item in items:
                archived = bool(item.get("archived"))
                is_fork = bool(item.get("fork"))
                if not include_archived and archived:
                    continue
                if not include_forks and is_fork:
                    continue

                full_name = item.get("full_name", "")
                if not full_name:
                    continue

                query_hits.setdefault(full_name, set()).add(query)

                license_info = item.get("license") or {}
                topics = item.get("topics") or []

                repos_by_name[full_name] = CandidateRepo(
                    full_name=full_name,
                    html_url=item.get("html_url", ""),
                    clone_url=item.get("clone_url", ""),
                    default_branch=item.get("default_branch", "main"),
                    stars=int(item.get("stargazers_count") or 0),
                    forks=int(item.get("forks_count") or 0),
                    open_issues=int(item.get("open_issues_count") or 0),
                    archived=archived,
                    fork=is_fork,
                    size_kb=int(item.get("size") or 0),
                    pushed_at=item.get("pushed_at", ""),
                    updated_at=item.get("updated_at", ""),
                    license_spdx=(license_info.get("spdx_id") or license_info.get("key") or ""),
                    language=item.get("language") or "",
                    topics="|".join(topics),
                    matched_queries="|".join(sorted(query_hits[full_name])),
                    description=(item.get("description") or "").replace("\r", " ").replace("\n", " ").strip(),
                )

                if len(repos_by_name) >= target_count:
                    break

            _respect_rate_limit(headers, min_sleep=2.2 if token else 6.5)

            total_count = int(data.get("total_count") or 0)
            if page * per_page >= min(total_count, 1000):
                break
            page += 1

    # به‌روزرسانی ستون matched_queries برای مواردی که در چند کوئری آمده‌اند
    results: list[CandidateRepo] = []
    for full_name, repo in repos_by_name.items():
        repo.matched_queries = "|".join(sorted(query_hits.get(full_name, set())))
        results.append(repo)

    results.sort(key=lambda r: (r.stars, r.pushed_at), reverse=True)
    return results[:target_count]


def write_candidates_csv(repos: Iterable[CandidateRepo], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [f.name for f in CandidateRepo.__dataclass_fields__.values()]

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for repo in repos:
            writer.writerow(asdict(repo))

    return output_path