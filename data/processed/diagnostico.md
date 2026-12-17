# Diagnóstico del dataset

- Archivos leídos: 48 meses (2023-01 a 2026-12)
- Filas leídas: 207,450
- Duplicados por id quitados: 0
- Filas finales: 207,450
- Columnas: 31

## Clases por año

| Año | Good | Harmful | % harmful | Harmful sin regla | % sin regla |
|---|---|---|---|---|---|
| 2023 | 33,949 | 17,080 | 33.5% | 6,584 | 38.5% |
| 2024 | 54,886 | 14,934 | 21.4% | 5,042 | 33.8% |
| 2025 | 35,912 | 11,782 | 24.7% | 3,400 | 28.9% |
| 2026 | 27,192 | 11,715 | 30.1% | 3,135 | 26.8% |
| **Total** | 151,939 | 55,511 | 26.8% | 18,161 | 32.7% |

## Partición temporal

| Partición | Periodo | Filas | % harmful |
|---|---|---|---|
| train | 2023-01 a 2025-06 | 147,381 | 25.8% |
| val | 2025-07 a 2025-12 | 21,162 | 27.6% |
| test | 2026 | 38,907 | 30.1% |

## Valores nulos (columnas con nulos)

| Columna | Nulos | % |
|---|---|---|
| editor_familia | 63 | 0.0% |
| area | 44 | 0.0% |
| log_area | 44 | 0.0% |
| user_changesets_count | 89,124 | 43.0% |
| locale | 50,127 | 24.2% |
| source_nulo ("Not reported") | 108,190 | 52.2% |
| imagery_nulo ("Not reported") | 85,935 | 41.4% |

## Línea base: reglas de OSMCha (is_suspect)

- Precisión: 0.454
- Recall: 0.673
- F1: 0.542
- Ojo: los revisores eligen qué revisar, muchas veces filtrando por reglas; el dataset no es una muestra aleatoria (sesgo de selección).

## Variables por clase (mediana)

| Variable | Good | Harmful |
|---|---|---|
| n_total | 3.00 | 7.00 |
| n_delete | 0.00 | 0.00 |
| ratio_delete | 0.00 | 0.00 |
| comment_len | 33.00 | 24.00 |
| n_tag_keys | 2.00 | 2.00 |
| user_changesets_count | 605.00 | 23.00 |
| log_area | -5.98 | -5.11 |

## Editores más usados

| Editor | Filas | % harmful |
|---|---|---|
| id | 113,679 | 35.6% |
| josm | 35,781 | 21.4% |
| streetcomplete | 34,340 | 2.1% |
| otro | 7,809 | 36.3% |
| rapid | 4,447 | 13.5% |
| go map | 2,164 | 25.4% |
| organic maps | 2,153 | 48.1% |
| every door | 2,109 | 5.7% |
