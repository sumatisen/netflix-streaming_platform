import json
import re
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

BASE_DIR = Path(__file__).resolve().parent.parent
POSTERS_DIR = BASE_DIR / "static" / "images" / "posters"
BACKDROPS_DIR = BASE_DIR / "static" / "images" / "backdrops"
VIDEOS_DIR = BASE_DIR / "media" / "videos"
SUBS_DIR = BASE_DIR / "media" / "subtitles"
MANIFEST_PATH = BASE_DIR / "apps" / "core" / "seed_catalog.json"

UA = {"User-Agent": "NetflixDjangoProject/1.0 (https://localhost; educational)"}


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def save_poster_and_backdrop(img_bytes: bytes, slug: str):
    POSTERS_DIR.mkdir(parents=True, exist_ok=True)
    BACKDROPS_DIR.mkdir(parents=True, exist_ok=True)

    im = Image.open(BytesIO(img_bytes)).convert("RGB")
    # Save crisp 400x600 poster
    poster = im.copy()
    poster.thumbnail((600, 900), Image.Resampling.LANCZOS)
    poster.save(POSTERS_DIR / f"{slug}.jpg", format="JPEG", quality=90)

    # Create lush 1280x720 widescreen backdrop from real artwork
    bg = im.resize((1280, 720), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=22))
    bg = ImageEnhance.Brightness(bg).enhance(0.45)

    # Place crisp high-res poster art framed cleanly on the right side
    fg = im.copy()
    fg.thumbnail((520, 660), Image.Resampling.LANCZOS)
    fx = 1280 - fg.width - 90
    fy = (720 - fg.height) // 2
    bg.paste(fg, (fx, fy))

    # Apply smooth left-to-right cinema scrim for Hero Banner readability
    scrim = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    draw = ImageDraw.Draw(scrim)
    for x in range(1280):
        t = x / 1280
        alpha = int(max(0, min(235, (1.0 - t * 1.15) * 240)))
        draw.line([(x, 0), (x, 720)], fill=(12, 12, 16, alpha))
    composite = Image.alpha_composite(bg.convert("RGBA"), scrim).convert("RGB")
    composite.save(BACKDROPS_DIR / f"{slug}.jpg", format="JPEG", quality=90)


def download_sample_videos():
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    targets = {
        "cinema-action.mp4": "https://media.w3.org/2010/05/sintel/trailer.mp4",
        "cinema-family.mp4": "https://media.w3.org/2010/05/bunny/trailer.mp4",
    }
    for fname, url in targets.items():
        out = VIDEOS_DIR / fname
        if not out.exists() or out.stat().st_size < 100000:
            print(f"Downloading real MP4 sample {fname}...")
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            out.write_bytes(r.content)


TV_SPECS = [
    ("stranger-things", "Stranger Things", "TV-14", ["Sci-Fi", "Mystery", "Horror"], 99, True, "Duffer Brothers"),
    ("squid-game", "Squid Game", "TV-MA", ["Thriller", "Drama", "Action"], 98, True, "Hwang Dong-hyuk"),
    ("la-casa-de-papel", "La Casa de Papel", "TV-MA", ["Crime", "Thriller", "Action"], 97, True, "Álex Pina"),
    ("wednesday", "Wednesday", "TV-14", ["Mystery", "Comedy", "Fantasy"], 96, True, "Alfred Gough"),
    ("dark", "Dark", "TV-MA", ["Sci-Fi", "Mystery", "Thriller"], 95, False, "Baran bo Odar"),
    ("breaking-bad", "Breaking Bad", "TV-MA", ["Crime", "Drama", "Thriller"], 99, True, "Vince Gilligan"),
    ("peaky-blinders", "Peaky Blinders", "TV-MA", ["Crime", "Drama"], 94, False, "Steven Knight"),
    ("the-witcher", "The Witcher", "TV-MA", ["Action", "Fantasy", "Adventure"], 93, False, "Lauren Schmidt Hissrich"),
    ("black-mirror", "Black Mirror", "TV-MA", ["Sci-Fi", "Thriller"], 92, False, "Charlie Brooker"),
    ("arcane", "Arcane", "PG-13", ["Animation", "Action", "Sci-Fi"], 97, True, "Christian Linke"),
]

