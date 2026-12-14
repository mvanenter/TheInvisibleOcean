# Local high-density clusters

Restrict 2024 to 18,924 cells recorded in every month. Keep observed zeros. Exclude 369 isolated focal cells. Use self and available first-ring neighbours with binary weights. Within fixed support sizes local sums give the upper-tail ordering of Gi*. Variable neighbourhoods reflect coasts and coverage edges.

Randomly label without replacement from the complete pool, including the focal position. Share null sums by support size. The primary run sorts H3 IDs, seeds NumPy default_rng with 2024 and draws 99,999 samples in first-seen support order. The sensitivity run resets seed 2031 per outcome, processes increasing support sizes and samples 999,999 times in batches up to 50,000, rejecting duplicate indices within a draw.

Use (1 + exceedances including ties)/(1 + draws). Apply Benjamini–Hochberg separately to 18,555 tests per outcome at q ≤ 0.05. Density counts were 465 primary, 462 sensitivity and 461 common. Total-hours counts were 315, 259 and 259. Spatial dependence, unequal observation and the shared reference distribution constrain interpretation. See [primary code](../scripts/Python_Scripts/report.py) and [sensitivity](../scripts/Python_Scripts/sensitivity.py).
