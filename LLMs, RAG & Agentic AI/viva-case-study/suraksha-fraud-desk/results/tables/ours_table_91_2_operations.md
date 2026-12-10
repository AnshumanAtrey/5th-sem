| model               |   inr_per_million |   inr_per_month |   p95_ms |   new_scam_phishing_recall | explanation        |
|:--------------------|------------------:|----------------:|---------:|---------------------------:|:-------------------|
| TF-IDF + LR         |            150    |          300    |    0.235 |                      0.209 | top-weighted words |
| haiku-5-5 zero-shot |           3104.46 |         6208.92 | 1641.85  |                      0.989 | free-text reason   |
| haiku-5-5 few-shot  |           3783.49 |         7566.97 | 1696.85  |                      1     | free-text reason   |
| opus-5-5 zero-shot  |         100703    |       201406    | 3272.95  |                      1     | free-text reason   |
| opus-5-5 few-shot   |         114490    |       228980    | 1813.95  |                      1     | free-text reason   |
