import re
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command, CommandError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from PIL import Image

from .models import ContactMessage, Profile, Project, ResumeEntry, Skill


class HomepageTests(TestCase):
    def test_homepage_renders_blank_contact_form(self):
        response = self.client.get("/")

        self.assertTemplateUsed(response, "portfolio/index.html")
        self.assertContains(response, 'id="projects"')
        self.assertContains(response, 'id="contact"')
        self.assertFalse(response.context["contact_form"].is_bound)
        for field in ("name", "email", "subject", "message", "csrfmiddlewaretoken"):
            self.assertContains(response, f'name="{field}"')

    def test_no_resume_download(self):
        response = self.client.get("/")
        self.assertNotContains(response, "download")
        self.assertNotContains(response, ".pdf")
        self.assertEqual(self.client.get("/resume.pdf").status_code, 404)
        self.assertEqual(self.client.get("/static/portfolio/files/RESUME%20.pdf").status_code, 404)

    def test_resume_entries_render_in_sections_in_position_order(self):
        for position, title in [(2, "Previous role"), (1, "Current role")]:
            ResumeEntry.objects.create(
                section=ResumeEntry.Section.EXPERIENCE,
                title=title, organization="Example Lab", position=position,
            )
        ResumeEntry.objects.create(
            section=ResumeEntry.Section.EDUCATION, title="Software engineering",
            organization="Example College", period="2018 – 2022",
        )
        response = self.client.get("/")
        page = response.content.decode()
        self.assertContains(response, "<h3>Experience</h3>", count=1)
        self.assertLess(page.index("Current role"), page.index("Previous role"))
        self.assertContains(response, "Example College")
        self.assertContains(response, "2018 – 2022")
        self.assertNotContains(response, "Certifications")


class ProjectListingTests(TestCase):
    def test_initial_listing_features_editable_portfolio(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Developer portfolio")
        self.assertContains(response, "https://github.com/Sidhartha-73/django-portfolio")
        Project.objects.all().delete()
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, "Developer portfolio")
        self.assertContains(response, "Get in touch")

    def test_projects_are_shown_newest_first(self):
        Project.objects.all().delete()
        newest = Project.objects.create(title="Recent work")
        older = Project.objects.create(title="Earlier work")
        # Make creation dates disagree with primary key order.
        older.created_at = newest.created_at - timedelta(days=1)
        older.save(update_fields=["created_at"])

        response = self.client.get(reverse("home"))

        self.assertNotContains(response, "Developer portfolio")
        page = response.content.decode()
        self.assertLess(page.index(newest.title), page.index(older.title))
        self.assertNotContains(response, 'href=""')

    def test_project_card_displays_details_and_links(self):
        project = Project.objects.create(
            title="Transit map",
            description="Explore local bus routes.",
            technologies="Python Leaflet",
            image="projects/map.jpg",
            project_url="https://example.com/map",
            github_url="https://github.com/example/map",
            live_demo_url="https://example.com/demo",
        )

        response = self.client.get(reverse("home"))

        self.assertContains(response, project.title)
        self.assertContains(response, project.description)
        self.assertContains(response, f'src="{project.image.url}"')
        for tech in ("Python", "Leaflet"):
            self.assertContains(response, f"<li>{tech}</li>", html=True)
        for url in (project.project_url, project.github_url, project.live_demo_url):
            self.assertContains(response, f'href="{url}"')


class ContactFormTests(TestCase):
    def setUp(self):
        self.url = reverse("home")
        self.data = {
            "name": "Sam Lee",
            "email": "sam@example.com",
            "subject": "Project inquiry",
            "message": "Are you available next month?",
        }

    def test_valid_submission_saves_once_and_shows_confirmation(self):
        response = self.client.post(self.url, self.data, follow=True)

        self.assertRedirects(response, self.url + "#contact")
        self.assertContains(response, "Your message has been sent successfully.")
        self.assertFalse(response.context["contact_form"].is_bound)
        message = ContactMessage.objects.get()
        for field, value in self.data.items():
            self.assertEqual(getattr(message, field), value)

    def test_invalid_email_shows_error_and_preserves_message(self):
        self.data["email"] = "invalid"
        response = self.client.post(self.url, self.data)

        self.assertContains(response, "Enter a valid email address.")
        self.assertContains(response, self.data["message"])
        self.assertFalse(ContactMessage.objects.exists())

    def test_blank_submission_requires_every_field(self):
        response = self.client.post(self.url, {})

        self.assertEqual(response.status_code, 200)
        form = response.context["contact_form"]
        for field in self.data:
            self.assertFormError(form, field, "This field is required.")
        self.assertFalse(ContactMessage.objects.exists())

    def test_overlong_message_is_rejected(self):
        self.data["message"] = "x" * 5001
        response = self.client.post(self.url, self.data)
        self.assertTrue(response.context["contact_form"].has_error("message", "max_length"))
        self.assertFalse(ContactMessage.objects.exists())

    def test_missing_csrf_token_is_rejected(self):
        response = Client(enforce_csrf_checks=True).post(self.url, self.data)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(ContactMessage.objects.exists())

    @override_settings(CONTACT_NOTIFY_TO="")
    def test_notifications_are_opt_in(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, self.data)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIsNone(ContactMessage.objects.get().notified_at)

    @override_settings(CONTACT_NOTIFY_TO="owner@example.org", DEFAULT_FROM_EMAIL="site@example.org")
    def test_owner_notified_only_after_save(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, self.data)
            self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ["owner@example.org"])
        self.assertEqual(email.from_email, "site@example.org")
        self.assertEqual(email.reply_to, [self.data["email"]])
        self.assertIn(self.data["subject"], email.body)
        self.assertIn(self.data["message"], email.body)
        self.assertIsNotNone(ContactMessage.objects.get().notified_at)

    @override_settings(CONTACT_NOTIFY_TO="owner@example.org")
    def test_failed_notification_can_be_retried_once_in_admin(self):
        with self.assertLogs("portfolio.notifications", level="WARNING"):
            with patch("portfolio.notifications.EmailMessage.send", side_effect=TimeoutError):
                with self.captureOnCommitCallbacks(execute=True):
                    response = self.client.post(self.url, self.data)
        self.assertRedirects(response, self.url + "#contact")
        message = ContactMessage.objects.get()
        self.assertIsNone(message.notified_at)

        self.client.force_login(get_user_model().objects.create_superuser(username="owner"))
        url = reverse("admin:portfolio_contactmessage_changelist")
        data = {"action": "retry_notifications", "_selected_action": [message.pk]}
        self.client.post(url, data)
        self.client.post(url, data)
        self.assertEqual(len(mail.outbox), 1)
        message.refresh_from_db()
        self.assertIsNotNone(message.notified_at)


