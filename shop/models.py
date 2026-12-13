from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, null=True, blank=True, help_text="Adres w linku, np. kawa-arabica")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    # Pola pod sekcje marketingowe
    tagline = models.CharField(max_length=255, blank=True, help_text="Krótkie hasło pod nazwą")
    description = models.TextField(blank=True, help_text="Główna historia i opis kawy")
    origin = models.CharField(max_length=100, blank=True, help_text="Np. Brazylia, Cerrado")
    roast_level = models.CharField(max_length=50, blank=True, help_text="Np. Średnie palenie")
    flavor_notes = models.CharField(max_length=200, blank=True, help_text="Np. Czekolada, karmel, orzech")
    brewing_guide = models.TextField(blank=True, help_text="Wskazówki parzenia (opcjonalnie)")

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Oczekujące"),
        ("PAID", "Opłacone"),
        ("SHIPPED", "Wysłane"),
    ]
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)  # lista zamówień sortuje po dacie
    # Klucz z nagłówka Idempotency-Key: ponowione żądanie (podwójny klik, retry sieci) zwraca to samo zamówienie.
    idempotency_key = models.CharField(max_length=64, unique=True, null=True, blank=True)

    def __str__(self):
        return f"Zamówienie #{self.id} ({self.total_price} PLN)"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)