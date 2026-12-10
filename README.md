# OSMCha vandalism dataset (thesis evidence)

Data access evidence for my master's thesis: *Detección de vandalismo en OpenStreetMap mediante aprendizaje automático, usando las revisiones humanas de OSMCha* (Maestría en Inteligencia Artificial, FIIS UNI).

The goal is to train a model that predicts if an OpenStreetMap (OSM) changeset is **harmful** or **good**, using the labels that human reviewers add in [OSMCha](https://osmcha.org).

## Files

| File | Content |
|---|---|
| `descargar_muestra_osmcha.py` | Script that downloads a labeled sample from the OSMCha API and counts labeled changesets per year. |
| `data/volumen_por_anio.csv` | Number of reviewed changesets per year (2023–2026): harmful, good, and harmful not flagged by any OSMCha rule (`is_suspect = False`). Query date: 2026-12-10. |
| `data/muestra_publica.csv` | 200 reviewed changesets (100 harmful, 100 good) from 2026-11-25 to 2026-11-29. Changeset ids, user names, user ids and comments are removed. |
| `data/ejemplos/osmchange_good_192635691.osc` | Example of the edit-level data (osmChange XML) from the public OSM API for one changeset labeled good. |

## Columns in `muestra_publica.csv`

- **Inputs:** `date`, `editor`, `source`, `imagery_used`, `create`, `modify`, `delete`, `area`
- **Baseline (OSMCha rules):** `is_suspect`, `reasons`
- **Label:** `harmful` (True / False)

The 50/50 split is on purpose, to show both classes. The real share of harmful changesets is about 27%.

## Run the script

You need a personal OSMCha API token (get it from your profile on osmcha.org).

```bash
OSMCHA_TOKEN=<your token> python3 descargar_muestra_osmcha.py
```

It uses only the Python standard library. The raw output files have user names, so they are in `.gitignore`.

## Data license

OpenStreetMap data © OpenStreetMap contributors, available under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/).
