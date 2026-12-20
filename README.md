# Media Weighting Script

Updates the lucos media API with a weighting for each track to indicate how likely it should be that a given track gets selected for random playing.

## Factors which affect the weighting of a track

* The rating given to the track
* Non-music formats are less likely to be played (eg podcasts, sound effects)
* Tracks `about` or `associatedWith` a festival that is currently in season get a large boost (`mentions` gets a smaller one)
* Tracks `about` or `associatedWith` a festival with a known season are less likely to be played outside it, scaled by how long the season is (a 31-day season like Christmas gives ÷100; shorter seasons give less). Festivals with no known season (e.g. Easter) are never penalised

## Access log format

Every request produces a single log line:

```
[YYYY-MM-DD HH:MM:SS] LEVEL METHOD /path STATUS_CODE Xms
```

For example:

```
[2026-05-19 17:18:00] INFO POST /weight-track 200 42ms
[2026-05-19 17:18:01] INFO GET /_info 200 1ms
```

Responses that take `≥ 1000ms` are prefixed `SLOW:` and logged at WARN level (yellow), making them easy to grep:

```
[2026-05-19 17:18:02] WARN SLOW: POST /weight-track 200 1234ms
```

Grep targets: `SLOW:` for slow responses; the status code (e.g. `500`) for errors.

## Testing

Run the full test suite with:

```
./run_tests.sh
```

All test files live in `src/`:

| File | What it tests |
|---|---|
| `test_logic.py` | Weighting calculations in `logic.py` |
| `test_auth.py` | Authentication middleware in `server.py` |
| `test_webhook.py` | Webhook handler in `server.py` |
| `test_media_api.py` | SSRF guard and redirect handling in `media_api.py` |
| `test_festival_compare.py` | Bucketing logic in `festival_compare.py` |

## Comparing festival collections with tags

`compare-festivals.py` is a read-only report comparing the `christmas`/`halloween` collections (and any extras) with tracks tagged `about`/`associatedWith` the matching eolas festival. It never writes a weighting or tag, and prints track ids and counts only (no titles or paths).

Dev can't reach a media API, so run it in production, where the container holds a read key:

```
docker exec lucos_media_weightings pipenv run python -u /home/jobrunner/compare-festivals.py [slug=festival_uri ...]
```

`christmas` (festival/1) and `halloween` (festival/2) are built in; add others as arguments, e.g. `eurovision=https://eolas.l42.eu/metadata/festival/{id}/`.

## Dependencies

* docker
* docker compose

## Remote Dependencies

* [lucos_media_metadata_api](https://github.com/lucas42/lucos_media_metadata_api)

## Build-time Dependencies (Installed by Dockerfile)

* [python 3](https://www.python.org/download/releases/3.0/)

## Running
`nice -19 docker compose up -d --no-build`

## Running script without cron

To test the script logic with worrying about cronjobs.

Set `entrypoint: pipenv run python -u all-tracks.py` in the docker compose file (or equivalent)

## Running locally

Run `pipenv install` to setup

`pipenv run python all-tracks.py`


## Environment Variables
For local development, these should be stored in a .env file

* _**MEDIA_API**_ URL of an instance of [lucos_media_metadata_api](https://github.com/lucas42/lucos_media_metadata_api)
* _**PORT**_ The TCP port to the run the HTTP server on.

## File structure

* `Dockerfile`, `Pipfile`, `Pipfile.lock` and the `.circleci` directory are used at build time
* `src` directory holds the python source code and tests
  - `logic.py` holds the logic for calculating the weighting of a given track.
  - `server.py` runs a HTTP server which updates the weighting of a given track via the metadata API.
  - `media_api.py` communicates with the media metadata API.
  - `all-tracks.py` is a script which iterates through all the tracks and updates the weightings via the metadata API.
  - `test_logic.py`, `test_auth.py`, `test_webhook.py`, `test_media_api.py` are the test files.
* `run_tests.sh` runs the full test suite.
* `startup.sh` ensures the cron daemon is running with the right environment set up and sharing its logs in a way that get surfaced to Docker