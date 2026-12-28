from django.http import JsonResponse
from django.urls import path, re_path

from . import views

urlpatterns = [
    path("session/", views.SessionView.as_view()),
    path("register/", views.RegisterView.as_view()),
    path("login/", views.LoginView.as_view()),
    path("logout/", views.LogoutView.as_view()),
    path("me/", views.MeView.as_view()),
    path("profile/", views.ProfileView.as_view()),
    path("options/", views.OptionsView.as_view()),
    path("chats/", views.ChatsView.as_view()),
    path("chats/<uuid:pk>/", views.ChatView.as_view()),
    path("insights/", views.InsightsView.as_view()),
    path("compare/", views.CompareView.as_view()),
    path("billing/", views.BillingView.as_view()),
    path("billing/notify/", views.payfast_notice),
    path("saved/<slug:slug>/", views.SavedView.as_view()),
    re_path(r"^", lambda request: JsonResponse({"detail": "Not found."}, status=404)),
]
