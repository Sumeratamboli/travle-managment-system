from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    phone = models.CharField(max_length=20, blank=True, null=True)
    preferences = models.TextField(blank=True, null=True)
    travel_history = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.username

class TravelPackage(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    availability = models.BooleanField(default=True)
    itinerary = models.TextField(blank=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class HotelBooking(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    hotel_name = models.CharField(max_length=200)
    check_in = models.DateField()
    check_out = models.DateField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.hotel_name}"

class CabBooking(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    pickup_location = models.CharField(max_length=200)
    dropoff_location = models.CharField(max_length=200)
    pickup_date = models.DateField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - Cab booking"

class PackageBooking(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    package = models.ForeignKey(TravelPackage, on_delete=models.CASCADE)
    traveler_count = models.PositiveIntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True)
    booked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.package.name}"

class Payment(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Pending')
    reference = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.amount}"

class Itinerary(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    details = models.TextField()
    start_date = models.DateField()
    end_date = models.DateField()
    color = models.CharField(max_length=7, default='#2563eb')
    google_event_id = models.CharField(max_length=255, blank=True, null=True)
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class GoogleCredential(models.Model):
    """
    Stores the JSON credential blob returned by Google's OAuth flow for a user.
    This simple model keeps credentials server-side so the app can perform API
    calls (e.g., creating calendar events) on behalf of the user.

    NOTE: In production you should encrypt this field and store refresh tokens
    securely (or use a managed secrets store). This implementation is intended
    as a minimal scaffold to get started.
    """
    user = models.OneToOneField('User', on_delete=models.CASCADE)
    token_json = models.TextField(help_text='JSON returned by Google OAuth (credentials).')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"GoogleCredential({self.user.username})"
