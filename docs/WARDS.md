# Loading the official wards (JNN-041)

The program now uses **test squares**, not real borders. Use this page when the Nagar Nigam gives the official file.

## 1. What to ask the Nagar Nigam for

| File | What is in it |
|---|---|
| Wards, **GeoJSON** | One shape for each of the 150 wards, with ward number, name, Hindi name and zone |
| Zones, **CSV** | Columns `code,name,name_hi` |
| Colonies, **CSV** (optional) | Columns `ward_no,name,name_hi` |

- If they have a Shapefile or KML, ask for GeoJSON in **EPSG:4326** (longitude, latitude).
- Also ask for the **gazette number and date**. They are saved with every border.
- Do not use ward maps from other websites. They show older wards.

## 2. Check the file

Nothing is saved in this step. Run it in `apps/api`:

```
uv run python -m app.import_wards wards.geojson zones.csv --localities colonies.csv
```

If the file names its columns differently, add for example `--number-column WARD --zone-column ZONE_CODE`.

| It prints | What it means | What to do |
|---|---|---|
| `WRONG:` | A missing ward, a number used twice, a broken border, wards that overlap, or a place outside Jaipur | Ask for a corrected file. Nothing is repaired by the program |
| `LOOK:` | A hole between wards, separate pieces, or an unusual size | Look at that place on a map and decide |

## 3. Load the file

Only into a **new, empty database** (after `alembic upgrade head`, without the test data):

```
uv run python -m app.import_wards wards.geojson zones.csv --localities colonies.csv \
  --load --source "Rajasthan Gazette No. ..., date" --valid-from 2026-01-01
```

- If one thing is wrong, nothing is loaded.
- The ward map on the website then loses its "test map" note by itself.

## 4. Check it like a citizen

1. Open `/wards` and compare the map with the official one.
2. For 10 known places in different zones, send a test complaint with the phone's location. The ward must be right.
3. Add the Parshads on the page "Parshads". Use official names only.

**Later changes:** if the wards are drawn again, open complaints need a plan first. This command refuses to load over old wards.