class ContentTests(TestCase):
    def test_custom_skills_are_ordered_by_position(self):
        Skill.objects.all().delete()
        Skill.objects.create(name="TypeScript", position=2)
        Skill.objects.create(name="Rust", description="Systems programming", position=1)
        response = self.client.get("/")
        page = response.content.decode()
        self.assertLess(page.index("Rust"), page.index("TypeScript"))
        self.assertContains(response, "Systems programming")

    def test_empty_skills_leave_no_broken_section_links(self):
        Skill.objects.all().delete()
        response = self.client.get("/")
        self.assertNotContains(response, 'id="skills"')
        self.assertNotContains(response, 'href="#skills"')

    def test_every_internal_link_resolves_to_a_section(self):
        response = self.client.get("/")
        page = response.content.decode()
        for fragment in re.findall(r'<a [^>]*href="#([^"]+)"', page):
            self.assertContains(response, f'id="{fragment}"', count=1)


class ProfileAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_superuser(username="editor"))
        self.url = reverse("admin:portfolio_profile_change", args=[1])
        self.data = {
            "name": "Alex Liu",
            "role": "Web developer",
            "introduction": "I build tools for libraries.",
            "about": "I work on catalogues.",
            "email": "alex@example.com",
            "linkedin_url": "",
            "github_url": "",
            "_save": "Save",
        }
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=media.name))

    def test_admin_changes_appear_on_homepage(self):
        photo = BytesIO()
        Image.new("RGB", (8, 8)).save(photo, "PNG")
        self.data["photo"] = SimpleUploadedFile("headshot.png", photo.getvalue(), "image/png")
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, reverse("admin:portfolio_profile_changelist"))

        profile = Profile.objects.get()
        response = self.client.get("/")
        for field in ("name", "role", "introduction", "about", "email"):
            self.assertContains(response, self.data[field])
        self.assertContains(response, f'src="{profile.photo.url}"')
        self.assertNotContains(response, "LinkedIn")
        photo_response = self.client.get(profile.photo.url)
        self.assertEqual(photo_response["Content-Type"], "image/png")
        self.assertEqual(b"".join(photo_response.streaming_content), photo.getvalue())

    def test_project_image_is_public_only_while_in_use(self):
        project = Project.objects.create(
            title="Example",
            image=SimpleUploadedFile("example.jpg", b"thumbnail", "image/jpeg"),
        )
        url = project.image.url
        response = self.client.get(url)
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertEqual(b"".join(response.streaming_content), b"thumbnail")
        project.delete()
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_private_files_are_not_served_as_images(self):
        for path in ("/media/resumes/sample.pdf", "/media/profile/sample.html", "/media/other/file.png"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_admin_offers_resume_entries_instead_of_pdf_uploads(self):
        self.assertNotContains(self.client.get(self.url), 'name="resume"')
        response = self.client.get(reverse("admin:portfolio_resumeentry_add"))
        self.assertContains(response, 'name="organization"')

    def test_admin_cannot_add_a_second_profile(self):
        response = self.client.get(reverse("admin:portfolio_profile_add"))
        self.assertEqual(response.status_code, 403)


class PagesExportTests(TestCase):
    def test_pages_export_contains_only_public_assets(self):
        ContactMessage.objects.create(
            name="Visitor", email="private@example.org", subject="Private", message="Personal note"
        )
        with TemporaryDirectory() as directory:
            call_command("export_pages", directory)
            root = Path(directory)
            files = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
            self.assertEqual(files, {
                ".nojekyll", "index.html", "static/portfolio/style.css",
                "static/portfolio/site.js", "static/portfolio/images/profile.jpg",
            })
            html = (root / "index.html").read_text(encoding="utf-8")
            self.assertIn('src="static/portfolio/site.js"', html)
            self.assertIn('href="static/portfolio/style.css"', html)
            self.assertIn("Open email app", html)
            for private in ("private@example.org", "csrfmiddlewaretoken", ".pdf", 'method="post"'):
                self.assertNotIn(private, html)
            with self.assertRaises(CommandError):
                call_command("export_pages", directory)
