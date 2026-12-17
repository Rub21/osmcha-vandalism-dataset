# OSMCha vandalism dataset (thesis evidence)

Data access evidence for my master's thesis: *Detección de vandalismo en OpenStreetMap mediante aprendizaje automático, usando las revisiones humanas de OSMCha* (Maestría en Inteligencia Artificial, FIIS UNI).

The goal is to train a model that predicts if an OpenStreetMap (OSM) changeset is **harmful** or **good**, using the labels that human reviewers add in [OSMCha](https://osmcha.org).

## Files

| File | Content |
|---|---|
| `scripts/01_descargar_osmcha.py` | Step 1: downloads all reviewed changesets from OSMCha, month by month. |
| `scripts/02_preparar_dataset.py` | Step 2: cleans the data, builds features, splits by date and writes a diagnostic. |
| `data/processed/diagnostico.md` | Counts, nulls, duplicates, classes per year, split sizes and the OSMCha rules baseline. |
| `data/processed/muestra_procesada.csv` | 1,000 processed rows (no ids, no user data). |
| `descargar_muestra_osmcha.py` | Script that downloads a labeled sample from the OSMCha API and counts labeled changesets per year. |
| `data/volumen_por_anio.csv` | Number of reviewed changesets per year (2023–2026): harmful, good, and harmful not flagged by any OSMCha rule (`is_suspect = False`). Query date: 2026-12-10. |
| `data/muestra_publica.csv` | 200 reviewed changesets (100 harmful, 100 good) from 2026-11-25 to 2026-11-29. Changeset ids, user names, user ids and comments are removed. |
| `data/ejemplos/osmchange_good_192635691.osc` | Example of the edit-level data (osmChange XML) from the public OSM API for one changeset labeled good. |

## Columns in `muestra_publica.csv`

- **Inputs:** `date`, `editor`, `source`, `imagery_used`, `create`, `modify`, `delete`, `area`
- **Baseline (OSMCha rules):** `is_suspect`, `reasons`
- **Label:** `harmful` (True / False)

The 50/50 split is on purpose, to show both classes. The real share of harmful changesets is about 27%.

## Pipeline (week 14)

Two steps. Run them from the repository folder.

```bash
pip install -r requirements.txt

# Step 1: download every reviewed changeset, month by month (resumable)
OSMCHA_TOKEN=<your token> python3 scripts/01_descargar_osmcha.py --desde 2023-01 --hasta 2026-12

# Step 2: clean the data, build features, split by date, write the diagnostic
python3 scripts/02_preparar_dataset.py
```

| Step | Input | Output |
|---|---|---|
| 1. Download | OSMCha API (token) | `data/raw/osmcha_YYYY-MM.jsonl.gz`, `data/raw/descargas.csv` (local only, has user names) |
| 2. Prepare | `data/raw/` | `data/processed/changesets.csv.gz` (local only), `data/processed/muestra_procesada.csv`, `data/processed/diagnostico.md` |

Step 2 rules:

1. Remove duplicate changeset ids.
2. Drop fields written by the reviewer, so the model can't see the answer: `checked`, `check_date`, `tags`, `reviewed_features`, `comments_count`.
3. Remove user names and replace the user id with a hash.
4. Turn "Not reported" and empty text into null.
5. Keep the OSMCha rule output (`is_suspect`, `reasons`) as `regla_*` columns. It's the baseline, not a model input.
6. Split by date: train 2023-01 to 2025-06, validation 2025-07 to 2025-12, test 2026.

`muestra_procesada.csv` has 1,000 random rows without changeset id, user hash or exact time.

## Run the first sample script (week 13)

You need a personal OSMCha API token (get it from your profile on osmcha.org).

```bash
OSMCHA_TOKEN=<your token> python3 descargar_muestra_osmcha.py
```

It uses only the Python standard library. The raw output files have user names, so they are in `.gitignore`.

## Data license

OpenStreetMap data © OpenStreetMap contributors, available under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/).
