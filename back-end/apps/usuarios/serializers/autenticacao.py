from django.contrib.auth import password_validation
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import serializers

from apps.usuarios.models import Usuario


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ExclusaoContaSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    confirm = serializers.BooleanField()

    def validate_confirm(self, value):
        if not value:
            raise serializers.ValidationError("Confirme a exclusão definitiva da conta.")
        return value


class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = ["id", "nome", "email", "data_cadastro"]


class UsuarioUpdateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(read_only=True)

    class Meta:
        model = Usuario
        fields = ["id", "nome", "email"]
        read_only_fields = ["id", "email"]

    def validate_nome(self, value):
        nome = (value or "").strip()
        if not nome:
            raise serializers.ValidationError("Informe seu nome completo.")
        return nome


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)

    def validate(self, attrs):
        request = self.context.get("request")
        if request and getattr(request.user, "is_authenticated", False):
            attrs["user"] = request.user
            return attrs

        email = (attrs.get("email") or "").strip().lower()
        if not email:
            raise serializers.ValidationError({"email": "Informe o e-mail da sua conta."})

        usuario = Usuario.objects.filter(email__iexact=email).first()
        if usuario is None:
            raise serializers.ValidationError({"email": "Não encontramos uma conta com este e-mail."})

        attrs["user"] = usuario
        return attrs

    def save(self):
        usuario = self.validated_data["user"]
        uid = urlsafe_base64_encode(force_bytes(usuario.pk))
        token = PasswordResetTokenGenerator().make_token(usuario)
        reset_link = f"{self.context['frontend_url']}/redefinir-senha/{uid}/{token}"
        send_mail(
            subject="Redefinição de senha - AprovaApp",
            message=(
                f"Olá, {usuario.nome}!\n\n"
                "Recebemos uma solicitação para redefinir a senha da sua conta no AprovaApp.\n\n"
                "Clique no link abaixo para criar uma nova senha:\n\n"
                f"{reset_link}\n\n"
                "Este link é temporário e poderá ser utilizado apenas uma vez.\n\n"
                "Se você não solicitou essa alteração, ignore este e-mail.\n\n"
                "Equipe AprovaApp"
            ),
            from_email=None,
            recipient_list=[usuario.email],
            fail_silently=False,
        )
        return usuario


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    password2 = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "As senhas não coincidem."})

        try:
            uid = force_str(urlsafe_base64_decode(attrs["uid"]))
            usuario = Usuario.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, Usuario.DoesNotExist):
            raise serializers.ValidationError({"uid": "Token de recuperação inválido."})

        if not PasswordResetTokenGenerator().check_token(usuario, attrs["token"]):
            raise serializers.ValidationError({"token": "Token de recuperação inválido ou expirado."})

        attrs["user"] = usuario
        return attrs

    def save(self):
        usuario = self.validated_data["user"]
        usuario.set_password(self.validated_data["password"])
        usuario.save(update_fields=["password"])
        return usuario
