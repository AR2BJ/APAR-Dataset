from __future__ import annotations

import csv
import json
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


SPEC_PATTERN = re.compile(r"(openapi|swagger|api-spec).*\.(ya?ml|json)$", re.IGNORECASE)
GENERATED_PATTERN = re.compile(r"(generated|schema|client|sdk|types).*\.ts$", re.IGNORECASE)
GENERATOR_KEYS = ("openapi", "swagger", "orval", "generate", "codegen")


@dataclass
class SpecCommitRow:
    repo_full_name: str
    repo_dir: str
    commit_sha: str
    commit_date: str
    subject: str
    spec_files: str
    generated_files: str


@dataclass
class ScenarioCandidateRow:
    scenario_id: str
    repo_full_name: str
    repo_dir: str
    head_sha: str
    spec_files_found: str
    generator_scripts: str
    spec_commit_count: int
    split: str  # dev | test
    status: str  # ready_for_oasdiff | needs_spec_or_generator | no_git_history
    synthetic: bool


def _git_log_name_status(repo_dir: Path, max_commits: int = 500) -> list[tuple[str, str, str, list[str]]]:
    cmd = [
        "git",
        "log",
        f"-n{max_commits}",
        "--name-only",
        "--pretty=format:%H%x09%cI%x09%s",
    ]
    res = subprocess.run(cmd, cwd=str(repo_dir), capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        return []

    commits: list[tuple[str, str, str, list[str]]] = []
    cur_sha = ""
    cur_date = ""
    cur_subj = ""
    cur_files: list[str] = []

    for line in res.stdout.splitlines():
        if "\t" in line and len(line.split("\t")[0]) == 40:
            if cur_sha:
                commits.append((cur_sha, cur_date, cur_subj, cur_files))
            parts = line.split("\t", 2)
            cur_sha = parts[0].strip()
            cur_date = parts[1].strip() if len(parts) > 1 else ""
            cur_subj = parts[2].strip() if len(parts) > 2 else ""
            cur_files = []
        elif line.strip():
            cur_files.append(line.strip())

    if cur_sha:
        commits.append((cur_sha, cur_date, cur_subj, cur_files))
    return commits


def _detect_generator_scripts(repo_dir: Path) -> list[str]:
    pkg_path = repo_dir / "package.json"
    if not pkg_path.exists():
        return []
    try:
        pkg = json.loads(pkg_path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return []
    scripts = pkg.get("scripts") or {}
    matched: list[str] = []
    for name, cmd in scripts.items():
        blob = f"{name} {cmd}".lower()
        if any(k in blob for k in GENERATOR_KEYS):
            matched.append(f"{name}:{cmd}")
    return matched


def _detect_spec_files(repo_dir: Path) -> list[str]:
    found: list[str] = []
    for p in repo_dir.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(repo_dir).as_posix()
        if "node_modules/" in rel or ".git/" in rel:
            continue
        if SPEC_PATTERN.search(rel):
            found.append(rel)
        if len(found) >= 25:
            break
    return found


def scan_frozen_repos(
    manifest_path: Path,
    commits_out: Path,
    scenarios_out: Path,
    dev_count: int = 10,
    max_commits_per_repo: int = 500,
) -> tuple[list[SpecCommitRow], list[ScenarioCandidateRow]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("entries", [])

    commit_rows: list[SpecCommitRow] = []
    scenario_rows: list[ScenarioCandidateRow] = []

    valid_idx = 0
    for entry in entries:
        if entry.get("status") == "failed":
            continue
        full_name = entry.get("full_name", "")
        repo_dir = Path(entry.get("repo_dir", ""))
        head_sha = entry.get("head_sha", "")

        if not repo_dir.exists():
            continue

        spec_files = _detect_spec_files(repo_dir)
        gen_scripts = _detect_generator_scripts(repo_dir)
        commits = _git_log_name_status(repo_dir, max_commits=max_commits_per_repo)

        repo_spec_commits = 0
        for sha, cdate, subj, files in commits:
            matched_specs = [f for f in files if SPEC_PATTERN.search(f)]
            matched_gens = [f for f in files if GENERATED_PATTERN.search(f)]
            if matched_specs or matched_gens:
                repo_spec_commits += 1
                commit_rows.append(
                    SpecCommitRow(
                        repo_full_name=full_name,
                        repo_dir=str(repo_dir),
                        commit_sha=sha,
                        commit_date=cdate,
                        subject=subj[:200],
                        spec_files="|".join(matched_specs[:10]),
                        generated_files="|".join(matched_gens[:10]),
                    )
                )

        status = (
            "ready_for_oasdiff"
            if (spec_files and gen_scripts and repo_spec_commits > 0)
            else "needs_spec_or_generator"
        )
        split = "dev" if valid_idx < dev_count else "test"
        valid_idx += 1

        safe_id = f"{full_name.replace('/', '__')}-{valid_idx:03d}"
        scenario_rows.append(
            ScenarioCandidateRow(
                scenario_id=safe_id,
                repo_full_name=full_name,
                repo_dir=str(repo_dir),
                head_sha=head_sha,
                spec_files_found="|".join(spec_files[:10]),
                generator_scripts="|".join(gen_scripts[:5]),
                spec_commit_count=repo_spec_commits,
                split=split,
                status=status,
                synthetic=False,
            )
        )

    commits_out.parent.mkdir(parents=True, exist_ok=True)
    scenarios_out.parent.mkdir(parents=True, exist_ok=True)

    with commits_out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[fn.name for fn in SpecCommitRow.__dataclass_fields__.values()])
        writer.writeheader()
        for r in commit_rows:
            writer.writerow(asdict(r))

    with scenarios_out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[fn.name for fn in ScenarioCandidateRow.__dataclass_fields__.values()])
        writer.writeheader()
        for r in scenario_rows:
            writer.writerow(asdict(r))

    return commit_rows, scenario_rows