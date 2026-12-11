# NYC taxi trip duration

[Try the estimator](https://alymohamed0.github.io/nyc-taxi-duration/) · [Portfolio](https://alymohamed0.github.io/my-portfolio-/#taxi) · [Evaluation results](metrics.json)

How reliable is a pickup-time estimate on a trip across town? I tested a gradient-boosted model against a lookup table on **234,136 trips from June 2016**. The model reduced mean absolute error by **14.7%**, from 6.27 to 5.34 minutes. It beat the lookup table in every pickup-hour group.

![Share of estimates within five minutes by distance](accuracy.svg)

A single accuracy figure hides an important difference. A five-minute margin covered **89.66%** of trips under 2 km and only **49.85%** of trips at least 10 km long. The demo shows the relevant historical rate alongside each estimate. It is a group statistic, not a prediction interval for a specific ride.

## Test design

- **Source** — the labelled `train.csv` from [Kaggle's NYC Taxi Trip Duration competition](https://www.kaggle.com/competitions/nyc-taxi-trip-duration/data). The competition test file is unused. No individual trip records are included here.
- **Scope** — 1,458,644 records before filtering. Both endpoints must fall within 40.50–40.95° N and 74.27–73.68° W, leaving 1,457,633 records. This rectangle is an approximate study area.
- **Split** — 1,216,372 training rides from January 1 through May 30. May 31 is a gap to allow labels to become available. The script checks completion times before evaluating June. The split follows pickup time.
- **Reference** — median training duration by 0.5 km distance bin, hour and weekend flag. Distances ≥30 km share a bin. Unseen combinations use the overall training median.
- **Model** — 160 histogram gradient boosting iterations on log-transformed seconds. Features are the two endpoints, great-circle distance, a grid-distance approximation, bearing, pickup hour and weekday. The destination is assumed known at booking.
- **Evaluation** — scores use minutes on the original scale. The main result retains extreme durations. As a sensitivity check only, excluding 381 June trips longer than two hours brings reference and model errors to 4.22 and 3.29 minutes. The unusually long tail makes the mean sensitive to a small number of trips.

| June sample | Trips | Reference MAE | Model MAE | Within 5 min |
|---|---:|---:|---:|---:|
| All | 234,136 | 6.27 min | 5.34 min | 81.73% |
| Weekdays | 172,564 | 6.35 min | 5.38 min | 80.77% |
| Weekends | 61,572 | 6.02 min | 5.25 min | 84.43% |

## Reproduce

Use Python 3.13 and the pinned packages in a virtual environment. Download the labelled file separately through Kaggle.

```sh
python -m pip install -r requirements.txt
python evaluate.py /path/to/train.csv
python chart.py
python -m unittest
node verify.cjs
```

The training script regenerates `metrics.json` and `model.js`. The latter contains numeric tree splits and three landmark checks. The Node test compares the browser predictor with the Python model. Open `index.html` directly to use the estimator offline.

This is a historical case study. The estimator has no real-time traffic, street routing, weather or current travel information. Evaluation covers one held-out month and does not establish performance in other seasons or cities.
