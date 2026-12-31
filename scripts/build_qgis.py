"""Optional QGIS 4 layouts. Run analyze.py first; see docs/qgis.md."""
import os, json, csv, math
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from qgis.core import *  # PyQGIS environment only
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor, QFont, QFontDatabase

app = QgsApplication([], False)
app.initQgis()
if os.name == "nt" and "WINDIR" in os.environ:
    # Qt offscreen on Windows may only see its built-in placeholder font.
    for name in ("msyh.ttc", "msyhbd.ttc", "arial.ttf", "arialbd.ttf"):
        path = Path(os.environ["WINDIR"]) / "Fonts" / name
        if path.is_file():
            QFontDatabase.addApplicationFont(str(path))
families = QFontDatabase.families()
font = next(
    (f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC", "SimHei") if f in families),
    app.font().family(),
)
print("Layout font:", font, flush=True)
app.setFont(QFont(font, 10))
b = Path(__file__).resolve().parents[1]
r = b / "results"
pr = QgsProject.instance()
crs = QgsCoordinateReferenceSystem("EPSG:32650")
pr.setCrs(crs)


# GCJ-02 to approximate WGS84, iterative inversion; only for illustrative cartography.
def forward(lon, lat):
    x = lon - 105
    y = lat - 35
    pi = math.pi
    dlat = -100 + 2 * x + 3 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    dlon = 300 + x + 2 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    dlat += (20 * math.sin(6 * x * pi) + 20 * math.sin(2 * x * pi)) * 2 / 3
    dlat += (20 * math.sin(y * pi) + 40 * math.sin(y * pi / 3)) * 2 / 3
    dlat += (160 * math.sin(y * pi / 12) + 320 * math.sin(y * pi / 30)) * 2 / 3
    dlon += (20 * math.sin(6 * x * pi) + 20 * math.sin(2 * x * pi)) * 2 / 3
    dlon += (20 * math.sin(x * pi) + 40 * math.sin(x * pi / 3)) * 2 / 3
    dlon += (150 * math.sin(x * pi / 12) + 300 * math.sin(x * pi / 30)) * 2 / 3
    rad = lat * pi / 180
    magic = 1 - 0.00669342162296594323 * math.sin(rad) ** 2
    sq = math.sqrt(magic)
    return lon + dlon * 180 / (6378245 / sq * math.cos(rad) * pi), lat + dlat * 180 / (
        (6378245 * (1 - 0.00669342162296594323)) / (magic * sq) * pi
    )


def inv(v):
    if isinstance(v[0], (float, int)):
        lon, lat = v[:2]
        a, c = lon, lat
        for _ in range(6):
            p, q = forward(a, c)
            a -= p - lon
            c -= q - lat
        return [a, c]
    return [inv(t) for t in v]


if not (r / "district_data.csv").is_file() or not (r / "scatter.png").is_file():
    raise FileNotFoundError("Run scripts/analyze.py first.")
if not (b / "raw/beijing_districts.json").is_file():
    raise FileNotFoundError("Save the DataV boundary in raw/ (see SOURCES.md).")
gj = json.loads((b / "raw/beijing_districts.json").read_text(encoding="utf8"))
data = list(csv.DictReader((r / "district_data.csv").open(encoding="utf-8-sig")))
by = {d["code"]: d for d in data}
if len(gj["features"]) != 16 or len(by) != 16 or {str(f["properties"]["adcode"]) for f in gj["features"]} != set(by):
    raise ValueError("Expected the same 16 district codes in the CSV and boundary file.")
ly = QgsVectorLayer("MultiPolygon?crs=EPSG:32650", "北京各区数据", "memory")
prov = ly.dataProvider()
keys = list(data[0])
prov.addAttributes(
    [
        QgsField(k, QVariant.String if k in ["code", "name", "overlay"] else QVariant.Double)
        for k in keys
    ]
)
ly.updateFields()
tx = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), crs, pr)
for f in gj["features"]:
    code = str(f["properties"]["adcode"])
    f["geometry"]["coordinates"] = inv(f["geometry"]["coordinates"])
    feat = QgsJsonUtils.stringToFeatureList(
        json.dumps({"type": "FeatureCollection", "features": [f]})
    )[0]
    g = feat.geometry()
    g.transform(tx)
    if not g.isGeosValid():
        g = g.makeValid()
    g = (
        QgsGeometry.collectGeometry(
            [a for a in g.asGeometryCollection() if a.type() == Qgis.GeometryType.Polygon]
        )
        if g.wkbType() == Qgis.WkbType.GeometryCollection
        else g
    )
    g.convertToMultiType()
    o = QgsFeature(ly.fields())
    o.setGeometry(g)
    o.setAttributes(
        [by[code][k] if k in ["code", "name", "overlay"] else float(by[code][k]) for k in keys]
    )
    ok, fs = prov.addFeatures([o])
    if not ok or not g.isGeosValid():
        raise ValueError(f"Invalid geometry: {code}, {prov.lastError()}")
