"""Recreate the district statistics, figure, and QGIS join table from a transcription."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 16 or len({d["code"] for d in rows}) != 16:
        raise ValueError("Expected exactly one row per district (16 distinct codes)")
    for d in rows:
        for k in ("pop14_10k", "pop15_10k", "area_km2", "pm14", "pm15"):
            d[k] = float(d[k])
            if not np.isfinite(d[k]) or d[k] <= 0:
                raise ValueError(f"Invalid {k} for {d['code']}")
        for year in ("14", "15"):
            d["density" + year] = d["pop" + year + "_10k"] * 10000 / d["area_km2"]
        d["change"] = d["pm15"] - d["pm14"]
        d["change_pct"] = (d["pm15"] / d["pm14"] - 1) * 100
        d["log_density15"] = float(np.log10(d["density15"]))
    for key, expected in [("pop14_10k", 2151.6), ("pop15_10k", 2170.5)]:
        if not np.isclose(sum(d[key] for d in rows), expected, rtol=0, atol=1e-7):
            raise ValueError(f"{key} differs from the yearbook total")
    return rows


def summarize(rows):
    def col(field):
        return np.array([d[field] for d in rows])

    md = float(np.median(col("density15")))
    mc = float(np.median(col("pm15")))
    out = {"n": len(rows), "density_median": md, "pm_median": mc, "years": {}}
    for d in rows:
        d["overlay"] = ("高人口" if d["density15"] >= md else "低人口") + (
            " 高污染" if d["pm15"] >= mc else " 低污染"
        )
    for year in ("14", "15"):
        x, c, p = col("density" + year), col("pm" + year), col("pop" + year + "_10k")
        reg = stats.linregress(np.log10(x), c)
        out["years"]["20" + year] = {
            "pearson": list(stats.pearsonr(x, c)),
            "spearman": list(stats.spearmanr(x, c)),
            "log_regression": {
                "slope": reg.slope, "intercept": reg.intercept, "r2": reg.rvalue**2,
                "p": reg.pvalue, "slope_se": reg.stderr,
            },
            "district_mean": float(c.mean()),
            "population_weighted": float(np.average(c, weights=p)),
            "population_10k": float(p.sum()),
        }
    keep = np.array([d["code"] not in ("110101", "110102") for d in rows])
    out["exclude_core_pearson"] = list(stats.pearsonr(col("density15")[keep], col("pm15")[keep]))
    high = [d for d in rows if d["overlay"] == "高人口 高污染"]
    out["high_high"] = [d["name"] for d in high]
    out["high_high_population_share"] = sum(d["pop15_10k"] for d in high) / sum(col("pop15_10k"))
    return out


def run():
    from charts import figures
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    rows = load(ROOT / "districts.csv")
    summary = summarize(rows)
    with (out / "district_data.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = [k for k in rows[0] if k != "district"]
        writer = csv.DictWriter(f, fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    (out / "stats.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    figures(rows, out)
    print("Districts:", len(rows), "| Declines:", sum(d["change"] < 0 for d in rows))
    print("2015 Pearson and Spearman:", *(round(summary["years"]["2015"][k][0], 4)
                                           for k in ("pearson", "spearman")))


if __name__ == "__main__":
    run()
