from datetime import timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import connection
from django.db.models import Model, QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from django.utils.text import slugify

from apps.blog.constants import CATEGORIES, PREVIEW_ROWS_LIMIT, TAGS
from apps.blog.models import Post
from apps.blog.queries import QUERIES

User = get_user_model()

MUTATING_QUERIES = range(40, 45)
SAMPLE_PAGE = 1
SAMPLE_DAYS = 30
SAMPLE_MIN_POSTS = 5
SAMPLE_EMAIL_DOMAIN = 'example.com'
SAMPLE_NEW_TAG_NAME = 'Django ORM'


def build_query_arguments() -> dict[int, dict[str, Any]]:
    """Build sample arguments for queries that require parameters."""
    now = timezone.now()
    sample_post = Post.objects.filter(status=Post.Status.PUBLISHED).select_related('author').first()
    sample_post_slug = sample_post.slug if sample_post else 'sample-post'
    sample_word = sample_post.title.split()[0] if sample_post and sample_post.title else 'the'
    sample_email = sample_post.author.email if sample_post else 'user@example.com'
    sample_user = sample_post.author if sample_post else User.objects.first()
    sample_name = sample_user.first_name if sample_user else 'a'

    cat_slugs = [slugify(name) for name in CATEGORIES]
    tag_slugs = [slugify(name) for name in TAGS]

    return {
        4: {'slug': sample_post_slug},
        7: {'page': SAMPLE_PAGE},
        8: {'word': sample_word},
        9: {'domain': SAMPLE_EMAIL_DOMAIN},
        11: {'slugs': cat_slugs[:2]},
        12: {'year': now.year, 'month': now.month},
        13: {'days': SAMPLE_DAYS},
        14: {
            'start': (now - timedelta(days=SAMPLE_DAYS)).date(),
            'end': now.date(),
        },
        15: {'email': sample_email},
        16: {'tag_slug': tag_slugs[0]},
        17: {'category_slug': cat_slugs[0]},
        21: {'first_slug': tag_slugs[0], 'second_slug': tag_slugs[1]},
        22: {'text': sample_word},
        34: {'min_posts': SAMPLE_MIN_POSTS},
        37: {'text': sample_name},
        40: {'name': SAMPLE_NEW_TAG_NAME},
        41: {'days': SAMPLE_DAYS},
        42: {'category_slug': cat_slugs[0], 'tag_slug': tag_slugs[0]},
        43: {'source_slug': cat_slugs[-1], 'target_slug': cat_slugs[0]},
    }


class Command(BaseCommand):
    help = 'Run ORM queries and display results with SQL query counts.'

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument('--number', type=int, help='Run a specific query by number.')
        parser.add_argument('--sql', action='store_true', help='Print executed SQL queries.')

    def handle(self, *args: Any, **options: Any) -> None:
        number: int | None = options['number']
        show_sql: bool = options['sql']

        if number is not None:
            if number not in QUERIES:
                raise CommandError(f'Query #{number} does not exist. Choose between 1 and {len(QUERIES)}.')
            numbers_to_run = [number]
        else:
            numbers_to_run = [num for num in QUERIES if num not in MUTATING_QUERIES]

        query_args = build_query_arguments()

        for idx, num in enumerate(numbers_to_run):
            if idx > 0:
                self.stdout.write('')
            self._run_single_query(num, query_args.get(num, {}), show_sql)

    def _run_single_query(
        self,
        number: int,
        arguments: dict[str, Any],
        show_sql: bool,
    ) -> None:
        func = QUERIES[number]
        annotation_keys: list[str] = []
        is_sequence = False
        rows: list[Any] = []

        with CaptureQueriesContext(connection) as context:
            result = func(**arguments)
            if isinstance(result, QuerySet):
                annotation_keys = list(result.query.annotations.keys())
                rows = list(result)
                is_sequence = True
            elif isinstance(result, list):
                rows = result
                is_sequence = True

        sql_count = len(context.captured_queries)
        query_word = 'query' if sql_count == 1 else 'queries'
        self.stdout.write(
            self.style.MIGRATE_HEADING(
                f'#{number} {func.__name__} — {sql_count} SQL {query_word}'
            )
        )

        if show_sql:
            for captured in context.captured_queries:
                self.stdout.write(self.style.WARNING(captured['sql']))

        if is_sequence:
            for item in rows[:PREVIEW_ROWS_LIMIT]:
                if isinstance(item, Model) and annotation_keys:
                    extra = {key: getattr(item, key, None) for key in annotation_keys}
                    self.stdout.write(f'  {item} {extra}')
                else:
                    self.stdout.write(f'  {item}')
            self.stdout.write(f'  ({len(rows)} rows)')
        else:
            self.stdout.write(f'  {result}')