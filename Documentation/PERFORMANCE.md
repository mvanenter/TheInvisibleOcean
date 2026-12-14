# Reading the timing record

The 36 monthly rows in [validation.csv](../results/validation.csv) sum to 101.5611 s. The highest process peak working set was 693.76 decimal MB. Each sample is a process high-water mark, so summing peak memory would be misleading.

| Calendar year | Cumulative monthly seconds |
|---|---:|
| 2022 | 35.16 |
| 2023 | 30.71 |
| 2024 | 35.69 |

The January 2024 pilot processed 1,080,918 records in 8.46 seconds and reported 390.27 MB. It is included once. The three weighting passes took 33.65 seconds separately. Timing excludes network waits, GIS rendering and the later private analysis. These original measurements are hardware dependent. The release audit recomputed the summaries without rerunning ingestion.
