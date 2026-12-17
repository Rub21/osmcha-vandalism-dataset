"""Paso 2: convierte los archivos crudos de OSMCha en una tabla lista para entrenar.

Uso:
    python3 scripts/02_preparar_dataset.py

Entrada:  data/raw/osmcha_AAAA-MM.jsonl.gz  (paso 1)
Salidas:
    data/processed/changesets.csv.gz     tabla completa, una fila por changeset (local, no se sube)
    data/processed/muestra_procesada.csv 1,000 filas sin id de changeset ni usuario (se sube como evidencia)
    data/processed/diagnostico.md        conteos, nulos, duplicados, clases y partición

Reglas de preparación:
1. Quitar duplicados por id de changeset.
2. Quitar campos que escribe el revisor (fuga de información): checked, check_date, tags,
   reviewed_features y comments_count (los comentarios suelen llegar después de la revisión).
3. Quitar nombres de usuario; el uid se reemplaza por un hash.
4. Convertir "Not reported" y textos vacíos a nulo.
5. Separar la salida de las reglas de OSMCha (is_suspect, reasons) con el prefijo regla_:
   son la línea base, no variables del modelo.
6. Partición temporal: train 2023-01..2025-06, val 2025-07..2025-12, test 2026.
"""
import glob
import gzip
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
NULOS = {"", "not reported", "none", "null"}


def nulo(v):
    if v is None:
        return None
    v = str(v).strip()
    return None if v.lower() in NULOS else v


def editor_familia(e):
    if not e:
        return None
    e = e.lower()
    for k in ("id", "josm", "streetcomplete", "osmand", "organic maps", "every door", "rapid",
              "vespucci", "go map", "potlatch", "mapcomplete", "level0", "maps.me", "osm go"):
        if e.startswith(k):
            return k
    return "otro"


def particion(fecha):
    if fecha < "2025-07":
        return "train"
    if fecha < "2026-01":
        return "val"
    return "test"


def fila(ft):
    p = ft.get("properties", {})
    meta = p.get("metadata") or {}
    tc = p.get("tag_changes") or {}
    coords = (ft.get("geometry") or {}).get("coordinates") or [[]]
    xs = [c[0] for c in coords[0]] or [0]
    ys = [c[1] for c in coords[0]] or [0]
    c, mo, d = int(p.get("create") or 0), int(p.get("modify") or 0), int(p.get("delete") or 0)
    total = c + mo + d
    comment = nulo(p.get("comment"))
    fecha = p.get("date") or ""
    try:
        cs_count = int(meta.get("changesets_count")) if meta.get("changesets_count") is not None else None
    except ValueError:
        cs_count = None
    return {
        "id": ft.get("id"),
        "date": fecha,
        "anio": fecha[:4],
        "hora": int(fecha[11:13]) if len(fecha) >= 13 else None,
        "dia_semana": pd.Timestamp(fecha).day_of_week if fecha else None,
        "uid_hash": hashlib.sha256(str(p.get("uid")).encode()).hexdigest()[:12],
        # changeset
        "editor_familia": editor_familia(nulo(p.get("editor"))),
        "n_create": c, "n_modify": mo, "n_delete": d, "n_total": total,
        "ratio_delete": d / total if total else 0.0,
        "comment_len": len(comment) if comment else 0,
        "source_nulo": nulo(p.get("source")) is None,
        "imagery_nulo": nulo(p.get("imagery_used")) is None,
        "area": p.get("area"),
        "log_area": math.log10(p["area"] + 1e-9) if p.get("area") is not None else None,
        "bbox_ancho": max(xs) - min(xs), "bbox_alto": max(ys) - min(ys),
        "n_tag_keys": len(tc),
        "cambia_name": "name" in tc,
        "tiene_hashtags": bool(meta.get("hashtags")),
        "n_warnings": sum(int(v) for k, v in meta.items() if k.startswith("warnings:") and str(v).isdigit()),
        "walkthrough": "ideditor:walkthrough_started" in meta,
        # usuario
        "user_changesets_count": cs_count,
        "locale": meta.get("locale"),
        # línea base (reglas de OSMCha)
        "regla_is_suspect": bool(p.get("is_suspect")),
        "regla_reasons": "; ".join(r.get("name", "") for r in p.get("reasons") or []),
        "regla_n_reasons": len(p.get("reasons") or []),
        # etiqueta
        "harmful": bool(p.get("harmful")),
        "particion": particion(fecha[:7]),
    }


