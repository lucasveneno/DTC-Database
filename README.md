
# DTC Database

Tier A — Community Professional Diagnostic Trouble Code database.

This repository provides a structured JSON dataset for automotive diagnostic tools, ECU editors, telemetry systems, and research projects.

## Features

- Normalized DTC dataset
- No duplicate codes
- Generic and manufacturer-specific structure
- Multilingual-ready
- Cloud-sync friendly
- Versioned releases

## Project Structure

```
dtc-database/
 ├ manifest.json
 ├ manufacturers.json
 ├ packs/
 │   └ generic.json
 ├ indexes/
 │   ├ by_code.json
 │   └ search_terms.json
 └ schema/
     └ dtc.schema.json
```

## Example Code

```
P0300
Random/multiple cylinder misfire detected
```

## Future Plans

- Expand dataset to 40k+ codes
- Add manufacturer packs
- Improve metadata
- Add CI validation
- Add generation pipeline

Author: Lucas Veneno
