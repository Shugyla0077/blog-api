# Blog API

REST API for a blog platform built with Django, Django REST Framework, and Django Unfold.

## Entity-Relationship Diagram (ERD)

![ERD](docs/erd.svg)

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