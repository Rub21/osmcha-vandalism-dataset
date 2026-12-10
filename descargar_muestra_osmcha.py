"""Descarga una muestra etiquetada de OSMCha (good / harmful) y cuenta el volumen por año.

Uso:
    OSMCHA_TOKEN=<tu token> python3 descargar_muestra_osmcha.py

Salidas (en la misma carpeta):
    muestra_osmcha_raw.json   -> respuesta original de la API
    muestra_osmcha.csv        -> una fila por changeset, columnas seleccionadas
    volumen_por_anio.csv      -> cantidad de changesets good / harmful por año
"""
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://osmcha.org/api/v1/changesets/"
TOKEN = os.environ.get("OSMCHA_TOKEN")
OUT = Path(__file__).resolve().parent
MUESTRA_DESDE, MUESTRA_HASTA = "2026-11-01", "2026-11-30"
N_POR_CLASE = 100

if not TOKEN:
    sys.exit("Falta la variable OSMCHA_TOKEN")


def get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": f"Token {TOKEN}"})
    for intento in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(10 * (intento + 1))
                continue
            raise
    raise RuntimeError("Demasiados 429")


# 1) Muestra: N changesets harmful y N good del mes
features = []
for harmful in ("True", "False"):
    data = get({"date__gte": MUESTRA_DESDE, "date__lte": MUESTRA_HASTA,
                "checked": "True", "harmful": harmful, "page_size": N_POR_CLASE})
    features += data.get("features", [])
    time.sleep(3)

(OUT / "muestra_osmcha_raw.json").write_text(json.dumps(features, indent=1, ensure_ascii=False))

cols = ["id", "date", "user", "uid", "editor", "comment", "source", "imagery_used",
        "create", "modify", "delete", "is_suspect", "reasons", "checked", "harmful",
        "check_date", "tags", "area"]
with open(OUT / "muestra_osmcha.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for ft in features:
        p = dict(ft.get("properties", {}))
        p["id"] = ft.get("id")
        p["reasons"] = "; ".join(r.get("name", "") for r in p.get("reasons", []) or [])
        p["tags"] = "; ".join(t.get("name", "") for t in p.get("tags", []) or [])
        p.pop("check_user", None)  # no guardar quién revisó (dato personal)
        w.writerow([p.get(c, "") for c in cols])

# 2) Volumen por año (solo cuenta, page_size=1)
with open(OUT / "volumen_por_anio.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["anio", "harmful", "good", "harmful_sin_regla"])
    for anio in range(2023, 2027):
        fila = [anio]
        for extra in ({"harmful": "True"}, {"harmful": "False"},
                      {"harmful": "True", "is_suspect": "False"}):
            d = get({"date__gte": f"{anio}-01-01", "date__lte": f"{anio}-12-31",
                     "checked": "True", "page_size": 1, **extra})
            fila.append(d.get("count"))
            time.sleep(3)
        w.writerow(fila)
        print(fila)

print(f"Listo: {len(features)} changesets en {OUT}")
