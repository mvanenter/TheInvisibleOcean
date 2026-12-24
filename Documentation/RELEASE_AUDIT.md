# Publication decision · 15 December 2026

**Candidate for owner review only.** The public branch covers noncommercial apparent fishing research. The verified target is mvanenter/TheInvisibleOcean, public, default main, with no branch heads on inspection. No push or Pages change was made. Use main and /docs only after approval. Verify the URL after the build.

The allowlist uses Phase 2 fishing values, fishing-only destinations, public geography, original code, redacted prompts and newly generated public artwork. It never copies Phase3/WebApp. Static payloads consist of land, simplified limits, fishing metadata, H3 IDs, shape coordinates and annual, monthly and seasonal values. No tile server, credentials or conservation endpoint is required.

Excluded are all raw observations, original ZIPs, private reports, Earth Engine state, geodatabases, GIS projects, historical snapshots, conservation geometries, rankings, gradients, regional case products, full poster, original screenshots and private viewer. The public screenshots are new captures. The original manual poster and original research remain unchanged locally.

Changes from source include the responsive time controls, seasonal export, attribution, removal of a pending-data control, release tests and figure. Two historical count checks use runtime input counts in public code to avoid embedding private totals. Original copies are preserved privately. See [eligibility inventory](../configuration/eligibility.csv). The inventory covers itself by role. External manifests record final hashes to avoid circular self-hashing.

## WDPA safeguards

Keep original WDPA files and all protected area geometries outside the public checkout. This includes clipped, dissolved and simplified boundaries, vector tiles, embedded PDF layers and the private Conservation_A2 poster. Keep the citation in [the methodology](METHODOLOGY.md). Review text and source code for embedded records before staging.

In a new clone, check for existing hooks before enabling the local guard with `git config --local core.hooksPath .githooks`. Run `python3 tests/check_publication.py` from the root after staging changes. It checks the Git index, including the public file IDs recorded in `configuration/public-blobs.json`. For a changed public file, inspect the actual content and provenance before updating its entry with the ID from `git rev-parse :path/to/file`. Never approve WDPA records or protected area geometries.

Publish only reviewed committed files. Check release attachments and any separately hosted downloads manually. Ignored files can still be uploaded by copying a working directory.
