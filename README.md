# Blog API

REST API for a blog platform built with Django, Django REST Framework, Django Unfold, Redis, and Celery.

## Entity-Relationship Diagram (ERD)

![ERD](docs/erd.svg)

## API

### Endpoints

| Method | URL | Access | Descr
iption |
| --- | --- | --- | --- |
| `POST` | `/api/auths/v1/users/register` | Everyone | Create a new user |
| `POST` | `/api/auths/v1/users/login` | Everyone | Authenticate and receive tokens in response headers |
| `POST` | `/api/auths/v1/token/refresh` | Everyone | Exchange refresh token for a new access token |
| `GET` | `/api/auths/v1/users/me` | Authenticated | Get current user profile |
| `PATCH` | `/api/auths/v1/users/me` | Authenticated | Update `first_name` and `last_name` |
| `GET` | `/api/blog/v1/categories` | Everyone | List all categories (A → Z, cached in Redis) |
| `GET` | `/api/blog/v1/tags` | Everyone | List all tags (A → Z, cached in Redis) |
| `GET` | `/api/blog/v1/posts` | Everyone | List published posts (newest first, 10 per page, `?category=<slug>`) |
| `POST` | `/api/blog/v1/posts` | Authenticated | Create a post |
| `GET` | `/api/blog/v1/posts/<id>` | Everyone (draft: author only) | Retrieve a single post |
| `PATCH` | `/api/blog/v1/posts/<id>` | Author | Update a post |
| `DELETE` | `/api/blog/v1/posts/<id>` | Author or staff | Delete a post |
| `GET` | `/api/blog/v1/posts/<id>/comments` | Everyone | List comments of a published post (oldest first) |
| `POST` | `/api/blog/v1/posts/<id>/comments` | Authenticated | Add a comment to a published post |

### Authentication (JWT)

1. Register a user (`POST /api/auths/v1/users/register`) or use a seeded user (password: `password123`).
2. Log in via `POST /api/auths/v1/users/login` with JSON body `{"email": "...", "password": "..."}`.
3. Copy the tokens from the response **headers**:
   - `X-Access-Token` (valid for 15 minutes)
   - `X-Refresh-Token` (valid for 1 day)
4. Send the access token in every protected request header:

```http
Authorization: Bearer <access token>
```

5. When the access token expires (`401`), send `{"refresh": "<refresh token>"}` to `POST /api/auths/v1/token/refresh` and read the new access token from the `X-Access-Token` response header.

Postman collection: `docs/blog-api.postman_collection.json`.

## Redis and Celery

Redis is used both as the Django cache backend (for categories and tags, 10-minute TTL) and as the Celery message broker (for comment email notifications).

### 1. Configure Redis URL

Add to `settings/.env`:

```env
BLOG_REDIS_URL=redis://localhost:6379/0
```

### 2. Start Redis

**macOS:**
```bash
redis-server --daemonize yes
redis-cli ping
```

**Docker:**
```bash
docker run -d --name blog-redis -p 6379:6379 redis:7
docker exec -it blog-redis redis-cli ping
```

Both should reply `PONG`.

### 3. Run the App and Celery Worker

```bash
python manage.py migrate
python manage.py seed
python manage.py runserver
```

In a second terminal, start the Celery worker:

```bash
celery -A settings worker --loglevel=info
```

*(On Windows, add `--pool=solo`.)*

When someone comments on another user's published post, the worker prints the notification email to the Celery terminal (console email backend).

## Database Seeding

Populate the database with fake data:

```bash
python manage.py seed
```

Arguments:
- `--users` (default: `20`) — number of users to create
- `--posts` (default: `100`) — number of posts to create
- `--comments` (default: `500`) — number of comments to create
- `--clear` — delete existing data before seeding (keeps superusers)

Example:
```bash
python manage.py seed --users 50 --posts 300 --comments 1500 --clear
```

## Queries

Run the ORM queries command:

```bash
# Run all read queries (1–39 and 45–50)
python manage.py queries

# Run a single query by number (works for mutating queries 40–44 too)
python manage.py queries --number 31

# Print the executed SQL along with the result
python manage.py queries --number 6 --sql
```

Example output:
```text
$ python manage.py queries --number 31
#31 categories_with_post_count — 1 SQL query
  Python {'post_count': 16}
  Databases {'post_count': 13}
  Frontend {'post_count': 13}
  DevOps {'post_count': 12}
  Django {'post_count': 11}
  (8 rows)

$ python manage.py queries --number 6 --sql
#6 has_drafts — 1 SQL query
SELECT 1 AS "a" FROM "blog_post" WHERE "blog_post"."status" = 'draft' LIMIT 1
  True
```

## Admin Panel Screenshots

### Dashboard
![Dashboard](docs/screenshots/dashboard.png)

### Post List with Filters
![Post List](docs/screenshots/post_list.png)

### Post Edit Page
![Post Edit](docs/screenshots/post_edit.png)

### User List
![User List](docs/screenshots/user_list.png)