MOVIE_SPECS = [
    ("inception", "Inception", "Inception_(film)", "PG-13", ["Sci-Fi", "Action", "Thriller"], 2010, 148, "English", 98, True, "Christopher Nolan", ["Leonardo DiCaprio", "Joseph Gordon-Levitt", "Elliot Page"]),
    ("interstellar", "Interstellar", "Interstellar_(film)", "PG-13", ["Sci-Fi", "Drama"], 2014, 169, "English", 97, True, "Christopher Nolan", ["Matthew McConaughey", "Anne Hathaway", "Jessica Chastain"]),
    ("the-dark-knight", "The Dark Knight", "The_Dark_Knight", "PG-13", ["Action", "Crime", "Drama"], 2008, 152, "English", 99, True, "Christopher Nolan", ["Christian Bale", "Heath Ledger", "Aaron Eckhart"]),
    ("dune", "Dune", "Dune_(2021_film)", "PG-13", ["Sci-Fi", "Adventure", "Drama"], 2021, 155, "English", 96, True, "Denis Villeneuve", ["Timothée Chalamet", "Rebecca Ferguson", "Zendaya"]),
    ("oppenheimer", "Oppenheimer", "Oppenheimer_(film)", "R", ["Drama", "History"], 2023, 180, "English", 96, False, "Christopher Nolan", ["Cillian Murphy", "Emily Blunt", "Robert Downey Jr."]),
    ("spider-man-across-the-spider-verse", "Spider-Man: Across the Spider-Verse", "Spider-Man:_Across_the_Spider-Verse", "PG", ["Animation", "Action", "Family"], 2023, 140, "English", 98, True, "Joaquim Dos Santos", ["Shameik Moore", "Hailee Steinfeld", "Oscar Isaac"]),
    ("rrr", "RRR", "RRR_(film)", "PG-13", ["Action", "Drama"], 2022, 187, "Hindi", 95, False, "S. S. Rajamouli", ["N. T. Rama Rao Jr.", "Ram Charan", "Alia Bhatt"]),
    ("3-idiots", "3 Idiots", "3_Idiots", "PG", ["Comedy", "Drama"], 2009, 170, "Hindi", 95, False, "Rajkumar Hirani", ["Aamir Khan", "R. Madhavan", "Sharman Joshi"]),
    ("parasite", "Parasite", "Parasite_(2019_film)", "R", ["Thriller", "Drama"], 2019, 132, "Korean", 97, False, "Bong Joon-ho", ["Song Kang-ho", "Lee Sun-kyun", "Cho Yeo-jeong"]),
    ("toy-story", "Toy Story", "Toy_Story", "G", ["Animation", "Family", "Comedy"], 1995, 81, "English", 96, False, "John Lasseter", ["Tom Hanks", "Tim Allen", "Don Rickles"]),
    ("paddington", "Paddington", "Paddington_(film)", "PG", ["Family", "Comedy"], 2014, 95, "English", 94, False, "Paul King", ["Ben Whishaw", "Hugh Bonneville", "Sally Hawkins"]),
    ("spirited-away", "Spirited Away", "Spirited_Away", "PG", ["Animation", "Fantasy", "Family"], 2001, 125, "Japanese", 97, False, "Hayao Miyazaki", ["Rumi Hiiragi", "Miyu Irino"]),
    ("the-matrix", "The Matrix", "The_Matrix", "R", ["Sci-Fi", "Action"], 1999, 136, "English", 96, False, "The Wachowskis", ["Keanu Reeves", "Laurence Fishburne", "Carrie-Anne Moss"]),
    ("avengers-endgame", "Avengers: Endgame", "Avengers:_Endgame", "PG-13", ["Action", "Sci-Fi", "Adventure"], 2019, 181, "English", 95, False, "Anthony & Joe Russo", ["Robert Downey Jr.", "Chris Evans", "Scarlett Johansson"]),
]


