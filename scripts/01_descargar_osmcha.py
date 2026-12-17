"""Paso 1: descarga todos los changesets revisados (good / harmful) de OSMCha, mes por mes.

Uso:
    OSMCHA_TOKEN=<token> python3 scripts/01_descargar_osmcha.py --desde 2023-01 --hasta 2026-12

Salida:
    data/raw/osmcha_AAAA-MM.jsonl.gz   un changeset (feature GeoJSON) por línea
    data/raw/descargas.csv             registro: mes, total que informa la API, filas guardadas, fecha

- Solo usa la librería estándar de Python.
- Se puede reanudar: si el archivo de un mes ya existe y está completo, lo salta.
- No guarda quién revisó el changeset (check_user).
- Los archivos de data/raw/ tienen nombres de usuario: no se suben al repositorio.
"""
import argparse
import csv
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://osmcha.org/api/v1/changesets/"
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PAGE_SIZE = 500
PAUSA = 2  # segundos entre páginas, para evitar el error 429


def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Token {token}"})
    for intento in range(8):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(15 * (intento + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(15 * (intento + 1))
    raise RuntimeError(f"No se pudo descargar {url}")


def meses(desde, hasta):
    a, m = map(int, desde.split("-"))
    fa, fm = map(int, hasta.split("-"))
    while (a, m) <= (fa, fm):
        yield a, m
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)


def fin_de_mes(a, m):
    sig = dt.date(a + (m == 12), 1 if m == 12 else m + 1, 1)
    return sig - dt.timedelta(days=1)


def descargar_mes(a, m, token):
    destino = RAW / f"osmcha_{a}-{m:02d}.jsonl.gz"
    params = {"date__gte": f"{a}-{m:02d}-01", "date__lte": fin_de_mes(a, m).isoformat() + "T23:59:59",  # sin la hora, la API excluye el último día
              "checked": "True", "page_size": PAGE_SIZE}
    url = API + "?" + urllib.parse.urlencode(params)
    tmp = destino.with_suffix(".tmp")
    total, n = None, 0
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        while url:
            data = get(url, token)
            total = data["count"] if total is None else total
            for ft in data["features"]:
                ft.get("properties", {}).pop("check_user", None)
                f.write(json.dumps(ft, ensure_ascii=False) + "\n")
                n += 1
            url = data.get("next")
            print(f"  {a}-{m:02d}: {n}/{total}", end="\r", flush=True)
            time.sleep(PAUSA)
    tmp.rename(destino)
    print(f"  {a}-{m:02d}: {n}/{total} guardados")
    return total, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", default="2023-01")
    ap.add_argument("--hasta", default=dt.date.today().strftime("%Y-%m"))
    args = ap.parse_args()
    token = os.environ.get("OSMCHA_TOKEN")
    if not token:
        sys.exit("Falta la variable OSMCHA_TOKEN")
    RAW.mkdir(parents=True, exist_ok=True)
    log = RAW / "descargas.csv"
    nuevo = not log.exists()
    with open(log, "a", newline="") as lf:
        w = csv.writer(lf)
        if nuevo:
            w.writerow(["mes", "total_api", "guardados", "fecha_descarga"])
        for a, m in meses(args.desde, args.hasta):
            if (RAW / f"osmcha_{a}-{m:02d}.jsonl.gz").exists():
                print(f"  {a}-{m:02d}: ya existe, se salta")
                continue
            total, n = descargar_mes(a, m, token)
            w.writerow([f"{a}-{m:02d}", total, n, dt.datetime.now().isoformat(timespec="seconds")])
            lf.flush()


if __name__ == "__main__":
    main()
