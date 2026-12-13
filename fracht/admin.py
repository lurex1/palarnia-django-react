from django.contrib import admin

from .models import FreightQuote


@admin.register(FreightQuote)
class FreightQuoteAdmin(admin.ModelAdmin):
    list_display = ("id", "origin_label", "destination_label", "distance_km", "price_net", "created_at")
    list_filter = ("created_at",)
