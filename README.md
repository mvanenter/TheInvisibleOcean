# The Invisible Ocean
### Mapping the global footprint of industrial fishing

**Melanie van Enter** · Independent noncommercial research · 2022–2024

![The 2024 fishing explorer with annual H3 intensity and a monthly profile](assets/world.png)

**How concentrated is recorded fishing activity, how does it vary through the year, and where does it intersect maritime and conservation boundaries?** This public edition follows the AIS signal from monthly fleet records to a global map. It shares the fishing analysis and describes the conservation method. Historical conservation products stay in the private study.

[Public A2 figure](assets/Public_A2.pdf) · [Explorer instructions](Documentation/REPRODUCE.md) · [Publication audit](Documentation/RELEASE_AUDIT.md) · [Research diary](Documentation/AGENTIC_AI_WORKFLOW.md)

## What the observations show

| Year | Fleet-grid records | Apparent fishing hours |
|---|---:|---:|
| 2022 | 13,463,690 | 87,547,852.63 |
| 2023 | 14,560,171 | 111,712,128.69 |
| 2024 | 13,838,619 | 114,382,241.61 |
| **Total** | **41,862,480** | **313,642,222.94** |

Rank the 155,143 observed 2024 H3 cells by apparent hours per square kilometre. The first **538** contain 50.004% of recorded hours. Their combined footprint is 0.286% of the area of observed whole cells. It is a coverage-dependent measure. Ranking by hours alone reaches half in 533 cells.

Of 18,555 cells tested, **465** showed statistically significant high local density at adjusted q ≤ 0.05. **461** passed both permutation runs. The concentration ranking and the significance test answer different questions.

[Annual records](results/annual.csv) · [Monthly profile](results/monthly.csv) · [Concentration](results/concentration.csv) · [Statistics](Documentation/SPATIAL_STATISTICS.md)

## From observations to maps

I set the questions, checked the work and refined the ArcGIS Pro poster. Codex built the processing pipeline and ran validation. ChatGPT supported visual design. Python and DuckDB process one month at a time into Parquet. H3 supplies neighbourhoods, ArcGIS Pro Basic supplies editable layouts and Leaflet renders the static explorer. The recorded monthly passes took 101.56 seconds with a highest recorded process peak of 693.76 MB. [Performance scope](Documentation/PERFORMANCE.md)

AIS reception and vessel participation vary. Classified apparent hours do not cover all fishing or measure catch. Missing months remain missing. Whole-cell area includes land near coasts. [Limitations](Documentation/LIMITATIONS.md)

## Explore and reproduce

Run `python -m http.server 8080 --bind 127.0.0.1 --directory docs` here and visit http://127.0.0.1:8080/. The Pages target is `https://mvanenter.github.io/TheInvisibleOcean/`. Deployment is pending approval and verification.

- [Research design](Documentation/RESEARCH_DESIGN.md) and [methods](Documentation/METHODOLOGY.md) describe the estimands.
- [Data acquisition](Documentation/DATA_ACQUISITION.md), [H3](Documentation/H3_AGGREGATION.md) and [replay](Documentation/REPRODUCE.md) guide use of `scripts/`, `configuration/` and `tests/`.
- [Validation](Documentation/VALIDATION.md) and [troubleshooting](Documentation/TROUBLESHOOTING.md) distinguish the original work from release checks.
- [Cartography](Documentation/CARTOGRAPHY.md) explains the public figure in `assets/`. [Prompts](prompts/README.md) document the brief.

Adapted from [Global Fishing Watch (2025), v3](https://doi.org/10.5281/zenodo.14982712), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Boundaries adapted from [VLIZ (2023)](https://doi.org/10.14284/632), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Land from Natural Earth. See [sources](Documentation/SOURCES.md) and [rights by component](Documentation/DATA_LICENSING.md).
