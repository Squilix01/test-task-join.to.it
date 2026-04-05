from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import UntypedToken


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "password"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class AuthenticatedUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]


class CustomTokenRefreshSerializer(TokenRefreshSerializer):
    default_error_messages = {
        "wrong_token_type": (
            "Expected REFRESH token in this field. "
            "You sent ACCESS token. "
            "Use refresh from /api/auth/token/, and use access only in "
            "Authorization: Bearer <access_token>."
        )
    }

    def validate(self, attrs):
        try:
            return super().validate(attrs)
        except TokenError:
            token_value = attrs.get("refresh")

            if token_value:
                try:
                    token_type = UntypedToken(token_value).payload.get("token_type")
                except Exception:
                    token_type = None
                if token_type == "access":
                    raise serializers.ValidationError(
                        {"detail": self.error_messages["wrong_token_type"]}
                    )

            raise
