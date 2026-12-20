#!/usr/bin/env python3
import datetime

# Unit under test
from logic import getWeighting, soft_cap, getTagValue, getTagUris, getTrackId

XMAS = 'https://eolas.l42.eu/metadata/festival/1/'
HALLOWEEN = 'https://eolas.l42.eu/metadata/festival/2/'
EASTER = 'https://eolas.l42.eu/metadata/festival/10/'
testcases = [
	{
		'comment': "Weightings default to 5",
		'payload': {
			'url': "http://example.com/audio.mp3",
			'tags': {
				'title': [{'name': 'Joelyn'}],
				'artist': [{'name': 'Dolly Parton'}],
			},
			'collections': [],
			'duration': 500,
		},
		'expected': 4.97508,
	},
	{
		'comment': "Weightings follow Ratings",
		'payload': {
			'url': "http://example.com/sumbarine.mp3",
			'tags': {
				'title': [{'name': 'Yellow Submarine'}],
				'artist': [{'name': 'The Beatles'}],
				'rating': [{'name': '7.1'}],
			},
			'collections': [],
		},
		'expected': 7.06462,
	},
	{
		'comment': "Lowest ratings are rated zero",
		'payload': {
			'url': "http://example.com/random-south-park-track",
			'tags': {
				'title': [{'name': 'Singing rude stuff in silly voices'}],
				'artist': [{'name': 'South Park'}],
				'rating': [{'name': '0.4'}],
			},
			'collections': [],
		},
		'expected': 0,
	},
	{
		'comment': "Speech tracks are rated zero",
		'payload': {
			'tags': {
				'title': [{'name': 'Orson Welles, H.G.Wells - War Of The Worlds (The Original Broadcast Oct 30, 193'}],
				'artist': [{'name': 'Orson Welles'}],
			},
			'collections': [
				{
					'slug': 'speech',
				},
			],
		},
		'expected': 0,
	},
	{
		'comment': "Sound effects are rated zero",
		'payload': {
			'url': "http://example.com/bang.mp3",
			'tags': {
				'title': [{'name': 'Explosion'}],
			},
			'collections': [
				{
					'slug': 'fx',
				},
			],
		},
		'expected': 0,
	},
	{
		'comment': "Podcasts are rated zero",
		'payload': {
			'url': "http://example.com/podcast-episode3.mp3",
			'tags': {
				'title': [{'name': 'Episode 3'}],
			},
			'collections': [
				{
					'slug': 'podcasts',
				},
			],
		},
		'expected': 0,
	},
	{
		'comment': "associatedWith a current festival is boosted x100, like about",
		'payload': {
			'url': "http://example.com/xmas.mp3",
			'tags': {
				'title': [{'name': 'Stay Another Day'}],
				'rating': [{'name': '8'}],
				'associatedWith': [{'name': 'Christmas', 'uri': XMAS}],
			},
			'collections': [],
		},
		'datetime': "2050-12-15",
		'currentItems': [{'uri': XMAS, 'name': 'Christmas', 'type': 'Festival'}],
		'seasonalFestivals': [{'uri': XMAS, 'name': 'Christmas', 'current': True, 'seasonLengthDays': 31}],
		'expected': 505.69645,
	},
	{
		'comment': "associatedWith Christmas in July gets the full /100 penalty",
		'payload': {
			'url': "http://example.com/xmas.mp3",
			'tags': {
				'title': [{'name': 'Stay Another Day'}],
				'rating': [{'name': '8'}],
				'associatedWith': [{'name': 'Christmas', 'uri': XMAS}],
			},
			'collections': [],
		},
		'datetime': "2050-07-15",
		'currentItems': [],
		'seasonalFestivals': [{'uri': XMAS, 'name': 'Christmas', 'current': False, 'seasonLengthDays': 31}],
		'expected': 0.07960,
	},
	{
		'comment': "associated with Christmas and Hallowe'en on 30 Oct: Hallowe'en boost and no Christmas penalty",
		'payload': {
			'url': "http://example.com/both.mp3",
			'tags': {
				'title': [{'name': 'Spooky Christmas'}],
				'rating': [{'name': '8'}],
				'associatedWith': [{'name': 'Christmas', 'uri': XMAS}, {'name': "Hallowe'en", 'uri': HALLOWEEN}],
			},
			'collections': [],
		},
		'datetime': "2050-10-30",
		'currentItems': [{'uri': HALLOWEEN, 'name': "Hallowe'en", 'type': 'Festival'}],
		'seasonalFestivals': [
			{'uri': XMAS, 'name': 'Christmas', 'current': False, 'seasonLengthDays': 31},
			{'uri': HALLOWEEN, 'name': "Hallowe'en", 'current': True, 'seasonLengthDays': 10},
		],
		'expected': 505.69645,
	},
	{
		'comment': "out of season for several festivals: only the largest divisor applies, never compounded",
		'payload': {
			'url': "http://example.com/both.mp3",
			'tags': {
				'title': [{'name': 'Spooky Christmas'}],
				'rating': [{'name': '8'}],
				'associatedWith': [{'name': 'Christmas', 'uri': XMAS}],
				'about': [{'name': "Hallowe'en", 'uri': HALLOWEEN}],
			},
			'collections': [],
		},
		'datetime': "2050-07-15",
		'currentItems': [],
		'seasonalFestivals': [
			{'uri': XMAS, 'name': 'Christmas', 'current': False, 'seasonLengthDays': 31},
			{'uri': HALLOWEEN, 'name': "Hallowe'en", 'current': False, 'seasonLengthDays': 10},
		],
		'expected': 0.07960,
	},
	{
		'comment': "a short season gives a smaller out-of-season penalty (Hallowe'en, 10 days: /4.417)",
		'payload': {
			'url': "http://example.com/scary.mp3",
			'tags': {
				'title': [{'name': 'Monster Mash'}],
				'rating': [{'name': '8'}],
				'about': [{'name': "Hallowe'en", 'uri': HALLOWEEN}],
			},
			'collections': [],
		},
		'datetime': "2050-07-15",
		'currentItems': [],
		'seasonalFestivals': [{'uri': HALLOWEEN, 'name': "Hallowe'en", 'current': False, 'seasonLengthDays': 10}],
		'expected': 1.80202,
	},
	{
		'comment': "a festival absent from seasonalFestivals (Easter) is never penalised",
		'payload': {
			'url': "http://example.com/easter.mp3",
			'tags': {
				'title': [{'name': 'Easter Parade'}],
				'rating': [{'name': '8'}],
				'about': [{'name': 'Easter', 'uri': EASTER}],
			},
			'collections': [],
		},
		'datetime': "2050-07-15",
		'currentItems': [],
		'seasonalFestivals': [{'uri': XMAS, 'name': 'Christmas', 'current': False, 'seasonLengthDays': 31}],
		'expected': 7.96013,
	},
	{
		'comment': "mentioning Christmas in July is never penalised",
		'payload': {
			'url': "http://example.com/mentions.mp3",
			'tags': {
				'title': [{'name': 'December, 1963'}],
				'rating': [{'name': '8'}],
				'mentions': [{'name': 'Christmas', 'uri': XMAS}],
			},
			'collections': [],
		},
		'datetime': "2050-07-15",
		'currentItems': [],
		'seasonalFestivals': [{'uri': XMAS, 'name': 'Christmas', 'current': False, 'seasonLengthDays': 31}],
		'expected': 7.96013,
	},
	{
		'comment': "about and associatedWith the same current festival count once (x100, not x10000)",
		'payload': {
			'url': "http://example.com/both-tags.mp3",
			'tags': {
				'title': [{'name': 'Christmas Song'}],
				'rating': [{'name': '8'}],
				'about': [{'name': 'Christmas', 'uri': XMAS}],
				'associatedWith': [{'name': 'Christmas', 'uri': XMAS}],
			},
			'collections': [],
		},
		'datetime': "2050-12-15",
		'currentItems': [{'uri': XMAS, 'name': 'Christmas', 'type': 'Festival'}],
		'seasonalFestivals': [{'uri': XMAS, 'name': 'Christmas', 'current': True, 'seasonLengthDays': 31}],
		'expected': 505.69645,
	},
	{
		'comment': "associatedWith a current festival bypasses the recency penalty, like about",
		'payload': {
			'url': "http://example.com/recent.mp3",
			'tags': {
				'title': [{'name': 'Christmas Song'}],
				'rating': [{'name': '8'}],
				'associatedWith': [{'name': 'Christmas', 'uri': XMAS}],
				'lastSuccessfulPlay': [{'name': '2050-12-14T12:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2050-12-15T12:00",
		'currentItems': [{'uri': XMAS, 'name': 'Christmas', 'type': 'Festival'}],
		'seasonalFestivals': [{'uri': XMAS, 'name': 'Christmas', 'current': True, 'seasonLengthDays': 31}],
		'expected': 505.69645,
	},
	{
		'comment': "festival collections no longer affect weighting: christmas collection in July is not penalised",
		'payload': {
			'url': "http://example.com/xmas.mp3",
			'tags': {
				'title': [{'name': 'Christmas Time'}],
				'rating': [{'name': '8'}],
			},
			'collections': [{'slug': 'christmas'}, {'slug': 'halloween'}],
		},
		'datetime': "2050-07-15",
		'currentItems': [],
		'seasonalFestivals': [],
		'expected': 7.96013,
	},
	{
		'comment': "The eurovision collection has no effect on weighting",
		'payload': {
			'url': "http://example.com/cheese.mp3",
			'tags': {
				'title': [{'name': 'Wolves of the sea of the Sea'}],
				'rating': [{'name': '9.2'}],
			},
			'collections': [
				{
					'slug': 'eurovision',
				},
			],
		},
		'expected': 9.15415,
	},
	{
		'comment': "New music added in the past 2 weeks is more likely",
		'payload': {
			'url': "http://example.com/new.mp3",
			'tags': {
				'title': [{'name': 'New Music just dropped'}],
				'rating': [{'name': '7'}],
				'added': [{'name': '2030-02-01T23:00'}],
			},
			'collections': [],
		},
		'datetime': "2030-02-10T12:30",
		'expected': 66.61381,
	},
	{
		'comment': "Brand new music added in the past 24 hours is very likely",
		'payload': {
			'url': "http://example.com/brand-new.mp3",
			'tags': {
				'title': [{'name': 'Brand New Music just dropped'}],
				'rating': [{'name': '8'}],
				'added': [{'name': '2020-03-04T21:21'}],
			},
			'collections': [],
		},
		'datetime': "2020-03-05T12:30",
		'expected': 505.69645,
	},
	{
		'comment': "Music added more than a fortnight ago is same as default",
		'payload': {
			'url': "http://example.com/not-new.mp3",
			'tags': {
				'title': [{'name': 'Older Music'}],
				'rating': [{'name': '8.4'}],
				'added': [{'name': '2025-08-08T21:21'}],
			},
			'collections': [],
		},
		'datetime': "2025-09-05T12:30",
		'expected': 8.35814,
	},
	{
		'comment': "Invalid added tag is ignored",
		'payload': {
			'url': "http://example.com/song.mp3",
			'tags': {
				'title': [{'name': 'Music of Unknown Age'}],
				'rating': [{'name': '7.7'}],
				'added': [{'name': '1209238492842098'}],
			},
			'collections': [],
		},
		'datetime': "1990-09-05T12:30",
		'expected': 7.66163,
	},
	{
		'comment': "Added tags with a trailing Z are parsed as expected",
		'payload': {
			'url': "http://example.com/new.mp3",
			'tags': {
				'title': [{'name': 'More New Music just dropped'}],
				'rating': [{'name': '8'}],
				'added': [{'name': '2030-02-01T23:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-02-10T12:30",
		'expected': 76.13007,
	},
	{
		'comment': "Really long tracks (eg full albums) are zero weighted",
		'payload': {
			'url': "http://example.com/full-album.mp3",
			'tags': {
				'title': [{'name': 'The Best of Some Band - Full Album'}],
			},
			'collections': [],
			'duration': 1912,
		},
		'expected': 0,
	},
	{
		'comment': "Karaoke tracks are zero weighted",
		'payload': {
			'url': "http://example.com/karaoke-track.mp3",
			'tags': {
				'title': [{'name': 'I Will Survive - Karaoke Backing Track'}],
			},
			'collections': [
				{
					'slug': 'karaoke',
				},
			],
		},
		'expected': 0,
	},
	{
		'comment': "Soft cap preserves rating ratios: 8 is always 2x a 4",
		'payload_a': {
			'url': "http://example.com/a.mp3",
			'tags': {
				'title': [{'name': 'Track A'}],
				'rating': [{'name': '8'}],
				'added': [{'name': '2020-03-04T21:21'}],
			},
			'collections': [{'slug': 'halloween'}],
		},
		'payload_b': {
			'url': "http://example.com/b.mp3",
			'tags': {
				'title': [{'name': 'Track B'}],
				'rating': [{'name': '4'}],
				'added': [{'name': '2020-03-04T21:21'}],
			},
			'collections': [{'slug': 'halloween'}],
		},
		'datetime': "2020-10-30T12:00",
		'ratio_test': True,
		'expected_ratio': 2.0,
	},
	{
		'comment': "Soft cap function itself: soft_cap(1, 100) ≈ 1",
		'soft_cap_test': True,
		'input': 1,
		'cap': 100,
		'expected': 0.99502,
	},
	{
		'comment': "Soft cap function itself: soft_cap(100, 100) ≈ 63.21",
		'soft_cap_test': True,
		'input': 100,
		'cap': 100,
		'expected': 63.21206,
	},
	{
		'comment': "Soft cap function itself: soft_cap(5000, 100) approaches 100",
		'soft_cap_test': True,
		'input': 5000,
		'cap': 100,
		'expected': 100,
	},
	{
		'comment': "Track about a current event gets 100x multiplier (soft-capped)",
		'payload': {
			'url': "http://example.com/march-song.mp3",
			'tags': {
				'title': [{'name': 'March Song'}],
				'rating': [{'name': '6'}],
				'about': [{'name': 'March', 'uri': 'https://eolas.l42.eu/metadata/month/3/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/3/', 'name': 'March', 'type': 'Month'},
		],
		'expected': 379.27234,
	},
	{
		'comment': "Track mentioning a current event gets 20x multiplier (soft-capped)",
		'payload': {
			'url': "http://example.com/mentions-march.mp3",
			'tags': {
				'title': [{'name': 'Spring Vibes'}],
				'rating': [{'name': '5'}],
				'mentions': [{'name': 'March', 'uri': 'https://eolas.l42.eu/metadata/month/3/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/3/', 'name': 'March', 'type': 'Month'},
		],
		'expected': 90.63462,
	},
	{
		'comment': "Cluster composition: about Sunday + about December (different clusters) multiply to 10000x",
		'payload': {
			'url': "http://example.com/cluster.mp3",
			'tags': {
				'title': [{'name': 'Cluster Song'}],
				'rating': [{'name': '5'}],
				'about': [{'name': 'Sunday', 'uri': 'https://eolas.l42.eu/metadata/dayofweek/7/'}, {'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/dayofweek/7/', 'name': 'Sunday', 'type': 'DayOfWeek', 'cluster': 'https://eolas.l42.eu/metadata/dayofweek/7/'},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
		],
		'expected': 500.0,
	},
	{
		'comment': "Cluster composition: about December only (Tuesday) is 100x",
		'payload': {
			'url': "http://example.com/cluster.mp3",
			'tags': {
				'title': [{'name': 'Cluster Song'}],
				'rating': [{'name': '5'}],
				'about': [{'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
		],
		'expected': 316.06028,
	},
	{
		'comment': "Cluster composition: about Christmas + about December (same cluster) is 100x, not 10000x",
		'payload': {
			'url': "http://example.com/cluster.mp3",
			'tags': {
				'title': [{'name': 'Cluster Song'}],
				'rating': [{'name': '5'}],
				'about': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}, {'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
		],
		'expected': 316.06028,
	},
	{
		'comment': "Cluster composition: mentions Christmas + mentions December (same cluster) is 20x",
		'payload': {
			'url': "http://example.com/cluster.mp3",
			'tags': {
				'title': [{'name': 'Cluster Song'}],
				'rating': [{'name': '5'}],
				'mentions': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}, {'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
		],
		'expected': 90.63462,
	},
	{
		'comment': "Cluster composition: about + mentions in the same cluster takes the strongest (100x)",
		'payload': {
			'url': "http://example.com/cluster.mp3",
			'tags': {
				'title': [{'name': 'Cluster Song'}],
				'rating': [{'name': '5'}],
				'about': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
				'mentions': [{'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
		],
		'expected': 316.06028,
	},
	{
		'comment': "Cluster composition: about Christmas (base 3.7) is 100x",
		'payload': {
			'url': "http://example.com/cluster.mp3",
			'tags': {
				'title': [{'name': 'Cluster Song'}],
				'rating': [{'name': '3.7'}],
				'about': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
		],
		'expected': 233.88461,
	},
	{
		'comment': "Cluster composition: items without a cluster are independent (product, as before)",
		'payload': {
			'url': "http://example.com/cluster.mp3",
			'tags': {
				'title': [{'name': 'Cluster Song'}],
				'rating': [{'name': '5'}],
				'about': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}, {'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival'},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month'},
		],
		'expected': 500.0,
	},
	{
		'comment': "Intensity: associatedWith at intensity 0.5 gets 10x",
		'payload': {
			'url': "http://example.com/intensity.mp3",
			'tags': {
				'title': [{'name': 'Intensity Song'}],
				'rating': [{'name': '5'}],
				'associatedWith': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 0.5},
		],
		'expected': 47.58129,
	},
	{
		'comment': "Intensity: associatedWith at intensity 1 gets the full 100x",
		'payload': {
			'url': "http://example.com/intensity.mp3",
			'tags': {
				'title': [{'name': 'Intensity Song'}],
				'rating': [{'name': '5'}],
				'associatedWith': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 1},
		],
		'expected': 316.06028,
	},
	{
		'comment': "Intensity: an item with no intensity key gets the full 100x",
		'payload': {
			'url': "http://example.com/intensity.mp3",
			'tags': {
				'title': [{'name': 'Intensity Song'}],
				'rating': [{'name': '5'}],
				'associatedWith': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/'},
		],
		'expected': 316.06028,
	},
	{
		'comment': "Intensity: mentions at intensity 0.5 gets sqrt(20)x",
		'payload': {
			'url': "http://example.com/intensity.mp3",
			'tags': {
				'title': [{'name': 'Intensity Song'}],
				'rating': [{'name': '5'}],
				'mentions': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 0.5},
		],
		'expected': 21.86805,
	},
	{
		'comment': "Intensity: intensity 0 gives no boost (1x), not zero",
		'payload': {
			'url': "http://example.com/intensity.mp3",
			'tags': {
				'title': [{'name': 'Intensity Song'}],
				'rating': [{'name': '5'}],
				'associatedWith': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 0},
		],
		'expected': 4.97508,
	},
	{
		'comment': "Intensity: applied before the within-cluster max (0.5 festival + full month = 100x)",
		'payload': {
			'url': "http://example.com/intensity.mp3",
			'tags': {
				'title': [{'name': 'Intensity Song'}],
				'rating': [{'name': '5'}],
				'associatedWith': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}, {'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 0.5},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 1},
		],
		'expected': 316.06028,
	},
	{
		'comment': "Intensity: within a cluster the highest scaled multiplier wins (0.5 and 0.5 = 10x)",
		'payload': {
			'url': "http://example.com/intensity.mp3",
			'tags': {
				'title': [{'name': 'Intensity Song'}],
				'rating': [{'name': '5'}],
				'associatedWith': [{'name': 'Christmas', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}, {'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas', 'type': 'Festival', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 0.5},
			{'uri': 'https://eolas.l42.eu/metadata/month/12/', 'name': 'December', 'type': 'Month', 'cluster': 'https://eolas.l42.eu/metadata/month/12/', 'intensity': 0.5},
		],
		'expected': 47.58129,
	},
	{
		'comment': "About takes priority over mentions for the same current item",
		'payload': {
			'url': "http://example.com/about-and-mentions.mp3",
			'tags': {
				'title': [{'name': 'Festival Song'}],
				'rating': [{'name': '7'}],
				'about': [{'name': 'Christmas Day', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
				'mentions': [{'name': 'Christmas Day', 'uri': 'https://eolas.l42.eu/metadata/festival/42/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/festival/42/', 'name': 'Christmas Day', 'type': 'Festival'},
		],
		'expected': 442.48439,
	},
	{
		'comment': "Multiple current items stack multiplicatively (hits soft cap)",
		'payload': {
			'url': "http://example.com/multi-match.mp3",
			'tags': {
				'title': [{'name': 'Monday March Song'}],
				'rating': [{'name': '5'}],
				'about': [{'name': 'March', 'uri': 'https://eolas.l42.eu/metadata/month/3/'}, {'name': 'Monday', 'uri': 'https://eolas.l42.eu/metadata/dayofweek/1/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/3/', 'name': 'March', 'type': 'Month'},
			{'uri': 'https://eolas.l42.eu/metadata/dayofweek/1/', 'name': 'Monday', 'type': 'DayOfWeek'},
		],
		'expected': 500,
	},
	{
		'comment': "No multiplier when current items don't match track tags",
		'payload': {
			'url': "http://example.com/no-match.mp3",
			'tags': {
				'title': [{'name': 'Random Song'}],
				'rating': [{'name': '6'}],
				'about': [{'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/3/', 'name': 'March', 'type': 'Month'},
		],
		'expected': 5.97010,
	},
	{
		'comment': "No multiplier when no current items provided",
		'payload': {
			'url': "http://example.com/no-events.mp3",
			'tags': {
				'title': [{'name': 'Normal Song'}],
				'rating': [{'name': '8'}],
				'about': [{'name': 'March', 'uri': 'https://eolas.l42.eu/metadata/month/3/'}],
			},
			'collections': [],
		},
		'currentItems': [],
		'expected': 7.96013,
	},
	{
		'comment': "Track with about and mentions matching different current items",
		'payload': {
			'url': "http://example.com/mixed-match.mp3",
			'tags': {
				'title': [{'name': 'Mixed Match'}],
				'rating': [{'name': '4'}],
				'about': [{'name': 'March', 'uri': 'https://eolas.l42.eu/metadata/month/3/'}],
				'mentions': [{'name': 'Monday', 'uri': 'https://eolas.l42.eu/metadata/dayofweek/1/'}],
			},
			'collections': [],
		},
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/3/', 'name': 'March', 'type': 'Month'},
			{'uri': 'https://eolas.l42.eu/metadata/dayofweek/1/', 'name': 'Monday', 'type': 'DayOfWeek'},
		],
		'expected': 400,
	},
	{
		'comment': "Track played within 24h has multiplier divided by 50",
		'payload': {
			'url': "http://example.com/recent.mp3",
			'tags': {
				'title': [{'name': 'Recent Track'}],
				'rating': [{'name': '5'}],
				'lastSuccessfulPlay': [{'name': '2030-06-01T12:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-02T00:00:00",
		'expected': 0.09999,
	},
	{
		'comment': "Track played between 24h and 7d ago has multiplier divided by 10",
		'payload': {
			'url': "http://example.com/week-old.mp3",
			'tags': {
				'title': [{'name': 'Week-Old Track'}],
				'rating': [{'name': '5'}],
				'lastSuccessfulPlay': [{'name': '2030-06-01T12:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-04T12:00:00",
		'expected': 0.49975,
	},
	{
		'comment': "Track played more than 7d ago has no recency penalty",
		'payload': {
			'url': "http://example.com/old.mp3",
			'tags': {
				'title': [{'name': 'Old Track'}],
				'rating': [{'name': '5'}],
				'lastSuccessfulPlay': [{'name': '2030-05-01T12:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-01T12:00:00",
		'expected': 4.97508,
	},
	{
		'comment': "Invalid lastSuccessfulPlay tag is ignored",
		'payload': {
			'url': "http://example.com/bad-tag.mp3",
			'tags': {
				'title': [{'name': 'Track With Bad Tag'}],
				'rating': [{'name': '5'}],
				'lastSuccessfulPlay': [{'name': 'not-a-timestamp'}],
			},
			'collections': [],
		},
		'expected': 4.97508,
	},
	{
		'comment': "Current item bypass: no recency penalty when track is about a current event (played within 24h)",
		'payload': {
			'url': "http://example.com/current-event.mp3",
			'tags': {
				'title': [{'name': 'Current Event Track'}],
				'rating': [{'name': '5'}],
				'lastSuccessfulPlay': [{'name': '2030-06-01T12:00:00Z'}],
				'about': [{'name': 'June', 'uri': 'https://eolas.l42.eu/metadata/month/6/'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-02T00:00:00",
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/6/', 'name': 'June', 'type': 'Month'},
		],
		'expected': 316.06028,
	},
	{
		'comment': "Current item bypass: no recency penalty when track mentions a current event (played within 24h)",
		'payload': {
			'url': "http://example.com/mentions-current.mp3",
			'tags': {
				'title': [{'name': 'Mentions Current Track'}],
				'rating': [{'name': '5'}],
				'lastSuccessfulPlay': [{'name': '2030-06-01T12:00:00Z'}],
				'mentions': [{'name': 'June', 'uri': 'https://eolas.l42.eu/metadata/month/6/'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-02T00:00:00",
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/6/', 'name': 'June', 'type': 'Month'},
		],
		'expected': 90.63462,
	},
	{
		'comment': "No recency bypass when about/mentions don't match current items",
		'payload': {
			'url': "http://example.com/no-bypass.mp3",
			'tags': {
				'title': [{'name': 'December Song'}],
				'rating': [{'name': '5'}],
				'lastSuccessfulPlay': [{'name': '2030-06-01T12:00:00Z'}],
				'about': [{'name': 'December', 'uri': 'https://eolas.l42.eu/metadata/month/12/'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-02T00:00:00",
		'currentItems': [
			{'uri': 'https://eolas.l42.eu/metadata/month/3/', 'name': 'March', 'type': 'Month'},
		],
		'expected': 0.09999,
	},
	{
		'comment': "New track bypass: no recency penalty when track was added < 14 days ago (played within 24h)",
		'payload': {
			'url': "http://example.com/new-but-played.mp3",
			'tags': {
				'title': [{'name': 'New Track'}],
				'rating': [{'name': '5'}],
				'added': [{'name': '2030-06-01T12:00:00Z'}],
				'lastSuccessfulPlay': [{'name': '2030-06-08T00:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-09T12:00:00",
		'expected': 47.58129,
	},
	{
		'comment': "New track bypass: no recency penalty when track was added < 14 days ago (played 1-7 days ago)",
		'payload': {
			'url': "http://example.com/new-played-3d-ago.mp3",
			'tags': {
				'title': [{'name': 'New Track Played 3 Days Ago'}],
				'rating': [{'name': '5'}],
				'added': [{'name': '2030-06-01T12:00:00Z'}],
				'lastSuccessfulPlay': [{'name': '2030-06-06T12:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-09T12:00:00",
		'expected': 47.58129,
	},
	{
		'comment': "New track bypass: no recency penalty for brand new track (added < 24h) played recently",
		'payload': {
			'url': "http://example.com/brand-new-played.mp3",
			'tags': {
				'title': [{'name': 'Brand New Track'}],
				'rating': [{'name': '5'}],
				'added': [{'name': '2030-06-09T00:00:00Z'}],
				'lastSuccessfulPlay': [{'name': '2030-06-09T06:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-09T12:00:00",
		'expected': 316.06028,
	},
	{
		'comment': "Old track (added > 14 days ago) still gets recency penalty when played within 24h",
		'payload': {
			'url': "http://example.com/old-played-recently.mp3",
			'tags': {
				'title': [{'name': 'Old Track Played Recently'}],
				'rating': [{'name': '5'}],
				'added': [{'name': '2030-05-01T12:00:00Z'}],
				'lastSuccessfulPlay': [{'name': '2030-06-08T12:00:00Z'}],
			},
			'collections': [],
		},
		'datetime': "2030-06-09T00:00:00",
		'expected': 0.09999,
	},
]
failures = 0
for case in testcases:

	# Direct soft_cap function tests
	if case.get('soft_cap_test'):
		actual = soft_cap(case['input'], case['cap'])
		if (round(actual, 5) != round(case['expected'], 5)):
			print("\033[91mFailed\033[0m \"" + case['comment'] + "\".  Returned \033[91m" + str(actual) + "\033[0m, expected " + str(case['expected']))
			failures += 1
		continue

	# Rating ratio preservation tests
	if case.get('ratio_test'):
		currentDateTime = datetime.datetime.fromisoformat(case['datetime']).replace(tzinfo=datetime.timezone.utc)
		weight_a = getWeighting(case['payload_a'], currentDateTime)
		weight_b = getWeighting(case['payload_b'], currentDateTime)
		actual_ratio = weight_a / weight_b if weight_b != 0 else float('inf')
		if (round(actual_ratio, 5) != round(case['expected_ratio'], 5)):
			print("\033[91mFailed\033[0m \"" + case['comment'] + "\".  Returned ratio \033[91m" + str(actual_ratio) + "\033[0m, expected " + str(case['expected_ratio']))
			failures += 1
		continue

	if "datetime" not in case:
		case["datetime"] = "2000-01-01T17:00"
	currentDateTime = datetime.datetime.fromisoformat(case['datetime']).replace(tzinfo=datetime.timezone.utc)

	currentItems = case.get('currentItems', None)
	actual = getWeighting(case['payload'], currentDateTime, currentItems = currentItems, seasonalFestivals = case.get('seasonalFestivals'))
	if (round(actual, 5) != round(case['expected'], 5)): # round to avoid irrelevant floating point nonsense
		print("\033[91mFailed\033[0m \"" + case['comment'] + "\".  Returned \033[91m" + str(actual) + "\033[0m, expected " + str(case['expected']))
		failures += 1

# getTagUris unit tests
get_tag_uris_tests = [
	{'input': {}, 'key': 'about', 'expected': set()},
	{'input': {'about': [{'name': 'March', 'uri': 'https://eolas.l42.eu/metadata/month/3/'}]}, 'key': 'about', 'expected': {'https://eolas.l42.eu/metadata/month/3/'}},
	{'input': {'about': [{'name': 'March', 'uri': 'https://eolas.l42.eu/metadata/month/3/'}, {'name': 'Monday', 'uri': 'https://eolas.l42.eu/metadata/dayofweek/1/'}]}, 'key': 'about', 'expected': {'https://eolas.l42.eu/metadata/month/3/', 'https://eolas.l42.eu/metadata/dayofweek/1/'}},
	{'input': {'about': [{'name': 'No URI tag'}]}, 'key': 'about', 'expected': set()},
	{'input': {'about': []}, 'key': 'about', 'expected': set()},
]
for pt in get_tag_uris_tests:
	actual = getTagUris(pt['input'], pt['key'])
	if actual != pt['expected']:
		print(f"\033[91mFailed\033[0m getTagUris({pt['input']}, \"{pt['key']}\").  Returned \033[91m{actual}\033[0m, expected {pt['expected']}")
		failures += 1

# getTagValue unit tests
get_tag_value_tests = [
	{'input': {}, 'key': 'rating', 'expected': None},
	{'input': {'rating': [{'name': '7.5'}]}, 'key': 'rating', 'expected': '7.5'},
	{'input': {'rating': []}, 'key': 'rating', 'expected': None},
]
for pt in get_tag_value_tests:
	actual = getTagValue(pt['input'], pt['key'])
	if actual != pt['expected']:
		print(f"\033[91mFailed\033[0m getTagValue({pt['input']}, \"{pt['key']}\").  Returned \033[91m{actual}\033[0m, expected {pt['expected']}")
		failures += 1
# getTrackId unit tests
get_track_id_tests = [
	{'input': {'id': 99}, 'expected': 99},
]
for pt in get_track_id_tests:
	actual = getTrackId(pt['input'])
	if actual != pt['expected']:
		print(f"\033[91mFailed\033[0m getTrackId({pt['input']}).  Returned \033[91m{actual}\033[0m, expected {pt['expected']}")
		failures += 1

total_cases = len(testcases) + len(get_tag_uris_tests) + len(get_tag_value_tests) + len(get_track_id_tests)

if (failures > 0):
	print("\033[91m"+str(failures) + " failures\033[0m in " + str(total_cases) + " cases.")
	exit(1)
else:
	print("All " + str(total_cases) + " cases passed.")
