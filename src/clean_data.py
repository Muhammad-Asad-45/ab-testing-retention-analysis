import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "cookie_cats.csv"
OUT_PATH = ROOT / "data" / "processed" / "cookie_cats_clean.csv"

OUTLIER_ROUNDS_THRESHOLD = 45000


def main():
    df = pd.read_csv(RAW_PATH)

    before = len(df)
    dupe_users = df["userid"].duplicated().sum()
    df = df.drop_duplicates(subset="userid")

    outlier_mask = df["sum_gamerounds"] > OUTLIER_ROUNDS_THRESHOLD
    n_outliers = int(outlier_mask.sum())
    df["is_extreme_outlier"] = outlier_mask

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_PATH, index=False)

    print(f"Dropped {before - len(df)} duplicate user rows ({dupe_users} duplicate userids found)")
    print(f"Flagged {n_outliers} extreme outlier(s) (>{OUTLIER_ROUNDS_THRESHOLD} rounds in 14 days) -- kept in data, flagged not removed")
    print(f"Saved {len(df)} rows -> {OUT_PATH}")
    print(df["version"].value_counts())


if __name__ == "__main__":
    main()
