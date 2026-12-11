from django.conf import settings
from django.db import models

class Locality(models.Model):
    name = models.CharField(max_length=60)
    city = models.CharField(max_length=40, default="Ahmedabad")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name}, {self.city}"


class PG(models.Model):
    GENDER_CHOICES = [("Boys", "Boys"), ("Girls", "Girls"), ("Any", "Any")]
    name = models.CharField(max_length=80)
    locality = models.ForeignKey(Locality, on_delete=models.CASCADE, related_name="pgs")
    monthly_rent = models.PositiveIntegerField()
    gender_type = models.CharField(max_length=10, choices=GENDER_CHOICES, default="Any")
    available_beds = models.PositiveSmallIntegerField(default=1)
    photo = models.ImageField(upload_to="pg_photos/", blank=True, null=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="pg_listings")
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    description = models.TextField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    amenities = models.CharField(max_length=255, blank=True, help_text="Comma-separated amenities")

    class Meta:
        ordering = ["monthly_rent", "name"]

    def __str__(self):
        return self.name


class Booking(models.Model):
    STATUS_CHOICES = [("pending", "Pending"), ("paid", "Paid"), ("failed", "Failed")]
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pg_bookings")
    pg = models.ForeignKey(PG, on_delete=models.CASCADE, related_name="bookings")
    token_amount = models.PositiveIntegerField(default=1000)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    razorpay_order_id = models.CharField(max_length=255, blank=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.tenant} - {self.pg} ({self.status})"
