#! /usr/bin/env python3
"""Unit tests for festival_compare.py. Run from src/: python3 test_festival_compare.py"""
import unittest
from festival_compare import compareFestival, formatReport

XMAS = 'https://eolas.l42.eu/metadata/festival/1/'

def track(track_id, title, in_collection=False, **tags):
	return {
		'id': track_id,
		'tags': {'title': [{'name': title}], **{k: [{'name': 'x', 'uri': v} for v in vs] for k, vs in tags.items()}},
		'collections': [{'slug': 'christmas'}] if in_collection else [],
	}

TRACKS = [
	track(1, 'Fairytale of New York', True, about=[XMAS]),
	track(2, 'Fairytale of New York', True, associatedWith=[XMAS]),
	track(3, 'Fairytale of New York', True, about=[XMAS], associatedWith=[XMAS]),
	track(4, 'Mention only', True, mentions=[XMAS]),
	track(5, 'Untagged member', True),
	track(6, 'Tagged outsider', False, about=[XMAS]),
	track(7, 'Associated outsider', False, associatedWith=[XMAS]),
	track(8, 'Other festival', True, about=['https://eolas.l42.eu/metadata/festival/2/']),
	track(9, 'Unrelated'),
]

class TestCompareFestival(unittest.TestCase):
	def setUp(self):
		self.result = compareFestival(TRACKS, 'christmas', XMAS)

	def test_counts(self):
		self.assertEqual(self.result['members'], 6)
		self.assertEqual(self.result['memberCounts'], {'about': 2, 'associatedWith': 2, 'onlyMentions': 1, 'neither': 2})

	def test_members_without_tag(self):
		self.assertEqual(self.result['membersWithoutTag'], [4, 5, 8])

	def test_tagged_not_in_collection(self):
		self.assertEqual(self.result['taggedNotInCollection'], [6, 7])

	def test_associated_not_about(self):
		self.assertEqual(self.result['associatedNotAbout'], [2, 7])

	def test_duplicate_titles_kept_distinct_by_id(self):
		self.assertEqual(self.result['members'], 6)
		self.assertNotIn(2, self.result['membersWithoutTag'])

	def test_report_has_ids_not_titles(self):
		report = formatReport('christmas', XMAS, self.result)
		self.assertNotIn('Fairytale', report)
		self.assertIn('in collection, without about/associatedWith (3): 4, 5, 8', report)

if __name__ == '__main__':
	unittest.main()
