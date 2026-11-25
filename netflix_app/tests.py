from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from .models import ContactInquiry, MediaTitle, WatchlistItem

User = get_user_model()


class NetflixSiteTests(TestCase):
    """End-to-end tests covering all mandatory pages, forms, navigation, and auth."""

    def setUp(self):
        self.featured = MediaTitle.objects.filter(is_featured=True).first() or MediaTitle.objects.first()
        self.assertIsNotNone(self.featured, "Catalog migration should seed MediaTitle records.")

    def test_all_pages_render_shared_header_footer_and_no_dead_links(self):
        routes = [
            reverse("home"),
            reverse("browse"),
            reverse("detail", kwargs={"slug": self.featured.slug}),
            reverse("plans"),
            reverse("login"),
            reverse("signup"),
        ]
        for url in routes:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, f"Failed on {url}")
            html = response.content.decode("utf-8")
            self.assertIn("NETFLIX", html)
            self.assertIn("site-header", html)
            self.assertIn("site-footer", html)
            self.assertNotIn('href="#"', html)

    def test_browse_search_and_filters(self):
        resp = self.client.get(reverse("browse"), {"q": self.featured.title})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.featured.title)

        resp_genre = self.client.get(reverse("browse"), {"genre": self.featured.genre})
        self.assertEqual(resp_genre.status_code, 200)
        self.assertContains(resp_genre, self.featured.title)

        resp_empty = self.client.get(reverse("browse"), {"q": "zzzz-nonexistent-title"})
        self.assertEqual(resp_empty.status_code, 200)
        self.assertContains(resp_empty, "No titles matched your filter")

    def test_detail_page_and_watchlist_toggle(self):
        detail_url = reverse("detail", kwargs={"slug": self.featured.slug})
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, escape(self.featured.description))

        toggle_url = reverse("toggle_watchlist", kwargs={"slug": self.featured.slug})
        add_resp = self.client.post(toggle_url, {"next": detail_url}, follow=True)
        self.assertEqual(add_resp.status_code, 200)
        self.assertEqual(WatchlistItem.objects.count(), 1)

        remove_resp = self.client.post(toggle_url, {"next": detail_url}, follow=True)
        self.assertEqual(remove_resp.status_code, 200)
        self.assertEqual(WatchlistItem.objects.count(), 0)

        missing_resp = self.client.get(reverse("detail", kwargs={"slug": "does-not-exist"}))
        self.assertEqual(missing_resp.status_code, 404)

    def test_plans_contact_form_validation_and_submission(self):
        plans_url = reverse("plans")
        invalid_resp = self.client.post(
            plans_url,
            {"name": "", "email": "bad-email", "topic": "Billing", "message": ""},
        )
        self.assertEqual(invalid_resp.status_code, 200)
        self.assertEqual(ContactInquiry.objects.count(), 0)
        self.assertContains(invalid_resp, "Please enter your name.")
        self.assertContains(invalid_resp, "Please enter a valid email address.")

        valid_resp = self.client.post(
            plans_url,
            {
                "name": "Gunj Tibrewala",
                "email": "gunj@example.com",
                "topic": "Membership & Billing",
                "message": "Interested in Premium 4K.",
            },
            follow=True,
        )
        self.assertEqual(valid_resp.status_code, 200)
        self.assertEqual(ContactInquiry.objects.count(), 1)
        self.assertContains(valid_resp, "Your inquiry has been received")

    def test_signup_validation_password_hashing_and_login_flow(self):
        signup_url = reverse("signup")
        mismatch_resp = self.client.post(
            signup_url,
            {
                "full_name": "Alex Rivera",
                "username": "alexrivera",
                "email": "alex@example.com",
                "plan": "standard",
                "password": "secret123",
                "confirm_password": "different123",
            },
        )
        self.assertEqual(mismatch_resp.status_code, 200)
        self.assertContains(mismatch_resp, "Passwords do not match.")
        self.assertFalse(User.objects.filter(username="alexrivera").exists())

        ok_resp = self.client.post(
            signup_url,
            {
                "full_name": "Alex Rivera",
                "username": "alexrivera",
                "email": "alex@example.com",
                "plan": "premium",
                "password": "mysecurepassword",
                "confirm_password": "mysecurepassword",
            },
            follow=True,
        )
        self.assertEqual(ok_resp.status_code, 200)
        user = User.objects.get(username="alexrivera")
        self.assertNotEqual(user.password, "mysecurepassword")
        self.assertTrue(user.check_password("mysecurepassword"))

        logout_resp = self.client.post(reverse("logout"), follow=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertContains(logout_resp, "You have been signed out.")

        bad_login = self.client.post(
            reverse("login"),
            {"identifier": "alex@example.com", "password": "wrongpassword"},
        )
        self.assertEqual(bad_login.status_code, 200)
        self.assertContains(bad_login, "Invalid email/username or password.")

        email_login = self.client.post(
            reverse("login"),
            {"identifier": "alex@example.com", "password": "mysecurepassword"},
            follow=True,
        )
        self.assertEqual(email_login.status_code, 200)
        self.assertContains(email_login, "Welcome back, Alex!")
