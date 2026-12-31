# Optional maps with QGIS 4

The statistical analysis works without a boundary file. This second step produces two Chinese-language print layouts: four thematic panels and a bivariate map paired with the density scatter plot.

1. Run `python scripts/analyze.py` from the repository root using your regular Python environment.
2. Save the [district GeoJSON](https://geo.datav.aliyun.com/areas_v3/bound/110000_full.json) as `raw/beijing_districts.json`. Check the [version note](../SOURCES.md#boundary). Neither this boundary nor a GIS project is bundled.
3. Close any existing output project. Use the Python interpreter supplied by QGIS, with a Chinese font installed. The tested environment used QGIS 4.4.1 on Windows. Adapt the installation path as needed.

```powershell
& "$env:ProgramFiles\QGIS 4.4.1\bin\python-qgis.bat" .\scripts\build_qgis.py
```

The [script](../scripts/build_qgis.py) joins by six-digit administrative code, checks the code sets, repairs invalid geometry and verifies that each point-on-surface falls only in the matching polygon. These are internal consistency checks, not independent validation of the historical boundaries.

### Inspect the outputs

- `北京空气质量与人口.qgz`: relative-path project with five layers and two print layouts.
- `results/beijing.gpkg`: joined district layer; `results/spatial_checks.json`: one record per district.
- `results/北京人口与空气质量专题图.png` and `results/空间叠加与相关性.png`: layout exports.

The bivariate map divides the sample at the 2015 medians (1,484.16 residents/km² and 82.2 µg/m³). High and low are relative groups, not health thresholds. Retain the results folder next to the project for the map layers and linked scatter plot.

[Back to the analysis](../README.md)
