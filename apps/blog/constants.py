MAX_CATEGORY_NAME_LENGTH: int = 100
MAX_TAG_NAME_LENGTH: int = 50
MAX_POST_TITLE_LENGTH: int = 200
MAX_POST_STATUS_LENGTH: int = 20

DEFAULT_USERS = 20
DEFAULT_POSTS = 100
DEFAULT_COMMENTS = 500
SEED_PASSWORD = 'password123'

SEED_DAYS_BACK = 365
EDITED_POSTS_RATIO = 0.3
MIN_EDIT_DAYS = 1
MAX_EDIT_DAYS = 30
SECONDS_IN_DAY = 86400

SHORT_BODY_LEN = 50
COMMENTS_PER_PAGE = 10
TOP_AUTHORS_COUNT = 5

NEWEST_POSTS_LIMIT = 5
POSTS_PER_PAGE = 10
EDIT_THRESHOLD_HOURS = 1
UNCATEGORIZED_NAME = 'Uncategorized'
AVG_COMMENTS_PRECISION = 2
HOT_COMMENTS_MIN = 10
NORMAL_COMMENTS_MIN = 3
FEED_POSTS_LIMIT = 50
NEWEST_WITH_TAGS_LIMIT = 20
PREVIEW_ROWS_LIMIT = 5
CACHE_TIMEOUT_SECONDS: int = 60 * 10
CATEGORIES_CACHE_KEY: str = 'categories'
TAGS_CACHE_KEY: str = 'tags'


CATEGORIES = (
    'Python', 'Django', 'DevOps', 'Databases',
    'Frontend', 'Security', 'Testing', 'Architecture',
)
TAGS = (
    'api', 'rest', 'postgres', 'docker', 'linux', 'jwt', 'orm', 'celery',
    'redis', 'pytest', 'git', 'nginx', 'async', 'react', 'clean-code',
    'cloud', 'ci-cd', 'graphql', 'caching', 'deploy',
)