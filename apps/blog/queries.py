from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.db.models import (
    Avg,
    Case,
    Count,
    Exists,
    F,
    Max,
    Min,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce, Concat, TruncMonth
from django.utils import timezone
from django.utils.text import slugify

from apps.auths.models import User as UserType
from apps.blog.constants import (
    AVG_COMMENTS_PRECISION,
    EDIT_THRESHOLD_HOURS,
    FEED_POSTS_LIMIT,
    HOT_COMMENTS_MIN,
    NEWEST_POSTS_LIMIT,
    NEWEST_WITH_TAGS_LIMIT,
    NORMAL_COMMENTS_MIN,
    POSTS_PER_PAGE,
    TOP_AUTHORS_COUNT,
    UNCATEGORIZED_NAME,
)
from apps.blog.models import Category, Comment, Post, Tag

User = get_user_model()


# Level 1 — First Queries


def categories_by_name() -> QuerySet[Category]:
    """Return all categories sorted by name A to Z."""
    return Category.objects.order_by('name')


def published_posts() -> QuerySet[Post]:
    """Return published posts sorted newest first."""
    return Post.objects.filter(status=Post.Status.PUBLISHED).order_by('-created_at')


def newest_published_posts() -> QuerySet[Post]:
    """Return the 5 newest published posts."""
    return published_posts()[:NEWEST_POSTS_LIMIT]


def post_by_slug(slug: str) -> Post | None:
    """Return the post with the given slug, or None if not found."""
    return Post.objects.filter(slug=slug).first()


def active_users_count() -> int:
    """Return the number of active non-staff users."""
    return User.objects.filter(is_active=True, is_staff=False).count()


def has_drafts() -> bool:
    """Return True if there is at least one draft post."""
    return Post.objects.filter(status=Post.Status.DRAFT).exists()


def published_posts_page(page: int) -> QuerySet[Post]:
    """Return one page of published posts (10 per page), newest first."""
    offset = (page - 1) * POSTS_PER_PAGE
    return published_posts()[offset : offset + POSTS_PER_PAGE]


# Level 2 — Field Lookups


def posts_with_word_in_title(word: str) -> QuerySet[Post]:
    """Return posts whose title contains word (case-insensitive)."""
    return Post.objects.filter(title__icontains=word)


def users_with_email_domain(domain: str) -> QuerySet[UserType]:
    """Return users whose email ends with @domain (case-insensitive)."""
    return User.objects.filter(email__iendswith=f'@{domain}')


def posts_without_category() -> QuerySet[Post]:
    """Return posts that have no category."""
    return Post.objects.filter(category__isnull=True)


def categories_by_slugs(slugs: list[str]) -> QuerySet[Category]:
    """Return categories whose slug is in the given list."""
    return Category.objects.filter(slug__in=slugs)


def posts_in_month(year: int, month: int) -> QuerySet[Post]:
    """Return posts created in the specified year and month."""
    return Post.objects.filter(created_at__year=year, created_at__month=month)


def posts_last_days(days: int) -> QuerySet[Post]:
    """Return posts created in the last N days."""
    since = timezone.now() - timedelta(days=days)
    return Post.objects.filter(created_at__gte=since)


def posts_between(start: date, end: date) -> QuerySet[Post]:
    """Return posts created between start and end dates inclusive."""
    return Post.objects.filter(created_at__date__range=(start, end))


# Level 3 — Queries Across Relations


def author_published_posts(email: str) -> QuerySet[Post]:
    """Return published posts of the author with the given email."""
    return Post.objects.filter(
        status=Post.Status.PUBLISHED,
        author__email__iexact=email,
    )


def posts_with_tag(tag_slug: str) -> QuerySet[Post]:
    """Return posts that have the tag with the given slug."""
    return Post.objects.filter(tags__slug=tag_slug)


def comments_in_category(category_slug: str) -> QuerySet[Comment]:
    """Return comments on posts in the category with the given slug."""
    return Comment.objects.filter(post__category__slug=category_slug)


def users_with_published_posts() -> QuerySet[UserType]:
    """Return distinct users who have at least one published post."""
    return User.objects.filter(posts__status=Post.Status.PUBLISHED).distinct()


def posts_without_tags() -> QuerySet[Post]:
    """Return posts that have no tags."""
    return Post.objects.filter(tags__isnull=True)


def users_without_comments() -> QuerySet[UserType]:
    """Return users who have never written a comment."""
    return User.objects.filter(comments__isnull=True)


def posts_with_both_tags(first_slug: str, second_slug: str) -> QuerySet[Post]:
    """Return posts that have both specified tags."""
    return Post.objects.filter(tags__slug=first_slug).filter(tags__slug=second_slug)


# Level 4 — Q and F


def search_posts(text: str) -> QuerySet[Post]:
    """Return posts containing text in the title or body (case-insensitive)."""
    return Post.objects.filter(Q(title__icontains=text) | Q(body__icontains=text))


def published_posts_missing_info() -> QuerySet[Post]:
    """Return distinct published posts that have no category or no tags."""
    return (
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .filter(Q(category__isnull=True) | Q(tags__isnull=True))
        .distinct()
    )


def edited_posts() -> QuerySet[Post]:
    """Return posts edited more than 1 hour after creation."""
    return Post.objects.filter(
        updated_at__gt=F('created_at') + timedelta(hours=EDIT_THRESHOLD_HOURS),
    )


def comments_by_post_author() -> QuerySet[Comment]:
    """Return comments written by the author of the post under their own post."""
    return Comment.objects.filter(author=F('post__author'))


def comments_before_post() -> QuerySet[Comment]:
    """Return comments created before their post."""
    return Comment.objects.filter(created_at__lt=F('post__created_at'))


# Level 5 — values and values_list


def published_authors_emails() -> list[str]:
    """Return unique sorted emails of authors who have published posts."""
    return list(
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .order_by('author__email')
        .values_list('author__email', flat=True)
        .distinct()
    )


def published_posts_overview() -> list[dict[str, Any]]:
    """Return dicts with title, author_email, and category_name for published posts."""
    return list(
        Post.objects.filter(status=Post.Status.PUBLISHED).values(
            'title',
            author_email=F('author__email'),
            category_name=Coalesce('category__name', Value(UNCATEGORIZED_NAME)),
        )
    )


# Level 6 — aggregate


def posts_stats() -> dict[str, Any]:
    """Return post counts and date bounds in a single query."""
    return Post.objects.aggregate(
        total=Count('id'),
        published=Count('id', filter=Q(status=Post.Status.PUBLISHED)),
        drafts=Count('id', filter=Q(status=Post.Status.DRAFT)),
        first_post_at=Min('created_at'),
        last_post_at=Max('created_at'),
    )


def average_comments_per_post() -> float:
    """Return the average number of comments on a published post, rounded to 2 decimals."""
    result = (
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .annotate(comment_count=Count('comments'))
        .aggregate(avg_comments=Avg('comment_count', default=0.0))
    )
    return round(float(result['avg_comments']), AVG_COMMENTS_PRECISION)


# Level 7 — annotate


def categories_with_post_count() -> QuerySet[Category]:
    """Return categories annotated with post_count, sorted by most posts then name."""
    return Category.objects.annotate(post_count=Count('posts')).order_by(
        '-post_count',
        'name',
    )


def categories_with_published_count() -> QuerySet[Category]:
    """Return categories annotated with published_count (including 0)."""
    return Category.objects.annotate(
        published_count=Count(
            'posts',
            filter=Q(posts__status=Post.Status.PUBLISHED),
        ),
    )


def top_authors() -> QuerySet[UserType]:
    """Return the top 5 users by number of published posts."""
    return User.objects.annotate(
        published_count=Count(
            'posts',
            filter=Q(posts__status=Post.Status.PUBLISHED),
        ),
    ).order_by('-published_count')[:TOP_AUTHORS_COUNT]


def popular_tags(min_posts: int) -> QuerySet[Tag]:
    """Return tags used in at least min_posts posts, annotated with post_count."""
    return Tag.objects.annotate(post_count=Count('posts')).filter(
        post_count__gte=min_posts,
    )


def posts_per_status() -> list[dict[str, Any]]:
    """Return the number of posts for each status."""
    return list(
        Post.objects.values('status').annotate(count=Count('id')).order_by('status')
    )


def users_activity() -> QuerySet[UserType]:
    """Return every user annotated with post_count and comment_count."""
    return User.objects.annotate(
        post_count=Count('posts', distinct=True),
        comment_count=Count('comments', distinct=True),
    )


# Level 8 — Database Functions and Conditions


def search_users_by_full_name(text: str) -> QuerySet[UserType]:
    """Return users whose full name ('First Last') contains text."""
    return User.objects.annotate(
        full_name=Concat('first_name', Value(' '), 'last_name'),
    ).filter(full_name__icontains=text)


def published_posts_per_month() -> list[dict[str, Any]]:
    """Return the number of published posts in each month, oldest month first."""
    return list(
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )


def posts_with_popularity() -> QuerySet[Post]:
    """Return every post annotated with comment_count and popularity tier."""
    return Post.objects.annotate(
        comment_count=Count('comments'),
        popularity=Case(
            When(comment_count__gte=HOT_COMMENTS_MIN, then=Value('hot')),
            When(comment_count__gte=NORMAL_COMMENTS_MIN, then=Value('normal')),
            default=Value('quiet'),
        ),
    )


# Level 9 — Changing Data


def get_or_create_tag(name: str) -> tuple[Tag, bool]:
    """Return the tag with this name, creating it with a slug if needed."""
    return Tag.objects.get_or_create(
        slug=slugify(name),
        defaults={'name': name},
    )


def publish_old_drafts(days: int) -> int:
    """Publish all drafts older than days days and return how many changed."""
    now = timezone.now()
    cutoff = now - timedelta(days=days)
    return Post.objects.filter(
        status=Post.Status.DRAFT,
        created_at__lt=cutoff,
    ).update(
        status=Post.Status.PUBLISHED,
        updated_at=now,
    )


def tag_category_posts(category_slug: str, tag_slug: str) -> int:
    """Add the tag to every post of the category and return the post count."""
    tag = Tag.objects.get(slug=tag_slug)
    posts = list(Post.objects.filter(category__slug=category_slug))
    tag.posts.add(*posts)
    return len(posts)


def merge_categories(source_slug: str, target_slug: str) -> int:
    """Move all posts from source category to target category and delete source."""
    target = Category.objects.get(slug=target_slug)
    moved_count = Post.objects.filter(category__slug=source_slug).update(
        category=target,
    )
    Category.objects.filter(slug=source_slug).delete()
    return moved_count


def delete_inactive_users_comments() -> int:
    """Delete all comments written by inactive users and return deleted count."""
    deleted_count, _ = Comment.objects.filter(author__is_active=False).delete()
    return deleted_count


# Level 10 — select_related and prefetch_related


def published_feed() -> list[str]:
    """Return the 50 newest published posts formatted as feed lines in 1 query."""
    posts = (
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .select_related('author', 'category')
        .order_by('-created_at')[:FEED_POSTS_LIMIT]
    )
    return [
        f'{post.title} | {post.author.email} | '
        f'{post.category.name if post.category else UNCATEGORIZED_NAME}'
        for post in posts
    ]


def newest_posts_with_tags() -> list[str]:
    """Return the 20 newest posts formatted with their tags in at most 2 queries."""
    posts = Post.objects.prefetch_related('tags').order_by('-created_at')[
        :NEWEST_WITH_TAGS_LIMIT
    ]
    return [
        f'{post.title}: {", ".join(tag.name for tag in post.tags.all())}'
        for post in posts
    ]


def categories_with_published_posts() -> dict[str, list[str]]:
    """Return a mapping of category name to published post titles (newest first)."""
    published_prefetch = Prefetch(
        'posts',
        queryset=Post.objects.filter(status=Post.Status.PUBLISHED).order_by(
            '-created_at'
        ),
        to_attr='published_posts',
    )
    categories = Category.objects.prefetch_related(published_prefetch)
    return {
        category.name: [post.title for post in category.published_posts]  # type: ignore[attr-defined]
        for category in categories
    }


# Level 11 — Subquery and Exists


def posts_with_last_comment() -> QuerySet[Post]:
    """Return published posts annotated with the body of their newest comment."""
    latest_comment_body = (
        Comment.objects.filter(post=OuterRef('pk'))
        .order_by('-created_at')
        .values('body')[:1]
    )
    return Post.objects.filter(status=Post.Status.PUBLISHED).annotate(
        last_comment=Subquery(latest_comment_body),
    )


def posts_with_staff_comments() -> QuerySet[Post]:
    """Return posts that have at least one comment from a staff user."""
    staff_comments = Comment.objects.filter(
        post=OuterRef('pk'),
        author__is_staff=True,
    )
    return Post.objects.filter(Exists(staff_comments))


def users_with_draft_as_latest_post() -> QuerySet[UserType]:
    """Return users whose newest post is a draft, annotated with latest_post_status."""
    latest_status = (
        Post.objects.filter(author=OuterRef('pk'))
        .order_by('-created_at')
        .values('status')[:1]
    )
    return User.objects.annotate(
        latest_post_status=Subquery(latest_status),
    ).filter(latest_post_status=Post.Status.DRAFT)


QUERIES: dict[int, Callable[..., Any]] = {
    1: categories_by_name,
    2: published_posts,
    3: newest_published_posts,
    4: post_by_slug,
    5: active_users_count,
    6: has_drafts,
    7: published_posts_page,
    8: posts_with_word_in_title,
    9: users_with_email_domain,
    10: posts_without_category,
    11: categories_by_slugs,
    12: posts_in_month,
    13: posts_last_days,
    14: posts_between,
    15: author_published_posts,
    16: posts_with_tag,
    17: comments_in_category,
    18: users_with_published_posts,
    19: posts_without_tags,
    20: users_without_comments,
    21: posts_with_both_tags,
    22: search_posts,
    23: published_posts_missing_info,
    24: edited_posts,
    25: comments_by_post_author,
    26: comments_before_post,
    27: published_authors_emails,
    28: published_posts_overview,
    29: posts_stats,
    30: average_comments_per_post,
    31: categories_with_post_count,
    32: categories_with_published_count,
    33: top_authors,
    34: popular_tags,
    35: posts_per_status,
    36: users_activity,
    37: search_users_by_full_name,
    38: published_posts_per_month,
    39: posts_with_popularity,
    40: get_or_create_tag,
    41: publish_old_drafts,
    42: tag_category_posts,
    43: merge_categories,
    44: delete_inactive_users_comments,
    45: published_feed,
    46: newest_posts_with_tags,
    47: categories_with_published_posts,
    48: posts_with_last_comment,
    49: posts_with_staff_comments,
    50: users_with_draft_as_latest_post,
}