def main():
    download_sample_videos()
    catalog = []

    for slug, query, rating, genres, pop, featured, creator in TV_SPECS:
        r = requests.get("https://api.tvmaze.com/singlesearch/shows", params={"q": query, "embed[]": ["episodes", "cast"]}, timeout=12)
        r.raise_for_status()
        d = r.json()
        title_name = "Money Heist" if slug == "la-casa-de-papel" else d["name"]
        summary = strip_html(d.get("summary", ""))
        img_url = (d.get("image") or {}).get("original") or (d.get("image") or {}).get("medium")
        if img_url:
            img_bytes = requests.get(img_url, timeout=15).content
            save_poster_and_backdrop(img_bytes, slug)
            print(f"Saved real TV poster: {title_name}")

        cast = []
        for c in (d.get("_embedded", {}).get("cast") or [])[:5]:
            pname = c.get("person", {}).get("name")
            if pname and pname not in cast:
                cast.append(pname)

        episodes = []
        for ep in (d.get("_embedded", {}).get("episodes") or [])[:12]:
            if ep.get("season") and ep.get("number"):
                episodes.append({
                    "season": int(ep["season"]),
                    "episode": int(ep["number"]),
                    "title": ep.get("name") or f"Episode {ep['number']}",
                    "synopsis": strip_html(ep.get("summary", "")) or summary[:180],
                    "runtime_minutes": int(ep.get("runtime") or d.get("averageRuntime") or 48),
                })

        premiered = d.get("premiered") or "2020-01-01"
        year = int(premiered[:4])
        video_file = "videos/cinema-family.mp4" if rating in {"G", "PG"} else "videos/cinema-action.mp4"

        catalog.append({
            "slug": slug,
            "title": title_name,
            "kind": "series",
            "tagline": summary.split(".")[0][:180] + "." if summary else f"Watch {title_name} on Netflix.",
            "description": summary,
            "maturity_rating": rating,
            "genres": genres,
            "release_year": year,
            "runtime_minutes": int(d.get("averageRuntime") or 50),
            "language": d.get("language") or "English",
            "popularity_score": pop,
            "is_featured": featured,
            "director": creator,
            "cast": cast or ["Ensemble Cast"],
            "video_file": video_file,
            "episodes": episodes,
        })

    for slug, name, wiki_page, rating, genres, year, runtime, lang, pop, featured, director, cast in MOVIE_SPECS:
        time.sleep(0.35)
        r = requests.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{wiki_page}", headers=UA, timeout=12)
        r.raise_for_status()
        d = r.json()
        summary = d.get("extract") or f"{name} ({year}) feature film."
        img_url = (d.get("originalimage") or {}).get("source") or (d.get("thumbnail") or {}).get("source")
        if img_url:
            img_bytes = requests.get(img_url, headers=UA, timeout=15).content
            save_poster_and_backdrop(img_bytes, slug)
            print(f"Saved real Movie poster: {name}")

        video_file = "videos/cinema-family.mp4" if rating in {"G", "PG"} else "videos/cinema-action.mp4"
        catalog.append({
            "slug": slug,
            "title": name,
            "kind": "film",
            "tagline": d.get("description") or summary.split(".")[0][:180] + ".",
            "description": summary,
            "maturity_rating": rating,
            "genres": genres,
            "release_year": year,
            "runtime_minutes": runtime,
            "language": lang,
            "popularity_score": pop,
            "is_featured": featured,
            "director": director,
            "cast": cast,
            "video_file": video_file,
            "episodes": [],
        })

    MANIFEST_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(catalog)} real titles to {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
