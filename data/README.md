# Data

## Raw

`raw/cookie_cats.csv` — the real Cookie Cats A/B test dataset, published by Tactile Entertainment via [DataCamp](https://www.datacamp.com/projects/184) and mirrored at [ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats](https://github.com/ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats). 90,189 rows, one per player.

| Column | Description |
|---|---|
| `userid` | Unique player ID |
| `version` | `gate_30` (control, gate at level 30) or `gate_40` (treatment, gate at level 40) |
| `sum_gamerounds` | Number of game rounds played in the first 14 days after install |
| `retention_1` | Did the player come back and play 1 day after install? |
| `retention_7` | Did the player come back and play 7 days after install? |

## Processed

`processed/cookie_cats_clean.csv` — output of `src/clean_data.py`. Same 90,189 rows (no duplicate `userid`s were found) plus one added column:

| Column | Description |
|---|---|
| `is_extreme_outlier` | `True` for the single player with >45,000 rounds in 14 days (flagged, not dropped) |
