# ha-recorder

Home Assistant sensor history archiver for long-term local storage.

## What It Does

`ha_recorder fetch` downloads incremental history for configured sensors from Home Assistant and stores it under `ha-data/` in compact per-day binary files.

`ha_recorder dump` reads one local day file and prints decoded timestamps and values.

It is intended to run from `cron`. As long as the job runs more frequently than Home Assistant's history purge window, old data can be archived before HA removes it.

## Requirements

- Python 3.13+
- Home Assistant long-lived access token

## Config

Example `config.toml`:

```toml
ha_url = "http://homeassistant.local:8123"
api_token = "YOUR_LONG_LIVED_ACCESS_TOKEN"
timezone = "Asia/Shanghai"
data_dir = "ha-data"
initial_lookback_days = 7

[[sensors]]
entity_id = "binary_sensor.door"
kind = "bool"

[[sensors]]
entity_id = "sensor.energy_today"
kind = "uint"
```

Supported kinds:

- `bool`: stores `unknown=0`, `unavailable=1`, `off=2`, `on=3`
- `uint`: stores `unknown=0`, `unavailable=1`, numeric values as `round(value) + 2`

Non-numeric values for `uint` sensors are skipped with a warning.

If `--config` is omitted, the tool uses `config.toml` from the repository root, resolved relative to the package's script location.

## Usage

```bash
python -m ha_recorder fetch
python -m ha_recorder fetch --config /path/to/config.toml
```

Verbose logging:

```bash
python -m ha_recorder --verbose fetch --config /path/to/config.toml
```

Dump a local day file:

```bash
python -m ha_recorder dump binary_sensor.door --date 2026-03-31
python -m ha_recorder dump binary_sensor.door --date "2026-03-30 to 2026-04-01"
python -m ha_recorder dump binary_sensor.door --date "before 2026-03-31"
python -m ha_recorder dump binary_sensor.door --date "after 2026-03-31"
```

`--date` accepts a single local day, an inclusive range `X to Y`, or open-ended ranges `before X` and `after Y`.

Example `cron` entry:

```cron
0 */6 * * * cd ~/src/ha-recorder && /usr/bin/python3 -m ha_recorder fetch
```

## Storage Layout

Files are stored as:

```text
ha-data/{sensor_name}/{year}/{mm}-{dd}
```

`sensor_name` is the entity id with URL-style escaping for unsafe path characters.

## Binary Format

Each file contains:

1. 3-byte magic: `HAR`
2. 1-byte sensor kind
3. Day start UNIX timestamp in VLQ form
4. Repeated `(delta_seconds, encoded_value)` VLQ pairs

`delta_seconds` is relative to the day's local midnight for the first record, and relative to the previous record for later entries.

## Notes

- Initial fetch defaults to the last 7 days if no local data exists.
- Day boundaries are based on the configured HA timezone.
- Current implementation supports only `bool` and non-negative rounded numeric sensors.
