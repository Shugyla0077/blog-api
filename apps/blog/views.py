from typing import Any

from django.core.cache import cache
from django.db.models import Count, Q, QuerySet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from apps.blog.constants import (
    CACHE_TIMEOUT_SECONDS,
    CATEGORIES_CACHE_KEY,
    TAGS_CACHE_KEY,
)
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.pagination import PostPagination
from apps.blog.permissions import IsPostAuthorOrStaffToDelete
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    CommentWriteSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email
from apps.mixins import ViewSetHelperMixin


class CategoryViewSet(ViewSet):
    permission_classes = (AllowAny,)

    def list(self, request: Request) -> Response:
        data = cache.get(CATEGORIES_CACHE_KEY)
        if data is None:
            categories = Category.objects.all().order_by('name')
            data = CategorySerializer(categories, many=True).data
            cache.set(CATEGORIES_CACHE_KEY, data, timeout=CACHE_TIMEOUT_SECONDS)
        return Response(data, status=status.HTTP_200_OK)


class TagViewSet(ViewSet):
    permission_classes = (AllowAny,)

    def list(self, request: Request) -> Response:
        data = cache.get(TAGS_CACHE_KEY)
        if data is None:
            tags = Tag.objects.all().order_by('name')
            data = TagSerializer(tags, many=True).data
            cache.set(TAGS_CACHE_KEY, data, timeout=CACHE_TIMEOUT_SECONDS)
        return Response(data, status=status.HTTP_200_OK)


class PostViewSet(ViewSetHelperMixin, ViewSet):
    def get_permissions(self) -> list[BasePermission]:
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        if self.action == 'comments':
            if self.request.method == 'GET':
                return [AllowAny()]
            return [IsAuthenticated()]
        if self.action in ('partial_update', 'destroy'):
            return [IsAuthenticated(), IsPostAuthorOrStaffToDelete()]
        return [IsAuthenticated()]

    def _get_base_queryset(self) -> QuerySet[Post]:
        return (
            Post.objects.select_related('author', 'category')
            .prefetch_related('tags')
            .annotate(comments_count=Count('comments'))
        )

    def _get_visible_queryset(self, request: Request) -> QuerySet[Post]:
        queryset = self._get_base_queryset()
        if request.user.is_authenticated:
            return queryset.filter(
                Q(status=Post.Status.PUBLISHED) | Q(author=request.user),
            )
        return queryset.filter(status=Post.Status.PUBLISHED)

    def list(self, request: Request) -> Response:
        queryset = (
            self._get_base_queryset()
            .filter(status=Post.Status.PUBLISHED)
            .order_by('-created_at', '-id')
        )
        category_slug = request.query_params.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        paginator = PostPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = PostListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def create(self, request: Request) -> Response:
        serializer = self.get_validated_serializer(PostWriteSerializer, data=request.data)
        post = serializer.save(author=request.user)
        post = self._get_base_queryset().get(pk=post.pk)
        return Response(
            PostDetailSerializer(post).data,
            status=status.HTTP_201_CREATED,
        )

    def retrieve(self, request: Request, pk: Any = None) -> Response:
        post = self.get_object_or_404(self._get_visible_queryset(request), pk=pk)
        return Response(PostDetailSerializer(post).data, status=status.HTTP_200_OK)

    def partial_update(self, request: Request, pk: Any = None) -> Response:
        post = self.get_object_or_404(self._get_visible_queryset(request), pk=pk)
        self.check_object_permissions(request, post)
        serializer = self.get_validated_serializer(
            PostWriteSerializer,
            data=request.data,
            instance=post,
            partial=True,
        )
        post = serializer.save()
        post = self._get_base_queryset().get(pk=post.pk)
        return Response(PostDetailSerializer(post).data, status=status.HTTP_200_OK)

    def destroy(self, request: Request, pk: Any = None) -> Response:
        post = self.get_object_or_404(self._get_visible_queryset(request), pk=pk)
        self.check_object_permissions(request, post)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get', 'post'], url_path='comments')
    def comments(self, request: Request, pk: Any = None) -> Response:
        post = self.get_object_or_404(
            Post.objects.filter(status=Post.Status.PUBLISHED),
            pk=pk,
        )
        if request.method == 'GET':
            comments = (
                Comment.objects.filter(post=post)
                .select_related('author')
                .order_by('created_at', 'id')
            )
            return Response(
                CommentSerializer(comments, many=True).data,
                status=status.HTTP_200_OK,
            )

        serializer = self.get_validated_serializer(
            CommentWriteSerializer,
            data=request.data,
        )
        comment = serializer.save(post=post, author=request.user)
        if comment.author_id != post.author_id:
            send_new_comment_email.delay(comment.id)
        return Response(
            CommentSerializer(comment).data,
            status=status.HTTP_201_CREATED,
        )