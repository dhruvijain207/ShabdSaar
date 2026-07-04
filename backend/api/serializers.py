from rest_framework import serializers
from django.contrib.auth.models import User

class ImageUploadSerializer(serializers.Serializer):
    image = serializers.ImageField()
    expected_script = serializers.CharField(required=False, allow_blank=True, max_length=50)
    extracted_text = serializers.CharField(required=False, allow_blank=True)
    script = serializers.CharField(required=False, allow_blank=True, max_length=50)


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=6)

    def validate_username(self, value):
        username = value.strip()
        if not username:
            raise serializers.ValidationError("Username is required.")
        if User.objects.filter(username=username).exists():
            raise serializers.ValidationError("This username already exists.")
        return username

    def create(self, validated_data):
        full_name = validated_data.get("name", "").strip()
        username = validated_data["username"].strip()
        password = validated_data["password"]

        first_name = full_name
        last_name = ""
        if " " in full_name:
            parts = full_name.split()
            first_name = parts[0]
            last_name = " ".join(parts[1:])

        email = username if "@" in username else ""

        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name,
            email=email,
        )
        return user
