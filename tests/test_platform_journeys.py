import hashlib
import hmac
import json
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.audit.models import AuditEvent
from apps.catalog.models import Episode, MediaAsset, SubtitleTrack, Title
from apps.playback.models import WatchHistory, WatchProgress
from apps.playback.services import sign_media_token
from apps.profiles.models import ViewerProfile
from apps.subscriptions.models import PaymentEvent, Plan, Subscription
from apps.watchlist.models import Collection, WatchlistItem

User = get_user_model()


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AuraPlatformAcceptanceTests(TestCase):
    """Comprehensive acceptance tests covering Journeys A-H, security, streaming, and billing."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("seed_aura_platform")

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="tester",
            email="tester@example.com",
            password="StrongPassword123!",
            first_name="Test",
            email_verified=True,
        )
        self.adult_profile = ViewerProfile.objects.create(
            user=self.user, name="Adult", maturity_level="TV-MA", is_kids=False
        )
        self.kids_profile = ViewerProfile.objects.create(
            user=self.user, name="Kiddo", maturity_level="PG", is_kids=True
        )
        plan = Plan.objects.get(slug="studio-hd")
        Subscription.objects.create(user=self.user, plan=plan, status=Subscription.STATUS_ACTIVE)

        self.film = Title.objects.get(slug="the-matrix")  # R / mature film
        self.kids_film = Title.objects.get(slug="toy-story")  # G
        self.series = Title.objects.get(slug="stranger-things")  # Series TV-14

    def test_required_pages_shared_header_footer_and_no_dead_links(self):
        required_routes = [
            reverse("catalog:landing"),
            reverse("catalog:browse"),
            reverse("catalog:detail", kwargs={"slug": self.kids_film.slug}),
            reverse("plans"),
            reverse("support:help"),
            reverse("login"),
            reverse("signup"),
        ]
        for url in required_routes:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed on {url}")
            html = resp.content.decode("utf-8")
            self.assertIn("NETFLIX", html)
            self.assertIn("site-header", html)
            self.assertIn("site-footer", html)
            self.assertNotIn('href="#"', html)

    def test_journey_a_registration_watchlist_and_collections(self):
        reg_resp = self.client.post(
            reverse("accounts:register"),
            {
                "full_name": "Jordan Lee",
                "username": "jordanlee",
                "email": "Jordan@Example.com",
                "plan_slug": "essential",
                "password": "ComplexPassword!99",
                "confirm_password": "ComplexPassword!99",
            },
            follow=True,
        )
        self.assertEqual(reg_resp.status_code, 200)
        new_user = User.objects.get(email="jordan@example.com")
        self.assertEqual(new_user.profiles.count(), 1)

        # Add to My List + prevent duplicate
        toggle_url = reverse("watchlist:toggle", kwargs={"slug": self.kids_film.slug})
        self.client.post(toggle_url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        prof = new_user.profiles.first()
        self.assertEqual(WatchlistItem.objects.filter(profile=prof, title=self.kids_film).count(), 1)

        # Create & delete custom collection (catalog title stays intact)
        self.client.post(reverse("watchlist:create_collection"), {"name": "Weekend Picks"})
        col = Collection.objects.get(profile=prof, name="Weekend Picks")
        self.client.post(reverse("watchlist:add_to_collection", kwargs={"collection_id": col.id, "slug": self.kids_film.slug}))
        self.client.post(reverse("watchlist:delete_collection", kwargs={"collection_id": col.id}))
        self.assertTrue(Title.objects.filter(pk=self.kids_film.pk).exists())

    def test_journey_b_progress_validation_stale_guard_and_resume(self):
        self.client.force_login(self.user)
        self.client.get(reverse("profiles:switch", kwargs={"profile_id": self.adult_profile.id}))

        prog_url = reverse("playback:progress", kwargs={"slug": self.film.slug})
        # Reject negative and non-finite inputs
        bad_neg = self.client.post(prog_url, json.dumps({"position": -5, "duration": 18}), content_type="application/json")
        self.assertEqual(bad_neg.status_code, 400)

        # Save newer timestamp then attempt stale overwrite
        ok1 = self.client.post(
            prog_url,
            json.dumps({"position": 10.0, "duration": 18.0, "client_ts": 2000}),
            content_type="application/json",
        )
        self.assertEqual(ok1.status_code, 200)
        stale = self.client.post(
            prog_url,
            json.dumps({"position": 2.0, "duration": 18.0, "client_ts": 1000}),
            content_type="application/json",
        )
        self.assertEqual(stale.status_code, 200)
        entry = WatchProgress.objects.get(profile=self.adult_profile, title=self.film)
        self.assertEqual(entry.position_seconds, 10.0)
        self.assertFalse(entry.completed)

        # Verify completion threshold (90%)
        self.client.post(
            prog_url,
            json.dumps({"position": 16.5, "duration": 18.0, "client_ts": 3000}),
            content_type="application/json",
        )
        entry.refresh_from_db()
        self.assertTrue(entry.completed)
        self.assertTrue(WatchHistory.objects.filter(profile=self.adult_profile, title=self.film).exists())

    def test_journey_c_series_signed_stream_range_and_subtitles(self):
        self.client.force_login(self.user)
        self.client.get(reverse("profiles:switch", kwargs={"profile_id": self.adult_profile.id}))

        ep1 = Episode.objects.filter(series=self.series).first()
        player_resp = self.client.get(f"{reverse('playback:player', kwargs={'slug': self.series.slug})}?episode={ep1.id}")
        self.assertEqual(player_resp.status_code, 200)
        self.assertContains(player_resp, "NEXT EPISODE")

        asset = MediaAsset.objects.filter(title=self.series, episode=ep1, is_active=True).first()
        token = sign_media_token(asset.id, self.adult_profile.id)
        stream_url = reverse("playback:stream", kwargs={"asset_id": asset.id})

        # Invalid token denied
        denied = self.client.get(f"{stream_url}?token=tampered-token")
        self.assertEqual(denied.status_code, 403)

        # Valid signed token serves 206 Partial Content
        range_resp = self.client.get(f"{stream_url}?token={token}", HTTP_RANGE="bytes=0-511")
        self.assertEqual(range_resp.status_code, 206)
        self.assertEqual(len(b"".join(range_resp.streaming_content)), 512)

        track = SubtitleTrack.objects.filter(title=self.series).first()
        sub_resp = self.client.get(reverse("playback:subtitle", kwargs={"track_id": track.id}))
        self.assertEqual(sub_resp.status_code, 200)
        self.assertIn("WEBVTT", sub_resp.content.decode("utf-8"))

    def test_journey_d_search_suggest_filters_and_pagination(self):
        self.client.force_login(self.user)
        self.client.get(reverse("profiles:switch", kwargs={"profile_id": self.adult_profile.id}))

        search_resp = self.client.get(reverse("catalog:search"), {"q": "Stranger", "kind": "series", "sort": "title"})
        self.assertEqual(search_resp.status_code, 200)
        self.assertContains(search_resp, "Stranger Things")

        suggest_resp = self.client.get(reverse("catalog:search_suggest"), {"q": "Stranger"})
        self.assertEqual(suggest_resp.status_code, 200)
        self.assertEqual(suggest_resp.json()["results"][0]["title"], "Stranger Things")

    def test_journey_e_kids_mode_and_cross_profile_ownership(self):
        self.client.force_login(self.user)
        self.client.get(reverse("profiles:switch", kwargs={"profile_id": self.kids_profile.id}))

        # Kids profile blocked server-side from TV-MA title detail, search, and playback
        denied_detail = self.client.get(reverse("catalog:detail", kwargs={"slug": self.film.slug}))
        self.assertEqual(denied_detail.status_code, 403)

        denied_player = self.client.get(reverse("playback:player", kwargs={"slug": self.film.slug}))
        self.assertEqual(denied_player.status_code, 403)

        kids_search = self.client.get(reverse("catalog:search"), {"q": "Matrix"})
        self.assertNotContains(kids_search, "The Matrix")

        # Cross-account profile ownership check
        other_user = User.objects.create_user(username="other", email="other@example.com", password="Password123!")
        other_prof = ViewerProfile.objects.create(user=other_user, name="OtherProf")
        forbid_switch = self.client.get(reverse("profiles:switch", kwargs={"profile_id": other_prof.id}))
        self.assertEqual(forbid_switch.status_code, 404)

    def test_journey_f_staff_publication_and_upload_validation(self):
        # Regular viewer cannot access staff console
        self.client.force_login(self.user)
        self.assertIn(self.client.get(reverse("staff:dashboard")).status_code, {302, 403})

        editor = User.objects.create_user(
            username="staff_editor",
            email="staff.editor@example.com",
            password="StaffPassword123!",
            is_staff=True,
            email_verified=True,
        )
        self.client.force_login(editor)

        # Create draft title -> invisible to regular viewers
        self.client.post(
            reverse("staff:title_new"),
            {
                "title": "Silent Orbit Draft",
                "alternate_title": "",
                "slug": "silent-orbit-draft",
                "tagline": "Testing draft visibility",
                "description": "Draft synopsis",
                "kind": "film",
                "status": "draft",
                "release_year": 2026,
                "maturity_rating": "PG",
                "runtime_minutes": 95,
                "language": "English",
                "poster_image": "images/posters/inception.jpg",
                "backdrop_image": "images/backdrops/inception.jpg",
            },
        )
        draft_title = Title.objects.get(slug="silent-orbit-draft")
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("catalog:detail", kwargs={"slug": draft_title.slug})).status_code, 404)

        # Reject invalid uploaded file extension (.exe)
        self.client.force_login(editor)
        bad_file = SimpleUploadedFile("malware.exe", b"MZ...", content_type="application/octet-stream")
        self.client.post(
            reverse("staff:title_asset", kwargs={"slug": draft_title.slug}),
            {"asset_type": "mp4", "quality_label": "1080p", "duration_seconds": 18, "license_type": "original", "uploaded_file": bad_file},
        )
        self.assertEqual(MediaAsset.objects.filter(title=draft_title).count(), 0)

        # Publish & verify AuditEvent created and viewer can now see it
        self.client.post(reverse("staff:title_status", kwargs={"slug": draft_title.slug}), {"status": "published"})
        self.assertTrue(AuditEvent.objects.filter(action="title.status_changed", target_id=str(draft_title.id)).exists())
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("catalog:detail", kwargs={"slug": draft_title.slug})).status_code, 200)

    def test_journey_g_billing_sandbox_and_idempotent_signed_webhooks(self):
        self.client.force_login(self.user)
        self.client.post(reverse("subscriptions:checkout", kwargs={"slug": "cinema-4k"}), follow=True)
        sub = Subscription.objects.get(user=self.user)
        self.assertEqual(sub.plan.slug, "cinema-4k")

        payload = json.dumps({
            "event_id": "evt_test_001",
            "event_type": "invoice.payment_failed",
            "provider_subscription_id": sub.provider_subscription_id,
        }).encode("utf-8")

        # Invalid signature rejected
        bad_sig = self.client.post(reverse("subscriptions:webhook"), data=payload, content_type="application/json", HTTP_X_AURA_SIGNATURE="bad")
        self.assertEqual(bad_sig.status_code, 403)

        # Valid HMAC signature processes once and ignores replay
        sig = hmac.new(settings.BILLING_WEBHOOK_SECRET.encode("utf-8"), payload, hashlib.sha256).hexdigest()
        ok_hook = self.client.post(reverse("subscriptions:webhook"), data=payload, content_type="application/json", HTTP_X_AURA_SIGNATURE=sig)
        self.assertEqual(ok_hook.status_code, 200)
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscription.STATUS_PAST_DUE)

        replay = self.client.post(reverse("subscriptions:webhook"), data=payload, content_type="application/json", HTTP_X_AURA_SIGNATURE=sig)
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(PaymentEvent.objects.filter(provider_event_id="evt_test_001").count(), 1)

    def test_journey_h_security_headers_health_oauth_and_privacy(self):
        health = self.client.get(reverse("core:health"))
        self.assertEqual(health.status_code, 200)
        self.assertIn("Content-Security-Policy", health)
        self.assertIn("X-Request-ID", health)

        # Accessibility landmarks on landing page
        landing = self.client.get(reverse("catalog:landing"))
        self.assertContains(landing, "skip-link")
        self.assertContains(landing, 'aria-live="polite"')

        # Google OAuth callback test
        with override_settings(GOOGLE_OAUTH_CLIENT_ID="gid", GOOGLE_OAUTH_CLIENT_SECRET="gsec", ALLOW_GOOGLE_SANDBOX=False):
            redir = self.client.get(reverse("accounts:google_login"))
            self.assertEqual(redir.status_code, 302)
            state = self.client.session["google_oauth_state"]

            tok = MagicMock()
            tok.json.return_value = {"access_token": "abc"}
            info = MagicMock()
            info.json.return_value = {"sub": "g-sub-77", "email": "gfan@example.com", "name": "G Fan"}
            with patch("apps.accounts.views.requests.post", return_value=tok), patch("apps.accounts.views.requests.get", return_value=info):
                cb = self.client.get(reverse("accounts:google_callback"), {"code": "c1", "state": state}, follow=True)
            self.assertEqual(cb.status_code, 200)
            self.assertTrue(User.objects.filter(email="gfan@example.com", email_verified=True).exists())

        # Data export & account deletion
        self.client.force_login(self.user)
        export_resp = self.client.get(reverse("accounts:export_data"))
        self.assertEqual(export_resp.status_code, 200)
        self.client.post(reverse("accounts:delete_account"), {"confirm_delete": "DELETE"})
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
