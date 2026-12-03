from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.usuarios.models import Usuario
from apps.usuarios.services.servico_registro import registrar_usuario


class RegistroSerializer(serializers.Serializer):
    nome = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    password2 = serializers.CharField(write_only=True, style={"input_type": "password"}, label="Confirmação de senha")

    def validate_email(self, value):
        value = value.lower().strip()
        if Usuario.objects.filter(email=value).exists():
            raise serializers.ValidationError("Já existe uma conta com este e-mail.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "As senhas não coincidem."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        return registrar_usuario(validated_data)
