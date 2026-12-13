from django.db import models


class FreightQuote(models.Model):
    """Zapisana wycena frachtu: trasa ciężarówki i rozbicie kosztów."""

    origin_label = models.CharField(max_length=255)
    origin_lat = models.FloatField()
    origin_lon = models.FloatField()
    destination_label = models.CharField(max_length=255)
    destination_lat = models.FloatField()
    destination_lon = models.FloatField()
    weight_t = models.DecimalField(max_digits=5, decimal_places=2)
    height_m = models.DecimalField(max_digits=4, decimal_places=2)

    distance_km = models.DecimalField(max_digits=8, decimal_places=1)
    duration_h = models.DecimalField(max_digits=6, decimal_places=2)
    toll_km = models.DecimalField(max_digits=8, decimal_places=1)

    fuel_cost = models.DecimalField(max_digits=10, decimal_places=2)
    toll_cost = models.DecimalField(max_digits=10, decimal_places=2)
    driver_cost = models.DecimalField(max_digits=10, decimal_places=2)
    cost_total = models.DecimalField(max_digits=10, decimal_places=2)
    margin = models.DecimalField(max_digits=10, decimal_places=2)
    price_net = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"{self.origin_label} → {self.destination_label}: {self.price_net} zł"
