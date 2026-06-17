from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import HotelBooking, CabBooking, Payment, Itinerary, PackageBooking

User = get_user_model()

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(required=False, max_length=20)
    preferences = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    class Meta:
        model = User
        fields = ('username', 'email', 'phone', 'preferences', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data.get('phone', '')
        user.preferences = self.cleaned_data.get('preferences', '')
        user.is_active = False
        if commit:
            user.save()
        return user

class HotelBookingForm(forms.ModelForm):
    class Meta:
        model = HotelBooking
        fields = ('hotel_name', 'check_in', 'check_out', 'total_price')
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date'}),
            'check_out': forms.DateInput(attrs={'type': 'date'}),
        }

class CabBookingForm(forms.ModelForm):
    class Meta:
        model = CabBooking
        fields = ('pickup_location', 'dropoff_location', 'pickup_date', 'total_price')
        widgets = {
            'pickup_date': forms.DateInput(attrs={'type': 'date'}),
        }

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ('amount', 'status', 'reference')
        widgets = {
            'status': forms.Select(choices=[('Pending', 'Pending'), ('Completed', 'Completed'), ('Failed', 'Failed')]),
        }

class PackageBookingForm(forms.ModelForm):
    class Meta:
        model = PackageBooking
        fields = ('traveler_count', 'notes')

class ItineraryForm(forms.ModelForm):
    class Meta:
        model = Itinerary
        fields = ('title', 'details', 'start_date', 'end_date')
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'details': forms.Textarea(attrs={'rows': 4}),
        }
