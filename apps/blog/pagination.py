from rest_framework.pagination import PageNumberPagination

from apps.blog.constants import POSTS_PER_PAGE


class PostPagination(PageNumberPagination):
    page_size = POSTS_PER_PAGE