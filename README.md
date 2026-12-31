# Beijing · PM₂.₅ and population density

**Were the densest districts also the most polluted?**　[中文说明](docs/README.zh-CN.md)

![All 16 district means fell. Xicheng and Dongcheng had the highest densities, while Daxing and Fangshan recorded the highest PM2.5 in 2015.](docs/overview.png)

No. In 2015, **Xicheng and Dongcheng** had the highest population density. **Daxing and Fangshan** had the highest annual PM₂.₅, at 96.4 and 96.2 µg/m³. All 16 districts recorded lower values than in 2014.

[Source table](districts.csv) · [Statistical output](docs/stats.json) · [QGIS layouts](docs/qgis.md) · [Yearbook references](SOURCES.md)

## One city, three averages

| Annual PM₂.₅ (µg/m³) | 2014 | 2015 |
|:---|---:|---:|
| Published citywide value | 85.9 | 80.6 |
| Equal weight per district | 87.56 | 80.79 |
| Weighted by district population | 90.07 | 82.99 |

Giving every district one vote is different from assigning each resident their district average. Neither calculation reconstructs the official monitoring method or measures an individual's exposure.

## Reproduce the comparison

Python 3.10+ · 16 transcribed observations per year · no external download required

```bash
python -m pip install -r requirements.txt
python scripts/analyze.py
python -m unittest -v
```

The [analysis](scripts/analyze.py) writes the figure, district join table and statistical results to `results/`. For maps, run the [optional PyQGIS workflow](docs/qgis.md) to check all 16 spatial joins and generate a GeoPackage, a project and two print layouts.

## Why does the relationship look different by rank?

In 2015 the raw-density Pearson correlation was **0.204**, while the Spearman rank correlation was **0.576**. The x-axis uses a log scale to separate the points. The two densest districts sit far to the right without topping the pollution ranking. Pearson uses the original numerical distances; Spearman uses ranks.

These are two annual snapshots of the same districts. The tests in the output do not account for spatial dependence or multiple comparisons. The results describe district-level associations, not a causal effect of density.
