# Choosing spatial support

Add 0.05° to both southwest coordinates. The working square runs from the original corner to that corner plus 0.1° in each direction. Store H3 identifiers as strings. Split display polygons at the date line. Account for polar display limits separately.

The 2024 comparison used 1,161,992 positive squares. Assign interiors directly, then approximate boundary allocation with 4 × 4 samples uniformly spaced in longitude and sine latitude. Half the sum of absolute cell changes divided by global hours estimates net redistribution.

| Resolution | Net redistribution | Top 1% overlap |
|---|---:|---:|
| 3 | 0.90% | 98.48% |
| 4 | 3.59% | 98.04% |
| 5 | 13.59% | 90.34% |

Resolution 4 retains more regional detail than 3 with substantially less assignment sensitivity than 5. Use centre totals for the primary atlas and the weighted run for sensitivity. Whole-cell density becomes conservative near land. [Allocation table](../results/allocation.csv)