ly.updateExtents()
if ly.featureCount() != 16:
    raise ValueError("Expected 16 geometries.")
# Explicit spatial overlay verification: area representative point is matched to containing population polygon.
checks = []
for f in ly.getFeatures():
    p = f.geometry().pointOnSurface()
    matches = [t["code"] for t in ly.getFeatures() if t.geometry().contains(p)]
    if matches != [f["code"]]:
        raise ValueError(f"Unexpected point-in-polygon match: {matches}")
    checks.append(
        {"code": f["code"], "spatial_match": matches[0], "valid": f.geometry().isGeosValid()}
    )
(r / "spatial_checks.json").write_text(json.dumps(checks, indent=2), encoding="utf8")
opt = QgsVectorFileWriter.SaveVectorOptions()
opt.driverName = "GPKG"
opt.layerName = "districts"
out = QgsVectorFileWriter.writeAsVectorFormatV3(
    ly, str(r / "beijing.gpkg"), pr.transformContext(), opt
)
if out[0] != 0:
    raise RuntimeError(out)
layers = []


def layer(title, field, bounds, colors, labels):
    l = QgsVectorLayer(str(r / "beijing.gpkg") + "|layername=districts", title, "ogr")
    ranges = []
    for low, high, col, lab in zip(bounds[:-1], bounds[1:], colors, labels):
        s = QgsFillSymbol.createSimple(
            {"color": col, "outline_color": "255,255,255", "outline_width": "0.25"}
        )
        ranges.append(QgsRendererRange(low, high, s, lab))
    l.setRenderer(QgsGraduatedSymbolRenderer(field, ranges))
    ps = QgsPalLayerSettings()
    ps.fieldName = "name"
    fmt = QgsTextFormat()
    fmt.setFont(QFont(font, 8))
    fmt.setSize(8)
    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(0.7)
    buf.setColor(QColor("white"))
    fmt.setBuffer(buf)
    ps.setFormat(fmt)
    l.setLabeling(QgsVectorLayerSimpleLabeling(ps))
    l.setLabelsEnabled(True)
    pr.addMapLayer(l)
    layers.append(l)
    return l


