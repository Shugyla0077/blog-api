from typing import Any

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.auths.constants import ACCESS_TOKEN_HEADER, REFRESH_TOKEN_HEADER
from apps.auths.serializers import (
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)
from apps.mixins import ViewSetHelperMixin


class UserViewSet(ViewSetHelperMixin, ViewSet):
    @action(
        detail=False,
        methods=['post'],
        url_path='register',
        permission_classes=[AllowAny],
    )
    def register(self, request: Request) -> Response:
        serializer = self.get_validated_serializer(RegisterSerializer, data=request.data)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=False,
        methods=['post'],
        url_path='login',
        permission_classes=[AllowAny],
    )
    def login(self, request: Request) -> Response:
        serializer = self.get_validated_serializer(LoginSerializer, data=request.data)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        headers = {
            ACCESS_TOKEN_HEADER: str(refresh.access_token),
            REFRESH_TOKEN_HEADER: str(refresh),
        }
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_200_OK,
            headers=headers,
        )

    @action(
        detail=False,
        methods=['get', 'patch'],
        url_path='me',
        permission_classes=[IsAuthenticated],
    )
    def me(self, request: Request) -> Response:
        if request.method == 'GET':
            return Response(
                UserSerializer(request.user).data,
                status=status.HTTP_200_OK,
            )
        serializer = self.get_validated_serializer(
            UserSerializer,
            data=request.data,
            instance=request.user,
            partial=True,
        )
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_200_OK,
        )


class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = (AllowAny,)

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        response = super().post(request, *args, **kwargs)
        access_token = response.data.pop('access', None)
        if access_token is not None:
            response[ACCESS_TOKEN_HEADER] = access_token
        return response