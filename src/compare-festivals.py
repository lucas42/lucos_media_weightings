#! /usr/local/bin/python3
"""Read-only: compare festival collections with about/associatedWith tags.

Usage: compare-festivals.py [slug=festival_uri ...]
christmas and halloween are always included; pass extras such as
eurovision=https://eolas.l42.eu/metadata/festival/{id}/
Prints track ids and counts only.
"""
import sys
from media_api import getAllTracks
from festival_compare import compareFestival, formatReport

PAIRINGS = {
	'christmas': 'https://eolas.l42.eu/metadata/festival/1/',
	'halloween': 'https://eolas.l42.eu/metadata/festival/2/',
}

if __name__ == '__main__':
	for arg in sys.argv[1:]:
		slug, sep, uri = arg.partition('=')
		if not sep or not slug or not uri:
			sys.exit(f"Bad argument {arg!r}; expected slug=festival_uri")
		PAIRINGS[slug] = uri
	tracks = list(getAllTracks())
	for slug, uri in PAIRINGS.items():
		print(formatReport(slug, uri, compareFestival(tracks, slug, uri)))
		print()
