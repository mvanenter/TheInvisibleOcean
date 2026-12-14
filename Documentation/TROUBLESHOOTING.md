# Recovery notes

- A blank map under file URLs usually indicates blocked fetch requests. Serve docs over HTTP. Check the network panel for local/values.bin and local/seasons.bin. Keep all paths relative and preserve .nojekyll.
- A seasonal popup must show hours before division by km². The atlas seasonal columns already contain density. The release uses h3_season.parquet hours and tests the conversion against those columns.
- If an archive fails its checksum, stop before processing. Compare provider metadata and use a separate clean build. Monthly checkpoints check code, archive member and output digests.
- Check the high-seas coordinate order with axis_order.py before maritime analysis. Direct rasterisation was replaced with scanline processing for the EEZ layer.
- The historical overlay recovered from a degenerate polygon ring using strip clipping and a GEOS fallback. Use resume.py with compatible saved tiles. Never share a tile store across changed inputs. Multipart display copies resolved a direct ArcGIS import failure.
- A Pages 404 before configuration is expected only after the repository and user permissions are verified. Do not bypass Git ownership checks. Use an owned directory and recheck the remote history.
