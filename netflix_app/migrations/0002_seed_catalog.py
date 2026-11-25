from django.db import migrations


SEED_TITLES = [
    {
        "title": "Orbit Zero",
        "slug": "orbit-zero",
        "tagline": "When communication with Earth vanishes, one station crew must rewrite the rules of survival.",
        "description": (
            "Stationed 400 kilometers above a silent planet, Commander Maya Lin and her international crew "
            "uncover an encrypted signal hidden inside solar telemetry. With oxygen reserves falling, every "
            "decision aboard Orbit Zero could determine humanity's next chapter."
        ),
        "genre": "Sci-Fi",
        "media_type": "Series",
        "release_year": 2026,
        "maturity_rating": "TV-14",
        "duration_label": "2 Seasons",
        "match_score": 98,
        "cast": "Elena Vance, Marcus Chen, Nadia Okafor, Liam Sato",
        "creator": "Kiran Mehta",
        "poster_image": "images/poster_1.svg",
        "is_featured": True,
        "trending_rank": 1,
    },
    {
        "title": "Neon Protocol",
        "slug": "neon-protocol",
        "tagline": "One rogue cyber-investigator has twelve hours to stop a city-wide blackout.",
        "description": (
            "In a rain-soaked metropolis powered by predictive networks, former security architect Kai Mercer "
            "is framed for a zero-day breach. Pursued across elevated rails and underground data vaults, "
            "Kai must expose the syndicate behind Neon Protocol before dawn."
        ),
        "genre": "Action",
        "media_type": "Movie",
        "release_year": 2025,
        "maturity_rating": "PG-13",
        "duration_label": "2h 14m",
        "match_score": 96,
        "cast": "Devon Brooks, Aria Takahashi, Julian Ross",
        "creator": "Sonia Alvarez",
        "poster_image": "images/poster_2.svg",
        "is_featured": False,
        "trending_rank": 2,
    },
    {
        "title": "The Glass Alibi",
        "slug": "the-glass-alibi",
        "tagline": "Every witness tells the truth—except the camera that recorded the night.",
        "description": (
            "When a celebrated art restorer disappears from a locked coastal museum, detective Claire Moreau "
            "reconstructs the evening from six conflicting timelines. Each clue reveals a deeper deception "
            "hidden behind priceless forged canvases."
        ),
        "genre": "Mystery",
        "media_type": "Series",
        "release_year": 2026,
        "maturity_rating": "TV-14",
        "duration_label": "1 Season (8 Episodes)",
        "match_score": 95,
        "cast": "Claire Bennet, Henrik Lindqvist, Priya Nair",
        "creator": "David K. Thorne",
        "poster_image": "images/poster_3.svg",
        "is_featured": False,
        "trending_rank": 3,
    },
    {
        "title": "Deep Horizon",
        "slug": "deep-horizon",
        "tagline": "Journey into the uncharted trenches beneath Earth's deepest oceans.",
        "description": (
            "Filmed over three years alongside marine robotics teams, Deep Horizon captures bioluminescent "
            "ecosystems, hydrothermal vents, and never-before-seen ocean canyons four miles beneath the surface."
        ),
        "genre": "Documentary",
        "media_type": "Movie",
        "release_year": 2025,
        "maturity_rating": "TV-G",
        "duration_label": "1h 42m",
        "match_score": 94,
        "cast": "Narrated by Dr. Samuel Grant",
        "creator": "Hannah Lind & OceanLab",
        "poster_image": "images/poster_4.svg",
        "is_featured": False,
        "trending_rank": 4,
    },
    {
        "title": "Crimson Peak",
        "slug": "crimson-peak",
        "tagline": "A winter rescue expedition turns into a race against an approaching avalanche.",
        "description": (
            "Cut off by an unexpected storm in the high Himalayas, a mountain climatology team discovers an "
            "abandoned research bunker holding decades-old flight logs and a secret worth burying."
        ),
        "genre": "Thriller",
        "media_type": "Movie",
        "release_year": 2024,
        "maturity_rating": "PG-13",
        "duration_label": "1h 58m",
        "match_score": 92,
        "cast": "Rohan Kapoor, Tessa Lind, Omar Farooq",
        "creator": "Vikram Sen",
        "poster_image": "images/poster_5.svg",
        "is_featured": False,
        "trending_rank": 5,
    },
    {
        "title": "Clockwork City",
        "slug": "clockwork-city",
        "tagline": "An inventive apprentice discovers the giant gears keeping her sky-island afloat are slowing down.",
        "description": (
            "In a vibrant steampunk world suspended above the clouds, twelve-year-old tinkerer Pippa teams up "
            "with a brass automaton to find the lost master key before the floating city drifts into darkness."
        ),
        "genre": "Animation",
        "media_type": "Series",
        "release_year": 2026,
        "maturity_rating": "TV-Y7",
        "duration_label": "3 Seasons",
        "match_score": 97,
        "cast": "Zoe Kim, Benji Morales, Clara Oswald",
        "creator": "Studio Lumina",
        "poster_image": "images/poster_6.svg",
        "is_featured": False,
        "trending_rank": 6,
    },
    {
        "title": "Echoes of Mars",
        "slug": "echoes-of-mars",
        "tagline": "The first Martian greenhouse hides an anomaly nobody on Earth planned for.",
        "description": (
            "Ten months into the Ares IV settlement mission, botanist Dr. Tariq Hassan detects rhythmic seismic "
            "pulses beneath Jezero Crater—forcing the colony to choose between immediate evacuation and discovery."
        ),
        "genre": "Sci-Fi",
        "media_type": "Movie",
        "release_year": 2024,
        "maturity_rating": "PG-13",
        "duration_label": "2h 06m",
        "match_score": 91,
        "cast": "Tariq Hassan, Maya Alvarez, Owen Scott",
        "creator": "Elena Rostova",
        "poster_image": "images/poster_7.svg",
        "is_featured": False,
        "trending_rank": None,
    },
    {
        "title": "Night Shift 99",
        "slug": "night-shift-99",
        "tagline": "Nothing normal ever happens at a 24-hour neighborhood diner after midnight.",
        "description": (
            "Follow four mismatched late-night cooks and an overly optimistic manager as they juggle eccentric "
            "regulars, surprise food critics, and hilarious kitchen disasters every night from midnight to 6 AM."
        ),
        "genre": "Comedy",
        "media_type": "Series",
        "release_year": 2025,
        "maturity_rating": "TV-PG",
        "duration_label": "2 Seasons",
        "match_score": 93,
        "cast": "Samir Patel, Chloe Brooks, Danny Cho",
        "creator": "Rachel Greenwald",
        "poster_image": "images/poster_8.svg",
        "is_featured": False,
        "trending_rank": None,
    },
    {
        "title": "Silent Harbor",
        "slug": "silent-harbor",
        "tagline": "A retiring lighthouse keeper receives one final distress call from forty years ago.",
        "description": (
            "Set along a windswept maritime town, Silent Harbor weaves together three generations of families "
            "connected by a storm-tossed vessel, an unread letter, and the courage to start over."
        ),
        "genre": "Drama",
        "media_type": "Movie",
        "release_year": 2023,
        "maturity_rating": "PG",
        "duration_label": "1h 54m",
        "match_score": 90,
        "cast": "Arthur Pendelton, Nina Alvarez, Leo Park",
        "creator": "Matteo Conti",
        "poster_image": "images/poster_9.svg",
        "is_featured": False,
        "trending_rank": None,
    },
    {
        "title": "Apex Runner",
        "slug": "apex-runner",
        "tagline": "One rooftop courier holds the ledger that can topple an entire cartel.",
        "description": (
            "Armed with only parkour instincts and an encrypted drive, courier Jordan Vega sprints across "
            "skybridges and subway tunnels in a non-stop adrenaline chase to deliver the truth to the press."
        ),
        "genre": "Action",
        "media_type": "Movie",
        "release_year": 2026,
        "maturity_rating": "PG-13",
        "duration_label": "1h 49m",
        "match_score": 95,
        "cast": "Jordan Vega, Sienna Cruz, Victor Hale",
        "creator": "Darius Cole",
        "poster_image": "images/poster_10.svg",
        "is_featured": False,
        "trending_rank": None,
    },
]


def seed_catalog(apps, schema_editor):
    MediaTitle = apps.get_model("netflix_app", "MediaTitle")
    for item in SEED_TITLES:
        MediaTitle.objects.update_or_create(slug=item["slug"], defaults=item)


def unseed_catalog(apps, schema_editor):
    MediaTitle = apps.get_model("netflix_app", "MediaTitle")
    MediaTitle.objects.filter(slug__in=[item["slug"] for item in SEED_TITLES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("netflix_app", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_catalog, unseed_catalog),
    ]

