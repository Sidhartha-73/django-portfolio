from pathlib import Path
from shutil import copyfile

from django.contrib.staticfiles import finders
from django.core.management.base import BaseCommand, CommandError
from django.template.loader import render_to_string

from portfolio.forms import ContactForm
from portfolio.views import portfolio_context


class Command(BaseCommand):
    help = "Export the public portfolio and its assets to an empty GitHub Pages directory."

    def add_arguments(self, parser):
        parser.add_argument("destination", type=Path)

    def handle(self, *args, destination, **options):
        destination.mkdir(exist_ok=True, parents=True)
        if any(destination.iterdir()):
            raise CommandError("Use an empty directory to avoid publishing unrelated files.")

        context = portfolio_context(ContactForm())
        context["static_site"] = True
        html = render_to_string("portfolio/index.html", context)

        # Copy only assets referenced by the public site, never the full media tree.
        assets = ["portfolio/style.css", "portfolio/site.js"]
        photo = context["profile"].photo
        if not photo:
            assets.append("portfolio/images/profile.jpg")
        for name in assets:
            target = destination / "static" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            copyfile(finders.find(name), target)

        images = [photo, *(project.image for project in context["projects"])]
        for image in filter(bool, images):
            target = destination / "media" / image.name
            if not target.resolve().is_relative_to((destination / "media").resolve()):
                raise CommandError("Invalid public image path.")
            target.parent.mkdir(parents=True, exist_ok=True)
            copyfile(image.path, target)

        # Project Pages sites are served under a repository-specific prefix.
        html = html.replace('src="/static/', 'src="static/').replace('href="/static/', 'href="static/')
        html = html.replace('src="/media/', 'src="media/')
        (destination / "index.html").write_text(html, encoding="utf-8")
        (destination / ".nojekyll").touch()
