from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('search/', views.package_search, name='package_search'),
    path('package/<int:pk>/', views.package_detail, name='package_detail'),
    path('register/', views.register, name='register'),
    path('activate/<uidb64>/<token>/', views.activate, name='activate'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('password-reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html'), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), name='password_reset_complete'),
    path('profile/', views.profile, name='profile'),
    path('bookings/', views.my_bookings, name='my_bookings'),
    path('book-hotel/', views.hotel_booking, name='hotel_booking'),
    path('book-cab/', views.cab_booking, name='cab_booking'),
    path('payment/', views.payment, name='payment'),
    path('create-itinerary/', views.create_itinerary, name='create_itinerary'),
    path('itinerary-calendar/', views.itinerary_calendar, name='itinerary_calendar'),
    path('itinerary/export/pdf/', views.itinerary_pdf, name='itinerary_pdf'),
    path('itinerary/<int:pk>/edit/', views.edit_itinerary, name='edit_itinerary'),
    path('itinerary/<int:pk>/delete/', views.delete_itinerary, name='delete_itinerary'),
    path('connect-google/', views.connect_google, name='connect_google'),
    path('oauth2callback/', views.oauth2callback, name='oauth2callback'),
    path('itinerary/<int:pk>/sync-google/', views.sync_itinerary_to_google, name='sync_itinerary_to_google'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
]
