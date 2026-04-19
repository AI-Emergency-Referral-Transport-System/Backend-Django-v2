from django.urls import path

from accounts.profiles.views import ProfileRetrieveUpdateAPIView

urlpatterns = [
    path("profile/", ProfileRetrieveUpdateAPIView.as_view(), name="profile"),
]
