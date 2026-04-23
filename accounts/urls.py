from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import (
    OTPRequestAPIView,
    OTPVerifyAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    ProfileRetrieveUpdateAPIView,
)

urlpatterns = [
    path("otp/request/", OTPRequestAPIView.as_view(), name="otp-request"),
    path("otp/verify/", OTPVerifyAPIView.as_view(), name="otp-verify"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("profile/", ProfileRetrieveUpdateAPIView.as_view(), name="profile"),
    path("password-reset/request/", PasswordResetRequestAPIView.as_view(), name="password-reset-request"),
    path("password-reset/confirm/", PasswordResetConfirmAPIView.as_view(), name="password-reset-confirm"),
]
