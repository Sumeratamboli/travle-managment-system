from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, TravelPackage, HotelBooking, CabBooking, Payment, Itinerary
from .models import GoogleCredential

class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Travel Information', {'fields': ('phone', 'preferences', 'travel_history')}),
    )

@admin.register(TravelPackage)
class TravelPackageAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'availability', 'start_date', 'end_date', 'created_at')
    list_filter = ('availability',)
    search_fields = ('name', 'description')

@admin.register(HotelBooking)
class HotelBookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'hotel_name', 'check_in', 'check_out', 'total_price')
    search_fields = ('user__username', 'hotel_name')

@admin.register(CabBooking)
class CabBookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'pickup_location', 'dropoff_location', 'pickup_date', 'total_price')
    search_fields = ('user__username', 'pickup_location', 'dropoff_location')

# @admin.register(PackageBooking)
# class PackageBookingAdmin(admin.ModelAdmin):
#     list_display = ('user', 'package', 'traveler_count', 'total_price', 'booked_at')
#     search_fields = ('user__username', 'package__name')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'status', 'payment_date')
    list_filter = ('status',)

@admin.register(Itinerary)
class ItineraryAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'start_date', 'end_date', 'color')
    search_fields = ('title', 'details')
    list_filter = ('start_date', 'end_date')


@admin.register(GoogleCredential)
class GoogleCredentialAdmin(admin.ModelAdmin):
    list_display = ('user', 'updated_at')
    search_fields = ('user__username',)
