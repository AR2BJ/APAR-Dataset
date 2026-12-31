from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class FreezeEntry:
    full_name: str
    clone_url: str
    default_branch: str
    stars: int
    license_spdx: str
    status: str  # cloned | skipped_exists | failed
    repo_dir: str
    bundle_path: str
    head_sha: str
    sha256: str
    error: str = ""
    frozen_at: str = ""


def _run_git(args: list[str], cwd: Path | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_dir_git_head(repo_dir: Path) -> str:
    rev = _run_git(["rev-parse", "HEAD"], cwd=repo_dir, timeout=30)
    return rev.stdout.strip() if rev.returncode == 0 else ""


def freeze_candidates(
    candidates_csv: Path,
    repos_dir: Path,
    manifest_out: Path,
    limit: int | None = None,
    min_stars: int = 0,
    make_bundles: bool = False,
    resume: bool = True,
) -> list[FreezeEntry]:
    repos_dir.mkdir(parents=True, exist_ok=True)
    manifest_out.parent.mkdir(parents=True, exist_ok=True)

    existing_entries: dict[str, FreezeEntry] = {}
    if resume and manifest_out.exists():
        try:
            raw = json.loads(manifest_out.read_text(encoding="utf-8"))
            for item in raw.get("entries", []):
                entry = FreezeEntry(**item)
                if entry.status in ("cloned", "skipped_exists"):
                    existing_entries[entry.full_name] = entry
        except Exception:
            existing_entries = {}

    rows: list[dict[str, str]] = []
    with candidates_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            stars = int(row.get("stars") or 0)
            if stars < min_stars:
                continue
            rows.append(row)
            if limit is not None and len(rows) >= limit:
                break

    entries: list[FreezeEntry] = []

    for row in rows:
        full_name = (row.get("full_name") or "").strip()
        clone_url = (row.get("clone_url") or "").strip()
        default_branch = (row.get("default_branch") or "main").strip()
        stars = int(row.get("stars") or 0)
        license_spdx = (row.get("license_spdx") or "").strip()

        if not full_name or not clone_url:
            continue

        safe_name = full_name.replace("/", "__")
        repo_dir = repos_dir / safe_name
        bundle_path = repos_dir / f"{safe_name}.bundle"
        now_iso = datetime.now(timezone.utc).isoformat()

        if resume and full_name in existing_entries and repo_dir.exists():
            prev = existing_entries[full_name]
            prev.status = "skipped_exists"
            entries.append(prev)
            continue

        if repo_dir.exists():
            # کلون کامل قبلی وجود دارد؛ head را می‌خوانیم
            head_sha = _sha256_dir_git_head(repo_dir)
            bundle_sha = ""
            bundle_str = ""
            if make_bundles:
                b_res = _run_git(["bundle", "create", str(bundle_path), "--all"], cwd=repo_dir, timeout=300)
                if b_res.returncode == 0 and bundle_path.exists():
                    bundle_sha = _sha256_file(bundle_path)
                    bundle_str = str(bundle_path)
            entries.append(
                FreezeEntry(
                    full_name=full_name,
                    clone_url=clone_url,
                    default_branch=default_branch,
                    stars=stars,
                    license_spdx=license_spdx,
                    status="skipped_exists",
                    repo_dir=str(repo_dir),
                    bundle_path=bundle_str,
                    head_sha=head_sha,
                    sha256=bundle_sha,
                    frozen_at=now_iso,
                )
            )
            continue

        # کلون کامل (بدون --depth=1) برای حفظ تاریخچهٔ واقعی
        clone_res = _run_git(["clone", clone_url, str(repo_dir)], timeout=600)
        if clone_res.returncode != 0:
            entries.append(
                FreezeEntry(
                    full_name=full_name,
                    clone_url=clone_url,
                    default_branch=default_branch,
                    stars=stars,
                    license_spdx=license_spdx,
                    status="failed",
                    repo_dir=str(repo_dir),
                    bundle_path="",
                    head_sha="",
                    sha256="",
                    error=(clone_res.stderr or clone_res.stdout).strip()[:400],
                    frozen_at=now_iso,
                )
            )
            continue

        head_sha = _sha256_dir_git_head(repo_dir)
        bundle_sha = ""
        bundle_str = ""
        if make_bundles:
            b_res = _run_git(["bundle", "create", str(bundle_path), "--all"], cwd=repo_dir, timeout=300)
            if b_res.returncode == 0 and bundle_path.exists():
                bundle_sha = _sha256_file(bundle_path)
                bundle_str = str(bundle_path)

        entries.append(
            FreezeEntry(
                full_name=full_name,
                clone_url=clone_url,
                default_branch=default_branch,
                stars=stars,
                license_spdx=license_spdx,
                status="cloned",
                repo_dir=str(repo_dir),
                bundle_path=bundle_str,
                head_sha=head_sha,
                sha256=bundle_sha,
                frozen_at=now_iso,
            )
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_candidates": str(candidates_csv),
        "repos_dir": str(repos_dir),
        "total": len(entries),
        "cloned": sum(1 for e in entries if e.status == "cloned"),
        "skipped_exists": sum(1 for e in entries if e.status == "skipped_exists"),
        "failed": sum(1 for e in entries if e.status == "failed"),
        "entries": [asdict(e) for e in entries],
    }
    manifest_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return entries