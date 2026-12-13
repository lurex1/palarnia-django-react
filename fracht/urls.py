from django.urls import path

from .views import AddressSuggestionsView, QuoteCreateView

urlpatterns = [
    path("adresy/", AddressSuggestionsView.as_view(), name="fracht-adresy"),
    path("wyceny/", QuoteCreateView.as_view(), name="fracht-wyceny"),
]
