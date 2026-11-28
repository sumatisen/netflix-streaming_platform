import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.audit.services import ensure_staff_roles
from apps.catalog.models import (
    AudioTrack,
    Credit,
    CuratedCollection,
    Episode,
    Genre,
    MediaAsset,
    Person,
    Season,
    SubtitleTrack,
    Title,
    TitleGenre,
)
from apps.profiles.models import ViewerProfile
from apps.subscriptions.models import Plan, Subscription

User = get_user_model()
MANIFEST_PATH = Path(__file__).resolve().parent.parent.parent / "seed_catalog.json"


def _write_vtt(slug: str, title_name: str, tagline: str, vtt_path: Path):
    vtt_path.parent.mkdir(parents=True, exist_ok=True)
    vtt_path.write_text(
        f"WEBVTT\n\n00:00:00.500 --> 00:00:05.000\n{title_name}\n\n"
        f"00:00:05.200 --> 00:00:12.000\n{tagline}\n",
        encoding="utf-8",
    )


class Command(BaseCommand):
    help = "Seed real movies, TV series, posters, episodes, media assets, plans, and dev accounts."

    def handle(self, *args, **options):
        ensure_staff_roles()

        plans_data = [
            ("free", "Free Preview", "Ad-free preview across selected family and open cinema titles.", 0, 1, "720p HD", "Starter"),
            ("essential", "Essential", "Full catalog streaming on 1 screen with offline downloads.", 799, 1, "1080p HD", "Good Value"),
            ("studio-hd", "Studio HD", "Unlimited catalog on 2 simultaneous screens with up to 5 profiles.", 1399, 2, "1080p Full HD", "Most Popular"),
            ("cinema-4k", "Cinema 4K", "4K Ultra HD streaming on 4 screens with spatial audio.", 1999, 4, "4K Ultra HD", "Flagship"),
        ]
        for slug, name, desc, cents, streams, res, badge in plans_data:
            Plan.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name, "description": desc, "price_cents": cents,
                    "max_streams": streams, "max_resolution": res, "badge": badge, "is_active": True,
                },
            )

        catalog = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        seeded_slugs = {item["slug"] for item in catalog}
        # Clean up legacy placeholder titles so only real catalog titles remain
        Title.objects.exclude(slug__in=seeded_slugs).delete()

        col_editors, _ = CuratedCollection.objects.update_or_create(
            slug="netflix-spotlight",
            defaults={"title": "Critically Acclaimed Picks", "description": "Iconic cinema and flagship series.", "display_order": 1},
        )
        col_family, _ = CuratedCollection.objects.update_or_create(
            slug="family-matinee",
            defaults={"title": "Kids & Family Favorites", "description": "Approved for all-ages and Kids profiles.", "display_order": 2},
        )

        media_dir = Path(settings.MEDIA_ROOT)

        for item in catalog:
            slug = item["slug"]
            poster_rel = f"images/posters/{slug}.jpg"
            backdrop_rel = f"images/backdrops/{slug}.jpg"
            video_rel = item["video_file"]
            vtt_rel = f"subtitles/{slug}.vtt"
            _write_vtt(slug, item["title"], item["tagline"], media_dir / vtt_rel)

            title_obj, _ = Title.objects.update_or_create(
                slug=slug,
                defaults={
                    "title": item["title"][:140],
                    "tagline": item["tagline"][:220],
                    "description": item["description"],
                    "kind": item["kind"],
                    "status": Title.STATUS_PUBLISHED,
                    "release_year": item["release_year"],
                    "maturity_rating": item["maturity_rating"],
                    "runtime_minutes": item["runtime_minutes"],
                    "language": item["language"],
                    "poster_image": poster_rel,
                    "backdrop_image": backdrop_rel,
                    "is_featured": item["is_featured"],
                    "popularity_score": item["popularity_score"],
                },
            )

            TitleGenre.objects.filter(title=title_obj).delete()
            for g_name in item["genres"]:
                genre_obj, _ = Genre.objects.get_or_create(slug=slugify(g_name), defaults={"name": g_name})
                TitleGenre.objects.get_or_create(title=title_obj, genre=genre_obj)

            Credit.objects.filter(title=title_obj).delete()
            dir_person, _ = Person.objects.get_or_create(slug=slugify(item["director"])[:50], defaults={"name": item["director"][:120]})
            Credit.objects.create(title=title_obj, person=dir_person, role=Credit.ROLE_DIRECTOR, billing_order=1)
            for idx, actor_name in enumerate(item["cast"], start=2):
                p, _ = Person.objects.get_or_create(slug=slugify(actor_name)[:50], defaults={"name": actor_name[:120]})
                Credit.objects.create(title=title_obj, person=p, role=Credit.ROLE_CAST, billing_order=idx)

            MediaAsset.objects.update_or_create(
                title=title_obj,
                episode=None,
                quality_label="1080p",
                defaults={
                    "asset_type": MediaAsset.TYPE_MP4,
                    "storage_key": video_rel,
                    "duration_seconds": 52 if "sintel" in video_rel or "action" in video_rel else 33,
                    "license_type": MediaAsset.LICENSE_CC0,
                    "license_notes": "Blender Foundation Creative Commons sample stream",
                    "is_active": True,
                },
            )
            SubtitleTrack.objects.update_or_create(
                title=title_obj,
                episode=None,
                language_code="en",
                defaults={"label": "English (CC)", "file_key": vtt_rel, "is_default": True},
            )
            AudioTrack.objects.get_or_create(
                title=title_obj,
                episode=None,
                language_code=item["language"][:2].lower(),
                defaults={"label": f"{item['language']} (Original)", "channel_layout": "Stereo AAC"},
            )

            for ep_data in item.get("episodes", []):
                season, _ = Season.objects.get_or_create(
                    series=title_obj,
                    season_number=ep_data["season"],
                    defaults={"title": f"Season {ep_data['season']}", "release_year": item["release_year"]},
                )
                ep, _ = Episode.objects.update_or_create(
                    season=season,
                    episode_number=ep_data["episode"],
                    defaults={
                        "series": title_obj,
                        "title": ep_data["title"][:140],
                        "synopsis": ep_data["synopsis"],
                        "duration_minutes": ep_data["runtime_minutes"],
                        "runtime_seconds": 52,
                        "thumbnail_image": backdrop_rel,
                        "is_published": True,
                    },
                )
                MediaAsset.objects.update_or_create(
                    title=title_obj,
                    episode=ep,
                    quality_label="1080p",
                    defaults={
                        "asset_type": MediaAsset.TYPE_MP4,
                        "storage_key": video_rel,
                        "duration_seconds": 52,
                        "license_type": MediaAsset.LICENSE_CC0,
                        "is_active": True,
                    },
                )

            if item["is_featured"]:
                col_editors.titles.add(title_obj)
            if item["maturity_rating"] in {"G", "PG", "TV-Y7"}:
                col_family.titles.add(title_obj)

        if settings.DEBUG:
            studio_plan = Plan.objects.get(slug="studio-hd")
            viewer, created = User.objects.get_or_create(
                email="poorak.pandey@gmail.com",
                defaults={"username": "poorak_pandey", "first_name": "Poorak", "last_name": "Pandey", "email_verified": True},
            )
            if created:
                viewer.set_password("AuraDemo123!")
                viewer.save()
            ViewerProfile.objects.get_or_create(user=viewer, name="Poorak Pandey", defaults={"avatar_key": ViewerProfile.AVATAR_SAPPHIRE})
            ViewerProfile.objects.get_or_create(user=viewer, name="Gunj Tibrewala", defaults={"avatar_key": ViewerProfile.AVATAR_TITANIUM})
            ViewerProfile.objects.get_or_create(user=viewer, name="Sumati Sen", defaults={"avatar_key": ViewerProfile.AVATAR_AMBER})
            Subscription.objects.get_or_create(user=viewer, defaults={"plan": studio_plan, "status": Subscription.STATUS_ACTIVE, "provider": "sandbox"})

            editor, e_created = User.objects.get_or_create(
                email="editor@auracinema.example",
                defaults={"username": "aura_editor", "first_name": "Studio", "last_name": "Editor", "is_staff": True, "email_verified": True},
            )
            if e_created:
                editor.set_password("AuraStaff123!")
                editor.save()
            ViewerProfile.objects.get_or_create(user=editor, name="Editor", defaults={"avatar_key": ViewerProfile.AVATAR_TITANIUM})

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(catalog)} real movies and series."))