def main():
    archivos = sorted(glob.glob(str(RAW / "osmcha_*.jsonl.gz")))
    if not archivos:
        raise SystemExit("No hay archivos en data/raw/. Corre primero el paso 1.")
    filas, leidas = [], 0
    for a in archivos:
        with gzip.open(a, "rt", encoding="utf-8") as f:
            for linea in f:
                leidas += 1
                filas.append(fila(json.loads(linea)))
    df = pd.DataFrame(filas)
    dup = int(df.duplicated("id").sum())
    df = df.drop_duplicates("id").sort_values("date").reset_index(drop=True)

    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "changesets.csv.gz", index=False, compression="gzip")
    muestra = df.drop(columns=["id", "uid_hash"]).sample(n=min(1000, len(df)), random_state=42).sort_values("date")
    muestra["date"] = muestra["date"].str[:10]  # solo el día, para no poder ubicar el changeset
    muestra.to_csv(OUT / "muestra_procesada.csv", index=False)

    # ---------- diagnóstico ----------
    L = ["# Diagnóstico del dataset", "",
         f"- Archivos leídos: {len(archivos)} meses ({Path(archivos[0]).name[7:14]} a {Path(archivos[-1]).name[7:14]})",
         f"- Filas leídas: {leidas:,}",
         f"- Duplicados por id quitados: {dup:,}",
         f"- Filas finales: {len(df):,}",
         f"- Columnas: {df.shape[1]}", "",
         "## Clases por año", "",
         "| Año | Good | Harmful | % harmful | Harmful sin regla | % sin regla |", "|---|---|---|---|---|---|"]
    for anio, g in df.groupby("anio"):
        h = g[g.harmful]
        sr = int((~h.regla_is_suspect).sum())
        L.append(f"| {anio} | {int((~g.harmful).sum()):,} | {len(h):,} | {100*len(h)/len(g):.1f}% | "
                 f"{sr:,} | {100*sr/max(len(h),1):.1f}% |")
    h = df[df.harmful]
    sr = int((~h.regla_is_suspect).sum())
    L.append(f"| **Total** | {int((~df.harmful).sum()):,} | {len(h):,} | {100*len(h)/len(df):.1f}% | "
             f"{sr:,} | {100*sr/max(len(h),1):.1f}% |")

    L += ["", "## Partición temporal", "", "| Partición | Periodo | Filas | % harmful |", "|---|---|---|---|"]
    per = {"train": "2023-01 a 2025-06", "val": "2025-07 a 2025-12", "test": "2026"}
    for k in ("train", "val", "test"):
        g = df[df.particion == k]
        L.append(f"| {k} | {per[k]} | {len(g):,} | {100*g.harmful.mean():.1f}% |")

    L += ["", "## Valores nulos (columnas con nulos)", "", "| Columna | Nulos | % |", "|---|---|---|"]
    for col, n in df.isna().sum().items():
        if n:
            L.append(f"| {col} | {n:,} | {100*n/len(df):.1f}% |")
    for col in ("source_nulo", "imagery_nulo"):
        L.append(f"| {col} (\"Not reported\") | {int(df[col].sum()):,} | {100*df[col].mean():.1f}% |")

    # línea base: reglas de OSMCha
    tp = int((df.harmful & df.regla_is_suspect).sum())
    fp = int((~df.harmful & df.regla_is_suspect).sum())
    fn = int((df.harmful & ~df.regla_is_suspect).sum())
    prec, rec = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
    L += ["", "## Línea base: reglas de OSMCha (is_suspect)", "",
          f"- Precisión: {prec:.3f}", f"- Recall: {rec:.3f}",
          f"- F1: {2*prec*rec/max(prec+rec,1e-9):.3f}",
          "- Ojo: los revisores eligen qué revisar, muchas veces filtrando por reglas; el dataset no es una muestra aleatoria (sesgo de selección).", "",
          "## Variables por clase (mediana)", "", "| Variable | Good | Harmful |", "|---|---|---|"]
    for col in ("n_total", "n_delete", "ratio_delete", "comment_len", "n_tag_keys", "user_changesets_count", "log_area"):
        L.append(f"| {col} | {df.loc[~df.harmful, col].median():.2f} | {df.loc[df.harmful, col].median():.2f} |")

    L += ["", "## Editores más usados", "", "| Editor | Filas | % harmful |", "|---|---|---|"]
    for ed, g in df.groupby("editor_familia", dropna=False).harmful.agg(["size", "mean"]) \
                   .sort_values("size", ascending=False).head(8).iterrows():
        L.append(f"| {ed} | {int(g['size']):,} | {100*g['mean']:.1f}% |")

    (OUT / "diagnostico.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
