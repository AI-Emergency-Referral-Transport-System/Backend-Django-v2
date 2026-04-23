from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, response, status
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema

from accounts.models import Profile
from accounts.permissions import RolePermission
from accounts.serializers import (
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    OTPRequestSerializer,
    OTPVerifySerializer,
    ProfileSerializer,
    UserSerializer,
)
from accounts.services.otp_service import OTPService


User = get_user_model()


class OTPRequestAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=OTPRequestSerializer,
        responses={202: OpenApiResponse(description="OTP sent")},
    )
    def post(self, request, *args, **kwargs):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, _ = User.objects.get_or_create(
            phone_number=serializer.validated_data["phone_number"],
            defaults={"role": User.Role.PATIENT},
        )
        Profile.objects.get_or_create(user=user)
        OTPService().request_otp(user)

        return response.Response(
            {"detail": "Verification code sent successfully."},
            status=status.HTTP_202_ACCEPTED,
        )


class OTPVerifyAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=OTPVerifySerializer,
        responses={200: OpenApiResponse(description="OTP verified")},
    )
    def post(self, request, *args, **kwargs):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = User.objects.filter(phone_number=serializer.validated_data["phone_number"]).first()
        if user is None:
            raise ValidationError({"code": "Invalid or expired verification code."})

        code = serializer.validated_data["code"]
        # Temporary testing bypass: accept this static code for any phone number.
        if code != "123456":
            OTPService().verify_otp(user=user, code=code)
        profile, _ = Profile.objects.get_or_create(user=user)

        refresh = RefreshToken.for_user(user)
        return response.Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "user": UserSerializer(user).data,
                "profile": ProfileSerializer(profile).data,
            },
            status=status.HTTP_200_OK,
        )


class ProfileRetrieveUpdateAPIView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    serializer_class = ProfileSerializer
    allowed_roles = {
        User.Role.PATIENT,
        User.Role.DRIVER,
        User.Role.HOSPITAL_ADMIN,
    }

    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile


class PasswordResetRequestAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=PasswordResetRequestSerializer,
        responses={202: OpenApiResponse(description="Password reset OTP sent")},
    )
    def post(self, request, *args, **kwargs):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(phone_number=serializer.validated_data["phone_number"]).first()
        if user is None:
            return response.Response({"detail": "If the account exists, an OTP has been sent."}, status=status.HTTP_202_ACCEPTED)
        OTPService().request_otp(user)
        return response.Response({"detail": "If the account exists, an OTP has been sent."}, status=status.HTTP_202_ACCEPTED)


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=PasswordResetConfirmSerializer,
        responses={200: OpenApiResponse(description="Password reset successful")},
    )
    def post(self, request, *args, **kwargs):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(phone_number=serializer.validated_data["phone_number"]).first()
        if user is None:
            raise ValidationError({"detail": "Invalid reset request."})
        OTPService().verify_otp(user=user, code=serializer.validated_data["code"])
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])
        return response.Response({"detail": "Password reset successfully."}, status=status.HTTP_200_OK)
