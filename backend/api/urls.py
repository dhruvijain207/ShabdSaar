from django.urls import path
from .views import OCRView, HistoryView, TransliterateView, RegisterView, ProfileView, health


urlpatterns = [
    path("register/", RegisterView.as_view()),
    path("ocr/", OCRView.as_view()),
    path("history/", HistoryView.as_view()),
    path("profile/", ProfileView.as_view()),
    path("transliterate/", TransliterateView.as_view()),
    path("health/", health),
]

