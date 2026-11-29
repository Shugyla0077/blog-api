from typing import Any

from django.contrib.auth import get_user_model
from django.utils.text import slugify
from rest_framework import serializers

from apps.auths.models import User as UserModel
from apps.blog.models import Category, Comment, Post, Tag

User = get_user_model()


def generate_unique_slug(title: str) -> str:
    max_length: int = Post._meta.get_field('slug').max_length
    base_slug = slugify(title)[:max_length] or 'post'
    slug = base_slug
    counter = 2
    while Post.objects.filter(slug=slug).exists():
        suffix = f'-{counter}'
        slug = f'{base_slug[: max_length - len(suffix)]}{suffix}'
        counter += 1
    return slug


class AuthorSerializer(serializers.ModelSerializer[UserModel]):
    class Meta:
        model = User
        fields = ('id', 'first_name', 'last_name')


class CategorySerializer(serializers.ModelSerializer[Category]):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class TagSerializer(serializers.ModelSerializer[Tag]):
    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class PostListSerializer(serializers.ModelSerializer[Post]):
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = (
            'id',
            'title',
            'slug',
            'author',
            'category',
            'tags',
            'comments_count',
            'created_at',
        )


class PostDetailSerializer(PostListSerializer):
    class Meta(PostListSerializer.Meta):
        fields = (
            *PostListSerializer.Meta.fields,
            'body',
            'updated_at',
        )


class PostWriteSerializer(serializers.ModelSerializer[Post]):
    class Meta:
        model = Post
        fields = ('title', 'body', 'category', 'tags', 'status')

    def create(self, validated_data: dict[str, Any]) -> Post:
        tags = validated_data.pop('tags', [])
        validated_data['slug'] = generate_unique_slug(validated_data['title'])
        post = Post.objects.create(**validated_data)
        if tags:
            post.tags.set(tags)
        return post


class CommentSerializer(serializers.ModelSerializer[Comment]):
    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'author', 'body', 'created_at')


class CommentWriteSerializer(serializers.ModelSerializer[Comment]):
    class Meta:
        model = Comment
        fields = ('body',)