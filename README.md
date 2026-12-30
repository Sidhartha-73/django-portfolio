# Django portfolio

A single-page portfolio with a Django admin dashboard for profile information, skills, projects and messages. The public site supports light and dark themes and works without JavaScript.

## Local development

Use Python 3.12 or later. Run these commands from the repository root in a shell without production environment variables.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit `/` for the site or sign in at `/admin/`. Local management commands default to debug mode and SQLite. The application reads process environment variables directly.

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Tests use a separate database and temporary upload storage.

## Editing content

- **Profiles** contains one record. Review the seeded name, bio, contact email and social links before publishing. Clearing a social URL hides that link. Upload a portrait to replace the bundled profile image. Only upload images intended for public access.
- **Résumé entries** appear in About, grouped under Experience, Education and Certifications. Add the title, organization, dates and details you want to share. Position controls order within a group. Empty groups stay hidden. There is no PDF download.
- **Skills** are sorted by position, then name. Edit positions directly in the list. Removing all skills hides the section.
- **Projects** appear newest first. Enter space-separated technologies, optional links and an optional image. The migration adds this portfolio as an editable project when the database has no projects.
- **Contact messages** stores submissions for review in the admin. Notifications are optional. The public email link opens the visitor's email app.

## Optional owner notifications

Set the following environment variables on the application server and restart the application. Keep credentials in the hosting provider's secret manager.

| Variable | Purpose |
| --- | --- |
| `CONTACT_NOTIFY_TO` | One private destination address. Leave unset to disable notifications. |
| `DEFAULT_FROM_EMAIL` | Sender address verified by your SMTP provider |
| `SMTP_HOST` | SMTP provider hostname |
| `SMTP_PORT` | Defaults to 587 with STARTTLS. Port 465 uses implicit TLS. |
| `SMTP_USER`, `SMTP_PASSWORD` | Set both for authenticated SMTP. Use an app password where required. |

The server saves each submission before trying to send a notification. The visitor's email is the reply address. If delivery fails, review the message in admin and select **Send missing owner notifications** to retry. The action skips rows already marked as sent. A timestamp means the relay accepted the email and does not guarantee inbox delivery.

## Deploy on Render

The included `render.yaml` uses a paid Starter web service and a 1 GB persistent disk. Review the price in Render before creating resources. No external database is needed for this single-instance configuration.

1. In the [Render dashboard](https://dashboard.render.com/), choose **New → Blueprint** and connect the GitHub repository.
2. Choose the branch containing `render.yaml` (the prepared release is `portfolio-release`). Review the service and disk settings before applying the Blueprint.
3. Render generates the secret key and supplies the public hostname. The app starts with SQLite and uploads under `/var/data`. Use the service URL shown by Render.
4. In the service shell, run `python manage.py createsuperuser` once. Sign in at `/admin/`, verify your public profile and add your own résumé entries. Keep regular backups of the disk.
5. Check the homepage, contact form and admin inbox. Automatic deployments are disabled. Use Manual Deploy to publish later revisions.

Local data, private files and SMTP credentials are excluded from the release. Set the optional mail environment variables in Render if you want notifications.

## Production settings

Set these variables for both the build and the running application. Store secrets in your hosting provider's secret manager.

| Variable | Value |
| --- | --- |
| `DJANGO_DEBUG` | `false` |
| `DJANGO_SECRET_KEY` | A unique, persistent secret generated with Django's `get_random_secret_key()` or equivalent |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated public hostnames without schemes or ports. The service hostname from Render or Railway is allowed automatically. |
| `DJANGO_DATA_DIR` | Existing writable persistent directory, e.g. `/srv/portfolio/data` |
| `DATABASE_URL` | Optional TLS-enabled PostgreSQL connection URL. Omit to use SQLite in the data directory on a single instance. |
| `DJANGO_TRUST_PROXY` | Set to `true` only behind a trusted HTTPS proxy that overwrites `X-Forwarded-Proto` and blocks direct access to Gunicorn. |

Back up existing data before upgrading. Run the build from an activated virtual environment. The build script installs pinned packages, checks Django and collects static files. The single-instance start script applies migrations after the data disk is mounted, then runs Gunicorn. It listens on `127.0.0.1:8000` by default. Set `BIND_ADDRESS=0.0.0.0` on managed hosts that route requests to the provided `PORT`.

```sh
./build.sh
python manage.py check --deploy
./start.sh
```

Create the admin account once with `python manage.py createsuperuser` in the production environment. Back up the database and the media directory together. WhiteNoise serves versioned CSS, JavaScript and bundled assets from `.static-build/`. The older tracked `staticfiles/` tree is unused. Deploy from a clean build directory and purge any previously cached résumé PDFs from your hosting provider. Do not expose the repository root or local archive as a web directory. Edit source assets under `portfolio/static/portfolio/`.

Use a trusted HTTPS proxy in front of Gunicorn. Django serves the current profile and project images under `/media/`. Keep the data directory private. For a self-hosted server running Caddy on the same host, set `DJANGO_TRUST_PROXY=true` and replace the example domain.

```caddyfile
portfolio.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

HTTPS redirection and secure cookies are enabled in production. HSTS starts at 300 seconds. Django's deployment checks warn about HSTS subdomains and preload by default. Only set `DJANGO_HSTS_SUBDOMAINS=true`, `DJANGO_HSTS_PRELOAD=true` and a long `DJANGO_HSTS_SECONDS` after verifying HTTPS for all affected subdomains and reviewing preload requirements.

After deployment, check the HTTP redirect, homepage, admin sign-in, an uploaded image, the About section, absence of the old PDF URLs and a test submission in Contact messages.