pop = layer(
    "2015年人口密度 人/km²",
    "density15",
    [0, 500, 2000, 10000, 30000],
    ["#edf8fb", "#b2e2e2", "#66c2a4", "#238b45"],
    ["≤500", "500–2000", "2000–10000", ">10000"],
)
p14 = layer(
    "2014年PM2.5 μg/m³",
    "pm14",
    [0, 70, 80, 90, 110],
    ["#fff1c5", "#fbc56d", "#ef8545", "#bd392b"],
    ["≤70", "70–80", "80–90", ">90"],
)
p15 = layer(
    "2015年PM2.5 μg/m³",
    "pm15",
    [0, 70, 80, 90, 110],
    ["#fff1c5", "#fbc56d", "#ef8545", "#bd392b"],
    ["≤70", "70–80", "80–90", ">90"],
)
chg = layer(
    "2014至2015年PM2.5降幅 %",
    "change_pct",
    [-30, -15, -10, -5, 0],
    ["#08519c", "#3182bd", "#6baed6", "#c6dbef"],
    ["下降>15%", "下降10–15%", "下降5–10%", "下降≤5%"],
)
biv = QgsVectorLayer(
    str(r / "beijing.gpkg") + "|layername=districts", "人口密度与 PM2.5  2015", "ogr"
)
cats = []
for name, col in [
    ("低人口 低污染", "#e8e8e8"),
    ("高人口 低污染", "#73b7b8"),
    ("低人口 高污染", "#d9999f"),
    ("高人口 高污染", "#654875"),
]:
    cats.append(
        QgsRendererCategory(
            name,
            QgsFillSymbol.createSimple(
                {"color": col, "outline_color": "white", "outline_width": ".3"}
            ),
            name.replace("人口", "密度").replace("污染", "浓度"),
        )
    )
biv.setRenderer(QgsCategorizedSymbolRenderer("overlay", cats))
biv.setLabeling(pop.labeling().clone())
biv.setLabelsEnabled(True)
pr.addMapLayer(biv)


def legend_font(legend, component, size):
    style = legend.style(component)
    fmt = style.textFormat()
    fmt.setFont(QFont(font))
    fmt.setSize(size)
    style.setTextFormat(fmt)
    legend.setStyle(component, style)


def export_page(layout, filename):
    # Render the composition, not a georeferenced raster or user metadata.
    img = QgsLayoutExporter(layout).renderPageToImage(0, dpi=180)
    if img.isNull() or not img.save(str(r / filename), "PNG"):
        raise RuntimeError(f"Cannot export {filename}")


def label(layout, text, x, y, w, h, size=11, bold=False):
    t = QgsLayoutItemLabel(layout)
    t.setText(text)
    fmt = t.textFormat()
    fmt.setFont(QFont(font, size, QFont.Weight.Bold if bold else QFont.Weight.Normal))
    fmt.setSize(size)
    t.setTextFormat(fmt)
    layout.addLayoutItem(t)
    t.attemptMove(QgsLayoutPoint(x, y))
    t.attemptResize(QgsLayoutSize(w, h))
    return t


