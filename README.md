Next steps:
- modifying weight by
-   1. Recency weighting : Newer news matters more.
      ```
       days_old = (datetime.now() - published_date).days
       recency_weight = max(0.1, 1 - days_old / 7)
      ```
    3. Source credibility weighting
```
         source_weights = {
        "Bloomberg": 1.2,
        "Reuters": 1.1,
        "CNBC": 1.1,
        "Seeking Alpha": 1.0,
        "Reddit": 0.6,
        "Unknown": 0.5
    }
    weight = source_weights.get(source, 0.8)
```
