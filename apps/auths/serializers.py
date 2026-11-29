from typing import Any, ClassVar

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.auths.models import User as UserModel

User = get_user_model()


class UserSerializer(serializers.ModelSerializer[UserModel]):
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name')
        read_only_fields = ('id', 'email')


class RegisterSerializer(serializers.ModelSerializer[UserModel]):
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'password')
        read_only_fields = ('id',)
        extra_kwargs: ClassVar[dict[str, Any]] = {
            'email': {'validators': []},
            'password': {'write_only': True},
        }

    def validate_email(self, value: str) -> str:
        email = value.strip().lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return email

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data: dict[str, Any]) -> UserModel:
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer[dict[str, Any]]):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        email = attrs['email'].strip().lower()
        password = attrs['password']
        user = User.objects.filter(email=email).first()
        if user is None or not user.is_active or not user.check_password(password):
            raise serializers.ValidationError('Invalid email or password.')
        attrs['user'] = user
        return attrs