import streamlit as st
import json
import urllib.request
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

def load_geojson(geojson_path, url):
    """Download once, simplify, and cache so reruns are instant."""
    if not geojson_path.exists():
        urllib.request.urlretrieve(url, geojson_path)
    with open(geojson_path, encoding="utf-8") as f:
        return simplify_geojson(json.load(f), tol=0.05)

def _dp(points, tol):
    """Douglas-Peucker line simplification."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        s, e = stack.pop()
        (x1, y1), (x2, y2) = points[s], points[e]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5
        dmax, idx = 0.0, None
        for i in range(s + 1, e):
            x, y = points[i]
            d = (
                abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm
                if norm
                else ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            )
            if d > dmax:
                dmax, idx = d, i
        if idx is not None and dmax > tol:
            keep[idx] = True
            stack += [(s, idx), (idx, e)]
    return [p for p, k in zip(points, keep) if k]

def simplify_geojson(gj, tol=0.05, min_pts=4):
    """tol is in degrees: larger = smaller output, rougher borders."""
    for f in gj["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        new = []
        for poly in polys:
            rings = []
            for ring in poly:
                r = _dp([tuple(p[:2]) for p in ring], tol)
                if len(r) >= min_pts:
                    rings.append([[round(x, 3), round(y, 3)] for x, y in r])
            if rings:
                new.append(rings)
        g["coordinates"] = new[0] if g["type"] == "Polygon" else new
    return gj

def ring_centroid(ring):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        cross = x0 * y1 - x1 * y0
        a += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    a /= 2
    if a:
        return cx / (6 * a), cy / (6 * a), abs(a)
    return ring[0][0], ring[0][1], 0

def state_centroid(geometry):
    polys = (
        [geometry["coordinates"]]
        if geometry["type"] == "Polygon"
        else geometry["coordinates"]
    )
    best = max(
        (ring_centroid([tuple(p[:2]) for p in poly[0]]) for poly in polys),
        key=lambda c: c[2],
    )
    return best[0], best[1]

def is_dark(hex_color):
    """Perceived luminance, used to pick white or black label text."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b < 140

@st.cache_data
def build_map(data, geojson_path, url, palette_name, palettes):
    geojson = load_geojson(geojson_path, url)
    rows = []
    for feat in geojson["features"]:
        lon, lat = state_centroid(feat["geometry"])
        rows.append({"state": feat["properties"]["sigla"], "lon": lon, "lat": lat})
    dfmap = pd.DataFrame(rows)
    dfmap["value"] = dfmap["state"].map(data).fillna(0).astype(int)

    bins = [-1, 0, 1, 3, 6, float("inf")]
    labels = ["0", "1", "2–3", "4–6", "7 ou mais"]
    colors = palettes[palette_name]
    color_map = dict(zip(labels, colors))

    dfmap["classe"] = pd.cut(dfmap["value"], bins=bins, labels=labels).astype(str)

    fig = px.choropleth(
        dfmap,
        geojson=geojson,
        locations="state",
        featureidkey="properties.sigla",
        color="classe",
        color_discrete_map=color_map,
        category_orders={"classe": labels},
        hover_name="state",
        hover_data={"state": False, "classe": False, "value": True},
        labels={"classe": "Número de projetos", "value": "Número de projetos"},
    )
    dark = {lab for lab, col in color_map.items() if is_dark(col)}
    fig.add_trace(
        go.Scattergeo(
            lon=dfmap["lon"],
            lat=dfmap["lat"],
            text=dfmap["state"],
            mode="text",
            textfont={
                "size": 11,
                "color": ["white" if c in dark else "black" for c in dfmap["classe"]],
            },
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
    fig.update_layout(
        margin={"l": 0, "r": 0, "t": 40, "b": 10},
        height=475,
        legend={
            "title": {"text": "Número de projetos"},
            "orientation": "h",
            "x": 0.5,
            "xanchor": "center",
            "y": 1.075,
            "yanchor": "top",
        },
    )
    return fig

def build_map_2(
    data,
    geojson_path,
    url,
    palette_name,
    palettes,
    title,
    bins,
    labels,
    hover_format=":,.0f",
    separators=",.",
    height=475,
):
    """
    Choropleth map of Brazilian states, colored by class.

    data         : dict {state_abbr: value}. States missing from it are treated as 0.
    geojson_path : local path of the GeoJSON file.
    url          : URL used by load_geojson when the file is not available locally.
    palette_name : key in the `palettes` dict.
    palettes     : dict {palette_name: [colors]}.
    title        : metric name, used in the legend and hover.
    bins         : class edges, e.g. [-1, 0, 1_000_000, float("inf")].
                   Must have len(labels) + 1 elements.
    labels       : one label per class, in the same order as the bins.
    hover_format : format of the value in the hover (e.g. ":,.0f", ":.1f").
    separators   : decimal and thousands separators (",." = Brazilian format).
    """
    colors = palettes[palette_name]

    if len(bins) != len(labels) + 1:
        raise ValueError(
            f"bins must have len(labels) + 1 elements "
            f"(got {len(bins)} bins and {len(labels)} labels)."
        )
    if len(colors) < len(labels):
        raise ValueError(
            f"Palette '{palette_name}' has {len(colors)} colors, "
            f"but {len(labels)} are needed."
        )

    geojson = load_geojson(geojson_path, url)
    rows = []
    for feat in geojson["features"]:
        lon, lat = state_centroid(feat["geometry"])
        rows.append({"state": feat["properties"]["sigla"], "lon": lon, "lat": lat})
    dfmap = pd.DataFrame(rows)
    dfmap["value"] = dfmap["state"].map(data).fillna(0)

    color_map = dict(zip(labels, colors))
    dfmap["classe"] = pd.cut(dfmap["value"], bins=bins, labels=labels).astype(str)

    fig = px.choropleth(
        dfmap,
        geojson=geojson,
        locations="state",
        featureidkey="properties.sigla",
        color="classe",
        color_discrete_map=color_map,
        category_orders={"classe": list(labels)},
        hover_name="state",
        hover_data={"state": False, "classe": False, "value": hover_format},
        labels={"classe": title, "value": title},
    )

    dark = {lab for lab, col in color_map.items() if is_dark(col)}
    fig.add_trace(
        go.Scattergeo(
            lon=dfmap["lon"],
            lat=dfmap["lat"],
            text=dfmap["state"],
            mode="text",
            textfont={
                "size": 11,
                "color": ["white" if c in dark else "black" for c in dfmap["classe"]],
            },
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
    fig.update_layout(
        separators=separators,
        margin={"l": 0, "r": 0, "t": 40, "b": 10},
        height=height,
        legend={
            "title": {"text": title},
            "orientation": "h",
            "x": 0.5,
            "xanchor": "center",
            "y": 1.075,
            "yanchor": "top",
        },
    )
    return fig
