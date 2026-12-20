import datetime
import math
from log_util import error

def soft_cap(raw_multiplier, cap=100):
	return cap * (1 - math.exp(-raw_multiplier / cap))

def getTagValue(tags, key, default=None):
	"""Get the value of a tag from a v3 array-of-objects format: [{name, uri}, ...]."""
	if key not in tags or not tags[key]:
		return default
	val = tags[key]
	return val[0].get('name', default)

def getTrackId(track):
	"""Get the track ID from a v3 track payload ('id' field)."""
	return track.get('id')

def getTagUris(tags, key):
	"""Get the set of URIs from a v3 tag array: [{name, uri}, ...]."""
	if key not in tags:
		return set()
	val = tags[key]
	return {v['uri'] for v in val if v.get('uri')}

def _parse_rfc3339(value):
	"""Parse an RFC 3339/ISO 8601 timestamp string into a timezone-aware datetime.
	Normalises Z-suffix to +00:00 (fromisoformat doesn't accept Z in Python < 3.11).
	If no timezone info is present, assumes UTC."""
	if value.endswith("Z"):
		value = value[:-1] + "+00:00"
	dt = datetime.datetime.fromisoformat(value)
	if dt.tzinfo is None:
		dt = dt.replace(tzinfo=datetime.timezone.utc)
	return dt

def getWeighting(track, currentDateTime, currentItems = None, seasonalFestivals = None):
	collection_slugs = list(map(lambda collection: collection['slug'], track['collections']))

	weighting = 5
	if 'rating' in track['tags']:
		rating = float(getTagValue(track['tags'], 'rating', '0'))
		if rating < 2:
			weighting = 0
		else:
			weighting = rating

	about_uris = getTagUris(track['tags'], 'about')
	associated_uris = getTagUris(track['tags'], 'associatedWith')
	mentions_uris = getTagUris(track['tags'], 'mentions')

	# Out-of-season penalty: only for festivals with a known season that this track is about/associated
	# with (never mentions). No penalty while any claimed festival is current; otherwise the single
	# largest divisor applies.
	claimed = [f for f in (seasonalFestivals or []) if f['uri'] in about_uris | associated_uris]
	if claimed and not any(f['current'] for f in claimed):
		weighting /= max(100 ** (f['seasonLengthDays'] / 31) for f in claimed)

	multiplier = 1

	is_new_track = False
	if 'added' in track['tags']:
		raw_tag = getTagValue(track['tags'], 'added')
		try:
			dateTimeAdded = _parse_rfc3339(raw_tag)
			delta = currentDateTime - dateTimeAdded
			if delta.days < 1:
				multiplier *= 100
				is_new_track = True
			elif delta.days < 14:
				multiplier *= 10
				is_new_track = True
		except Exception as e:
			error(f"Invalid added tag for track {getTrackId(track)}: {raw_tag!r} ({e})")

	# Apply current event multipliers based on about/associatedWith/mentions tags.
	# Also compute is_current_item for use in the recency penalty block below.
	is_current_item = False
	if currentItems:
		current_uris = {item['uri'] for item in currentItems}
		if (about_uris | associated_uris | mentions_uris) & current_uris:
			is_current_item = True
		# Max within a cluster, product across clusters; a missing cluster means the item is independent.
		best = {}
		for item in currentItems:
			uri = item['uri']
			intensity = item.get('intensity', 1.0)
			if uri in about_uris or uri in associated_uris:
				m = 100 ** intensity
			elif uri in mentions_uris:
				m = 20 ** intensity
			else:
				continue
			key = item.get('cluster', uri)
			best[key] = max(best.get(key, 1), m)
		for m in best.values():
			multiplier *= m

	# Recency penalty: reduce multiplier if track was recently played.
	# Bypass if the track is about, associated with or mentions a current event (still relevant),
	# or if the track itself is new (added within the last 14 days).
	if 'lastSuccessfulPlay' in track['tags']:
		raw_tag = getTagValue(track['tags'], 'lastSuccessfulPlay')
		try:
			lastPlayed = _parse_rfc3339(raw_tag)
			if not is_current_item and not is_new_track:
				delta = currentDateTime - lastPlayed
				if delta.days < 1:
					multiplier /= 50
				elif delta.days < 7:
					multiplier /= 10
		except Exception as e:
			error(f"Invalid lastSuccessfulPlay tag for track {getTrackId(track)}: {raw_tag!r} ({e})")

	weighting *= soft_cap(multiplier, cap=100)

	if 'speech' in collection_slugs:
		weighting = 0
	if 'fx' in collection_slugs:
		weighting = 0
	if 'podcasts' in collection_slugs:
		weighting = 0

	if 'duration' in track:
		if track['duration'] > 1800:
			weighting = 0

	if 'karaoke' in collection_slugs:
		weighting = 0

	return weighting
