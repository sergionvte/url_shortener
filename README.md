# URL Shortener

A URL shortener built with Django. It creates short links, redirects them to the original URL, and tracks how many times each link is clicked.

## Features

- Create short links from a URL and a descriptive alias (up to 30 characters).
- Redirect from the short code to the original URL.
- Click counter and last access date for each link.
- List of all created links.
- Rate limiting on link creation to prevent abuse.

## Tech Stack

- Python 3.10+
- Django 5.2
- django-ratelimit
- SQLite (development)
- uv for dependency management

## Installation

Requirements: Python 3.10 or later and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/sergionvte/url_shortener.git
cd url_shortener
uv sync
```

Generate a secret key:

```bash
uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Create a `.env` file in the project root and paste the key as `SECRET_KEY`:

```dotenv
SECRET_KEY=your-generated-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
SITE_URL=http://127.0.0.1:8000
```

Apply the migrations and start the server:

```bash
uv run --env-file .env python manage.py migrate
uv run --env-file .env python manage.py runserver
```

The application is available at `http://127.0.0.1:8000/`.

## Environment Variables

| Variable        | Description                            | Example               |
| --------------- | -------------------------------------- | --------------------- |
| `SECRET_KEY`    | Django secret key. Required.           | `random-string`       |
| `DEBUG`         | Enables debug mode when set to `True`. | `True`                |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hosts. | `127.0.0.1,localhost` |
| `SITE_URL`      | Base URL used to build the short links. | `http://127.0.0.1:8000` |
| `KEEP_ALIVE_URL` | Public URL to ping. Empty = `RENDER_EXTERNAL_URL`; neither = off. | `https://short.example.com` |
| `KEEP_ALIVE_INTERVAL` | Seconds between pings (max 840). `0` turns it off. Default `600`. | `600` |

## Routes

| Route        | Description                                          |
| ------------ | ---------------------------------------------------- |
| `/`          | Lists all links with their short URL and clicks.     |
| `/health/live` | Health check; also the keep-alive target. Returns `ok`. |
| `/new-link/` | Form to create a new link.                           |
| `/<code>`    | Redirects to the original URL and records the click. |
| `/admin/`    | Django admin panel.                                  |

## Technical Decisions

**Code generation.** Each link gets a 7-character alphanumeric code generated with the `secrets` module, which gives roughly 3.5 trillion possible combinations. The field is unique in the database, so any collision is caught on save.

**Atomic click counting.** The counter is incremented with an `F("clicks") + 1` expression inside an `update()` call. The addition runs in the database in a single query, so two simultaneous visits never overwrite each other.

**Temporary redirect (302).** Links use a 302 redirect instead of a permanent 301. Browsers cache 301 redirects and stop contacting the server, which would prevent later clicks from being recorded.

**Rate limiting.** Link creation is limited to 10 requests per minute per IP address. Redirects are not limited, so legitimate users who share an IP address are not affected. In production, the counters should be stored in a shared cache (such as Redis) so the limit applies across all worker processes.

**Keep-alive on Render's free plan.** Render puts free web services to sleep after 15 minutes without incoming traffic, and the next visit waits for a cold start. `gunicorn.conf.py` starts one background thread in the gunicorn master that requests `/health/live` through the public URL (`RENDER_EXTERNAL_URL`, set by Render) every 10 minutes. It has to be the public URL: a request to localhost does not pass through Render's proxy and does not count as traffic. Locally and in tests there is no public URL, so it stays off.

**Environment-based configuration.** The secret key, debug mode, and allowed hosts are read from environment variables, so no secrets are stored in the repository.

## Project Structure

```
config/        Django project configuration (settings, urls, wsgi)
shortener/     Main application: models, views, forms, and routes
templates/     HTML templates
static/        Stylesheets
```
