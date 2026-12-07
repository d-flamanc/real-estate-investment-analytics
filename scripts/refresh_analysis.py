"""Download the latest Zillow Research CSVs, rerun the analysis, and compare it with the 2025 baseline.

Usage (from the repository root):

    python scripts/refresh_analysis.py                 # latest data vs. frozen baseline
    python scripts/refresh_analysis.py --force-download
    python scripts/refresh_analysis.py --source snapshot --no-compare   # reproduce the original results

Result tables are written as CSV files to ``--output-dir`` (default: ``outputs/``), together
with a ``summary.md`` report.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from real_estate_analytics import analysis, data  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", choices=["live", "snapshot"], default="live",
                        help="'live' downloads current Zillow CSVs; 'snapshot' uses the frozen 2025 files.")
    parser.add_argument("--no-compare", action="store_true", help="Skip the comparison with the frozen baseline.")
    parser.add_argument("--force-download", action="store_true", help="Ignore the download cache and fetch fresh files.")
    parser.add_argument("--data-dir", type=Path, default=data.DEFAULT_DATA_DIR, help="Folder with snapshots and cache.")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"), help="Where to write result files.")
    parser.add_argument("--budget", type=float, default=analysis.Config.budget, help="Investment budget in USD.")
    parser.add_argument("--mortgage-rate", type=float, default=analysis.Config.mortgage_rate)
    parser.add_argument("--projection-years", type=int, default=analysis.Config.projection_years)
    parser.add_argument("--top-n", type=int, default=analysis.Config.top_n_markets, help="Markets to shortlist.")
    parser.add_argument("--regions", nargs="+", default=[], metavar="NAME",
                        help="Census regions or divisions to include, e.g. West 'South Atlantic'.")
    parser.add_argument("--states", nargs="+", default=[], metavar="ST", help="State codes to include, e.g. FL TX.")
    return parser.parse_args(argv)


def markdown_table(df: pd.DataFrame) -> str:
    try:
        return df.to_markdown(floatfmt=",.2f")
    except ImportError:  # tabulate is optional
        return "```\n" + df.to_string() + "\n```"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    cfg = analysis.Config(budget=args.budget, mortgage_rate=args.mortgage_rate,
                          projection_years=args.projection_years, top_n_markets=args.top_n,
                          regions=tuple(args.regions), states=tuple(s.upper() for s in args.states))
    cache_age = 0 if args.force_download else 7

    print(f"Loading {args.source} data...")
    try:
        current = analysis.run(data.load_all(args.source, args.data_dir, max_cache_age_days=cache_age), cfg)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Data through {current.as_of:%B %Y}")

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    tables = {
        "shortlist": current.shortlist,
        "heat_index": current.heat,
        "rent_projections": current.rent_projections,
        "value_projections": current.value_projections,
        "sale_roi_1yr": current.sale_roi_1yr,
        f"sale_roi_{cfg.projection_years}yr": current.sale_roi_long,
        "rental_roi_1yr": current.rental_roi_1yr,
        f"rental_roi_{cfg.projection_years}yr": current.rental_roi_long,
        "recommendation": current.recommendation,
    }

    report = [f"# Real Estate Analysis ({args.source} data through {current.as_of:%B %Y})", "",
              "## Recommendation", "", markdown_table(current.recommendation.set_index("Rank")), ""]
    if current.excluded:
        report += [f"Excluded (no rent or value data): {', '.join(current.excluded)}", ""]

    if not args.no_compare:
        print("Loading frozen baseline...")
        baseline = analysis.run(data.load_all("snapshot", args.data_dir), cfg)
        tables["compare_indicators"] = analysis.compare_indicators(baseline, current)
        tables["compare_markets"] = analysis.compare_markets(baseline, current)
        report += [f"## U.S. indicators vs. baseline ({baseline.as_of:%B %Y})", "",
                   markdown_table(tables["compare_indicators"]), "",
                   "## Markets vs. baseline", "", markdown_table(tables["compare_markets"]), "",
                   "Note: Zillow changed its market heat index methodology, so heat index values are not "
                   "directly comparable across periods.", ""]

    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv")
    (out / "summary.md").write_text("\n".join(report), encoding="utf-8")

    print("\nRecommendation:")
    print(current.recommendation.to_string(index=False))
    if not args.no_compare:
        print("\nU.S. indicators vs. baseline:")
        print(tables["compare_indicators"].round(2).to_string())
    print(f"\nWrote {len(tables)} tables and summary.md to {out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
