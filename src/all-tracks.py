#! /usr/local/bin/python3
import sys
from media_api import getAllTracks, updateWeighting
from time_api import getCurrentItems
from loganne import updateLoganne
from schedule_tracker import updateScheduleTracker
from log_util import info, error

# Record in loganne that the script has started.
# level="detail" keeps this mechanical churn out of the default loganne feed
# (per loganne ADR-0001) — visible at ?level=detail but not ?level=routine.
updateLoganne(
	type="weightings",
	humanReadable="Calculating weightings for all media tracks",
	level="detail"
)
info("Checking media library for weightings which have changed...")

# Fetch current temporal items and seasonal festivals once for the entire run.
# Weightings depend on lucos_time (out-of-season penalties), so if it's unreachable
# abort rather than write degraded weightings for every track.
try:
	currentItems, seasonalFestivals = getCurrentItems()
	info(f"Fetched {len(currentItems)} current items and {len(seasonalFestivals)} seasonal festivals from lucos_time")
except Exception as err:
	error(f"Time API call failed; aborting run without updating any weightings: {err}")
	updateScheduleTracker(success=False, message=f"Time API call failed: {err}", job_name="all-tracks")
	sys.exit(1)

# Iterate through every track in the media API and try updating its weighting.
# Per-track errors are caught individually; a pagination-level failure (e.g. API
# timeout mid-way through pages) is caught at the outer level and reported as
# failure to the schedule tracker.
pagination_error = None
try:
	for track in getAllTracks():
		try:
			response = updateWeighting(track, currentItems=currentItems, seasonalFestivals=seasonalFestivals)
			if response != "Weighting stayed the same":
				info(track['url'] + " - "+  response)
		except Exception as err:
			error("** Error ** " + str(err))
except Exception as err:
	error(f"Pagination error: {str(err)}")
	pagination_error = str(err)

if pagination_error is not None:
	updateScheduleTracker(success=False, message=pagination_error, job_name="all-tracks")
else:
	updateScheduleTracker(success=True, job_name="all-tracks")
