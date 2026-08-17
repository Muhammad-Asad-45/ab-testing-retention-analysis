# A/B Testing: Mobile Game Retention Analysis

A full statistical analysis of a real mobile game A/B test — does moving the first progression gate from level 30 to level 40 change player retention? The analysis goes beyond "run a test, check p<0.05": it verifies the randomization was clean before trusting any result, cross-validates the parametric test against bootstrap resampling, and proves — with this exact data — why checking significance daily and stopping early is a real methodological trap, not a textbook warning.

## Problem

Cookie Cats, a real mobile puzzle game by Tactile Entertainment, tested moving its first forced-wait "gate" from level 30 to level 40. Product and growth teams make calls like this constantly, and getting the statistics wrong in either direction is costly: shipping a change that quietly hurts retention, or reversing a good change because of a false-positive read.

## Dataset

The real [Cookie Cats A/B test dataset](https://www.datacamp.com/projects/184) (Tactile Entertainment / DataCamp) — 90,189 players randomly assigned to `gate_30` (control) or `gate_40` (treatment) on install. See [`data/README.md`](data/README.md) for column details.

## Questions answered

1. Did the random assignment actually produce a clean 50/50 split? (Sample Ratio Mismatch check)
2. Does moving the gate change 1-day retention? 7-day retention?
3. Do a classical two-proportion z-test and a bootstrap resampling method agree?
4. Does the effect differ for casual vs. heavily engaged players?
5. What would have happened if someone had checked significance daily and stopped as soon as it looked significant?

## Technologies

Python · pandas · NumPy · SciPy (`stats.chisquare`, `stats.norm`) · Matplotlib · Seaborn · Jupyter

## Methodology

1. **Data cleaning** (`src/clean_data.py`) — checked for duplicate `userid`s (none found), flagged (not dropped) one extreme outlier: a player with 49,854 game rounds logged in 14 days, roughly one round every 24 seconds non-stop for two weeks.
2. **Sample Ratio Mismatch check** — a chi-square goodness-of-fit test on group sizes, run *before* trusting any retention comparison. If randomization is broken, nothing downstream matters.
3. **Two-proportion z-tests** on `retention_1` and `retention_7`, comparing `gate_30` vs. `gate_40`.
4. **Bootstrap resampling** (10,000 resamples) of the retention difference, to cross-validate the z-test's normal-approximation assumption with a distribution-free method.
5. **Engagement-segment breakdown** — splitting players by `sum_gamerounds` (light / casual / regular / heavy) to check whether the effect is uniform or concentrated in one group.
6. **Peeking simulation** — recomputing the `retention_1` p-value at 40 checkpoints as the sample grows from 500 to the full 90,189 players, to demonstrate the real cost of checking significance daily instead of once on a pre-committed sample.

## Key findings

| Question | Result |
|---|---|
| Sample Ratio Mismatch | 50.44% / 49.56% split — technically flagged at p<0.01 (p=0.0086), but the magnitude is trivial and doesn't explain the retention results |
| 1-day retention | gate_30 = 44.82%, gate_40 = 44.23% — **not significant** (p=0.074) |
| 7-day retention | gate_30 = 19.02%, gate_40 = 18.20% — **significant** (p=0.0016), gate_40 is worse |
| Bootstrap cross-check | 1-day CI crosses zero [-1.24, +0.06]pp; 7-day CI excludes zero [-1.33, -0.31]pp — agrees with the z-test on both |
| Segment effect | Concentrated in casual (12.03%→10.81%) and regular (47.58%→44.70%) players; light and heavy players are essentially unaffected |
| Peeking simulation | An analyst checking daily would have stopped at n≈11,998 and declared 1-day retention significant — a false positive the full sample (p=0.074) does not support |

## Business recommendation

**Keep the gate at level 30.** Moving it to level 40 produces no measurable 1-day benefit and significantly reduces 7-day retention, concentrated in exactly the casual-to-regular players a game most needs to convert into long-term users. Any future gate-placement test should pre-register a sample size and analysis date rather than monitoring significance daily — this dataset shows that habit would have reversed the correct conclusion.

## Repository structure

```
ab-testing-retention-analysis/
├── data/
│   ├── raw/cookie_cats.csv
│   ├── processed/cookie_cats_clean.csv
│   └── README.md
├── notebooks/
│   └── ab_test_analysis.ipynb
├── src/
│   ├── clean_data.py
│   └── analysis.py
├── reports/
│   ├── figures/
│   │   ├── 01_gamerounds_distribution.png
│   │   ├── 02_bootstrap_distributions.png
│   │   ├── 03_retention_by_group.png
│   │   ├── 04_segment_analysis.png
│   │   └── 05_peeking_simulation.png
│   └── metrics.json
├── requirements.txt
├── .gitignore
└── README.md
```

## How to run

```bash
pip install -r requirements.txt
python src/clean_data.py
python src/analysis.py
jupyter notebook notebooks/ab_test_analysis.ipynb
```

## Resume bullets

- Ran a full statistical analysis of a real 90,189-player mobile game A/B test, including a pre-analysis Sample Ratio Mismatch check to validate randomization before trusting downstream results
- Cross-validated two-proportion z-tests against 10,000-resample bootstrap confidence intervals, finding a significant 7-day retention drop (p=0.0016) concentrated in casual/regular player segments
- Simulated the effect of repeated significance testing ("peeking"), demonstrating a concrete false-positive scenario the real data would have produced under that practice

## Potential interview questions this project prepares you for

- "How do you know your A/B test's randomization actually worked?" → Sample Ratio Mismatch / chi-square goodness-of-fit check
- "What's the peeking problem, and why does it matter?" → walk through the exact simulation and the false-positive it produces at n≈12,000
- "Why would you bootstrap a result you already have a p-value for?" → cross-validating a normal-approximation assumption with a distribution-free method
- "A metric is significant overall but you suspect it's uneven across segments — how do you check?" → the engagement-segment breakdown showing the effect is concentrated in casual/regular players

## Difficulty level

Intermediate/advanced — goes beyond a single hypothesis test to include experiment-validity checks (SRM), cross-validation between two statistical methods, and a concrete demonstration of a common methodological error.

## Portfolio value

The only project in this portfolio demonstrating formal experimentation/hypothesis-testing skills for a business decision — a distinct and commonly screened-for Data Analyst/Data Scientist competency that dashboards and predictive models don't cover.

## Skills this project proves

Hypothesis testing (two-proportion z-test) · experiment validity checks (Sample Ratio Mismatch) · bootstrap resampling · statistical vs. practical significance · segment analysis · understanding and demonstrating the risks of repeated significance testing
