# Sources and units

The [CSV](districts.csv) transcribes 16 district records from the Beijing Municipal Bureau of Statistics. Scans and external boundaries are not included.

| Variable | Source | Use |
|:---|:---|:---|
| pop14_10k, pop15_10k | [2016 regional yearbook, 3-8](https://hgk.tjj.beijing.gov.cn/2016qytjnj/qytjnj/zk/html/03-08.JPG) | Year-end resident population in 10,000s |
| area_km2 | [2016 regional yearbook, 3-12](https://hgk.tjj.beijing.gov.cn/2016qytjnj/qytjnj/zk/html/03-12.JPG) | The table uses land areas from 2008; both years use this same denominator |
| pm14 | [2015 regional yearbook, 3-83](https://hgk.tjj.beijing.gov.cn/2015qytjnj/qytjnj/zk/html/03-83.JPG) | 2014 annual mean, µg/m³, reported as whole numbers for districts |
| pm15 | [2016 regional yearbook, 3-84](https://hgk.tjj.beijing.gov.cn/2016qytjnj/qytjnj/zk/html/03-84.JPG) | 2015 annual mean, µg/m³, one decimal place |

The published citywide numbers (85.9 and 80.6) come from the first row of the corresponding environment tables. They are reference values, not inputs to either district average.

Population totals are 2,151.6 and 2,170.5 in units of 10,000. Density = population × 10,000 / area. Change = 2015 minus 2014; percentage change uses 2014 as the denominator. The yearbook labels for Miyun and Yanqing are harmonized to district names. Codes are join keys, not assertions of historical jurisdiction.

## Boundary

The optional [DataV boundary](https://geo.datav.aliyun.com/areas_v3/bound/110000_full.json) is a presentational layer, not a legal or period-specific boundary. The script applies an approximate inverse GCJ-02 transform and projects to UTM 50N for display. No population density is calculated from these geometries.

SHA-256 of the tested JSON file:

```text
7a333e5737d1e69a7e90400874ec908d5cb5c6a8d8efead24c0f137345054d95
```

The service can change its output. If the hash differs, inspect the 16 IDs and coordinate convention first. [Run QGIS](docs/qgis.md) · [Project home](README.md)