def make_layout(name, items):
    lay = QgsPrintLayout(pr)
    lay.initializeDefaults()
    lay.setName(name)
    lay.pageCollection().pages()[0].setPageSize(QgsLayoutSize(297, 230))
    label(lay, name, 9, 5, 280, 12, 17, True)
    for i, (l, title) in enumerate(items):
        x = 9 + (i % 2) * 143
        y = 23 + (i // 2) * 94
        label(lay, title, x, y, 139, 8, 10, True)
        m = QgsLayoutItemMap(lay)
        lay.addLayoutItem(m)
        m.attemptMove(QgsLayoutPoint(x, y + 9))
        m.attemptResize(QgsLayoutSize(104, 78))
        m.setCrs(crs)
        m.setLayers([l])
        m.setKeepLayerSet(True)
        ext = QgsRectangle(ly.extent())
        ext.scale(1.05)
        m.zoomToExtent(ext)
        le = QgsLayoutItemLegend(lay)
        le.setTitle("")
        le.setSyncMode(Qgis.LegendSyncMode.Manual)
        le.model().rootGroup().clear()
        node = le.model().rootGroup().addLayer(l)
        QgsMapLayerLegendUtils.setLegendNodeOrder(
            node,
            list(
                range(
                    len(l.renderer().ranges())
                    if isinstance(l.renderer(), QgsGraduatedSymbolRenderer)
                    else 4
                )
            ),
        )
        legend_font(le, Qgis.LegendComponent.SymbolLabel, 8)
        legend_font(le, Qgis.LegendComponent.Subgroup, 7)
        le.setWrapString(" ")
        lay.addLayoutItem(le)
        le.attemptMove(QgsLayoutPoint(x + 105, y + 14))
        le.attemptResize(QgsLayoutSize(36, 50))
        node.setCustomProperty("legend/title-label", " ")
        label(lay, "N ↑", x + 90, y + 10, 13, 7, 9)
        sb = QgsLayoutItemScaleBar(lay)
        sb.setStyle("Single Box")
        sb.setLinkedMap(m)
        sb.applyDefaultSize()
        sb.setUnits(Qgis.DistanceUnit.Kilometers)
        sb.setUnitsPerSegment(20)
        sb.setNumberOfSegments(2)
        sb.setNumberOfSegmentsLeft(0)
        sb.setUnitLabel("km")
        lay.addLayoutItem(sb)
        sb.attemptMove(QgsLayoutPoint(x + 107, y + 73))
    label(
        lay,
        "来源：北京区域统计年鉴2015、2016；DataV边界仅作示意，非历史测绘边界。",
        9,
        215,
        280,
        6,
        8,
    )
    label(
        lay,
        "制图：QGIS 4 | WGS84 / UTM 50N（GCJ-02近似转换） | PM2.5采用区级统计值",
        9,
        221,
        280,
        6,
        8,
    )
    pr.layoutManager().addLayout(lay)
    export_page(lay, name + ".png")
    return lay


make_layout(
    "北京人口与空气质量专题图",
    [
        (pop, "A  2015年人口密度（人/km²）"),
        (p15, "B  2015年PM2.5（μg/m³）"),
        (p14, "C  2014年PM2.5（μg/m³）"),
        (chg, "D  PM2.5年均浓度降幅"),
    ],
)
lay = QgsPrintLayout(pr)
lay.initializeDefaults()
lay.setName("空间叠加与相关性")
lay.pageCollection().pages()[0].setPageSize(QgsLayoutSize(297, 210))
label(lay, "北京人口密度与PM2.5的空间关系", 10, 5, 280, 13, 17, True)
m = QgsLayoutItemMap(lay)
lay.addLayoutItem(m)
m.attemptMove(QgsLayoutPoint(10, 25))
m.attemptResize(QgsLayoutSize(140, 125))
m.setLayers([biv])
m.setKeepLayerSet(True)
m.setCrs(crs)
m.zoomToExtent(ly.extent())
le = QgsLayoutItemLegend(lay)
le.setTitle("2015年中位数分组")
le.setSyncMode(Qgis.LegendSyncMode.Manual)
le.model().rootGroup().clear()
le.model().rootGroup().addLayer(biv)
lay.addLayoutItem(le)
le.attemptMove(QgsLayoutPoint(14, 150))
legend_font(le, Qgis.LegendComponent.SymbolLabel, 10)
legend_font(le, Qgis.LegendComponent.Subgroup, 9)
pic = QgsLayoutItemPicture(lay)
lay.addLayoutItem(pic)
pic.attemptMove(QgsLayoutPoint(155, 25))
pic.attemptResize(QgsLayoutSize(135, 100))
pic.setPicturePath(str(r / "scatter.png"))
label(
    lay,
    "高低按区级中位数划分，非达标或健康风险分级。\n人口密度阈值 1484.16 人/km²；PM2.5阈值 82.2 μg/m³。\n人口密度最高的是西城、东城，浓度最高的是大兴、房山。\n每区一个观测值，n=16；横轴采用对数刻度。\n区级人口加权均值不能代表个人实际暴露。",
    155,
    119,
    136,
    62,
    9,
)
label(
    lay, "来源：北京区域统计年鉴2015、2016；DataV边界仅为示意，非历史界线。", 10, 199, 280, 7, 8
)
pr.layoutManager().addLayout(lay)
export_page(lay, "空间叠加与相关性.png")
pr.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ly.extent(), crs))
pr.setFilePathStorage(Qgis.FilePathType.Relative)
pr.setFileName(str(b / "北京空气质量与人口.qgz"))
if not pr.write():
    raise RuntimeError(pr.error())
print(
    "QGIS project and two layouts exported; 16 geometries and spatial matches validated", flush=True
)
pr.clear()
app.exitQgis()
