from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .discover import DEFAULT_QUERIES, discover_candidates, write_candidates_csv
from .freeze import freeze_candidates
from .scan_commits import scan_frozen_repos


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apar-dataset",
        description="CLI pipeline for discovering, freezing, and scanning TypeScript/OpenAPI repos.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    discover_cmd = subparsers.add_parser("discover", help="Search GitHub for candidate repos.")
    discover_cmd.add_argument("--out", type=Path, default=Path("data/candidates.csv"))
    discover_cmd.add_argument("--target", type=int, default=200)
    discover_cmd.add_argument("--per-page", type=int, default=50)
    discover_cmd.add_argument("--sort", choices=("updated", "stars", "forks"), default="updated")
    discover_cmd.add_argument("--query", action="append", dest="queries")
    discover_cmd.add_argument("--include-archived", action="store_true")
    discover_cmd.add_argument("--include-forks", action="store_true")
    discover_cmd.add_argument("--token", type=str, default=None)

    freeze_cmd = subparsers.add_parser("freeze", help="Clone repos with full history and write freeze-manifest.json.")
    freeze_cmd.add_argument("--candidates", type=Path, default=Path("data/candidates.csv"))
    freeze_cmd.add_argument("--repos-dir", type=Path, default=Path("data/repos"))
    freeze_cmd.add_argument("--out", type=Path, default=Path("data/freeze-manifest.json"))
    freeze_cmd.add_argument("--limit", type=int, default=None)
    freeze_cmd.add_argument("--min-stars", type=int, default=0)
    freeze_cmd.add_argument("--bundles", action="store_true", help="Also create .bundle files and compute sha256.")
    freeze_cmd.add_argument("--no-resume", action="store_true")

    scan_cmd = subparsers.add_parser("scan-commits", help="Scan frozen repos for OpenAPI/generator commits.")
    scan_cmd.add_argument("--manifest", type=Path, default=Path("data/freeze-manifest.json"))
    scan_cmd.add_argument("--commits-out", type=Path, default=Path("data/spec_commits.csv"))
    scan_cmd.add_argument("--scenarios-out", type=Path, default=Path("data/scenarios.csv"))
    scan_cmd.add_argument("--dev-count", type=int, default=10)
    scan_cmd.add_argument("--max-commits", type=int, default=500)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "discover":
        queries = args.queries if args.queries else list(DEFAULT_QUERIES)
        repos = discover_candidates(
            queries=queries,
            target_count=args.target,
            per_page=args.per_page,
            sort=args.sort,
            token=args.token,
            include_archived=args.include_archived,
            include_forks=args.include_forks,
        )
        out_path = write_candidates_csv(repos, args.out)
        print(f"Wrote {len(repos)} candidate repositories to {out_path}")
        return 0

    if args.command == "freeze":
        entries = freeze_candidates(
            candidates_csv=args.candidates,
            repos_dir=args.repos_dir,
            manifest_out=args.out,
            limit=args.limit,
            min_stars=args.min_stars,
            make_bundles=args.bundles,
            resume=not args.no_resume,
        )
        ok = sum(1 for e in entries if e.status in ("cloned", "skipped_exists"))
        print(f"Frozen {ok}/{len(entries)} repositories. Manifest: {args.out}")
        return 0

    if args.command == "scan-commits":
        commits, scenarios = scan_frozen_repos(
            manifest_path=args.manifest,
            commits_out=args.commits_out,
            scenarios_out=args.scenarios_out,
            dev_count=args.dev_count,
            max_commits_per_repo=args.max_commits,
        )
        ready = sum(1 for s in scenarios if s.status == "ready_for_oasdiff")
        print(f"Scanned {len(scenarios)} repos ({ready} ready_for_oasdiff), {len(commits)} spec/gen commits.")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())