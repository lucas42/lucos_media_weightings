from logic import getTagUris, getTrackId

def compareFestival(tracks, collection_slug, festival_uri):
	"""Compare membership of a festival collection with about/associatedWith/mentions tags.

	Keyed on track id only (titles are not unique). Returns counts and lists of ids.
	"""
	members = []
	member_counts = {'about': 0, 'associatedWith': 0, 'onlyMentions': 0, 'neither': 0}
	members_without_tag = []
	tagged_not_in_collection = []
	associated_not_about = []

	for track in tracks:
		track_id = getTrackId(track)
		tags = track.get('tags', {})
		has_about = festival_uri in getTagUris(tags, 'about')
		has_assoc = festival_uri in getTagUris(tags, 'associatedWith')
		has_mentions = festival_uri in getTagUris(tags, 'mentions')
		in_collection = any(c.get('slug') == collection_slug for c in track.get('collections', []))

		if has_assoc and not has_about:
			associated_not_about.append(track_id)
		if in_collection:
			members.append(track_id)
			member_counts['about'] += has_about
			member_counts['associatedWith'] += has_assoc
			if not (has_about or has_assoc):
				members_without_tag.append(track_id)
				member_counts['onlyMentions' if has_mentions else 'neither'] += 1
		elif has_about or has_assoc:
			tagged_not_in_collection.append(track_id)

	return {
		'members': len(members),
		'memberCounts': member_counts,
		'membersWithoutTag': members_without_tag,
		'taggedNotInCollection': tagged_not_in_collection,
		'associatedNotAbout': associated_not_about,
	}

def formatReport(collection_slug, festival_uri, result):
	counts = result['memberCounts']
	def ids(key):
		return ', '.join(str(i) for i in result[key]) or '(none)'
	return '\n'.join([
		f"== {collection_slug} -> {festival_uri} ==",
		f"collection members: {result['members']}",
		f"  with about: {counts['about']}",
		f"  with associatedWith: {counts['associatedWith']}",
		f"  with only mentions: {counts['onlyMentions']}",
		f"  with neither: {counts['neither']}",
		f"in collection, without about/associatedWith ({len(result['membersWithoutTag'])}): {ids('membersWithoutTag')}",
		f"about/associatedWith, not in collection ({len(result['taggedNotInCollection'])}): {ids('taggedNotInCollection')}",
		f"associatedWith but not about ({len(result['associatedNotAbout'])}): {ids('associatedNotAbout')}",
	])
