from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.blog.views import CategoryViewSet, PostViewSet, TagViewSet

router = SimpleRouter(trailing_slash=False)
router.register('categories', CategoryViewSet, basename='categories')
router.register('tags', TagViewSet, basename='tags')
router.register('posts', PostViewSet, basename='posts')

urlpatterns = [
    path('', include(router.urls)),
]