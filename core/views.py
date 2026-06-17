from calendar import Calendar
import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.tokens import default_token_generator
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.http import HttpResponse, HttpResponseRedirect
from io import BytesIO

from .forms import UserRegistrationForm, HotelBookingForm, CabBookingForm, PaymentForm, ItineraryForm, PackageBookingForm
from .models import TravelPackage, HotelBooking, CabBooking, Payment, Itinerary, PackageBooking
from .models import GoogleCredential

User = get_user_model()


def send_booking_confirmation_email(user, subject, template_name, context):
    if user.email:
        message = render_to_string(template_name, context)
        user.email_user(subject, message)


def home(request):
    packages = TravelPackage.objects.filter(availability=True)
    return render(request, 'core/home.html', {'packages': packages})


def about(request):
    return render(request, 'core/about.html')


def package_search(request):
    query = request.GET.get('q', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    availability = request.GET.get('availability', '1')
    start_date_str = request.GET.get('start_date', '')
    end_date_str = request.GET.get('end_date', '')

    packages = TravelPackage.objects.all()
    if availability == '1':
        packages = packages.filter(availability=True)
    if query:
        packages = packages.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if min_price:
        try:
            packages = packages.filter(price__gte=Decimal(min_price))
        except Exception:
            pass
    if max_price:
        try:
            packages = packages.filter(price__lte=Decimal(max_price))
        except Exception:
            pass

    # date range filter for packages (overlap)
    from datetime import datetime
    if start_date_str and end_date_str:
        try:
            sd = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            ed = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            packages = packages.filter(
                start_date__lte=ed,
                end_date__gte=sd
            )
        except Exception:
            pass

    packages = packages.order_by('-created_at')
    return render(request, 'core/package_search.html', {
        'packages': packages,
        'query': query,
        'min_price': min_price,
        'max_price': max_price,
        'availability': availability,
        'start_date': start_date_str,
        'end_date': end_date_str,
    })


def itinerary_pdf(request):
    # Export user's itineraries as PDF (requires xhtml2pdf)
    try:
        from xhtml2pdf import pisa
    except Exception:
        from django.contrib import messages
        messages.error(request, 'PDF generation requires xhtml2pdf. Install with `pip install xhtml2pdf`.')
        return redirect('itinerary_calendar')

    itineraries = Itinerary.objects.filter(user=request.user)
    html = render_to_string('core/itinerary_pdf.html', {'itineraries': itineraries, 'user': request.user})
    result = BytesIO()
    pisa_status = pisa.CreatePDF(src=html, dest=result)
    if pisa_status.err:
        return HttpResponse('Error generating PDF', status=500)
    response = HttpResponse(result.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="itineraries.pdf"'
    return response


def _google_libs_available():
    """Helper to check for required Google libraries and avoid hard import errors.
    Returns True if the runtime dependencies are installed.
    """
    try:
        import google.oauth2.credentials
        import googleapiclient.discovery
        import google_auth_oauthlib.flow
        return True
    except Exception:
        return False


@login_required
def connect_google(request):
    """
    Starts the OAuth2 flow by redirecting the user to Google's consent screen.

    The app must have a `client_secrets.json` file available (download from
    Google Cloud Console) and the proper redirect URI configured. This function
    stores the OAuth state in the session and redirects to Google's auth URL.
    """
    if not _google_libs_available():
        messages.error(request, 'Google API libraries not installed. Run: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
        return redirect('itinerary_calendar')

    from google_auth_oauthlib.flow import Flow
    import os
    # Path to your client secrets JSON downloaded from Google Cloud Console.
    client_secrets_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'credentials', 'client_secrets.json')
    if not os.path.exists(client_secrets_file):
        messages.error(request, 'Missing Google OAuth client_secrets.json in core/credentials/. Add your file and retry.')
        return redirect('itinerary_calendar')

    # Configure the OAuth flow -- request calendar scopes for write access.
    flow = Flow.from_client_secrets_file(
        client_secrets_file,
        scopes=['https://www.googleapis.com/auth/calendar.events'],
        redirect_uri=request.build_absolute_uri('/oauth2callback/')
    )

    auth_url, state = flow.authorization_url(access_type='offline', include_granted_scopes='true')
    request.session['google_oauth_state'] = state
    return redirect(auth_url)


def oauth2callback(request):
    """
    OAuth2 callback endpoint that Google redirects back to with a code.
    Exchanges the code for credentials and saves them to `GoogleCredential`.
    """
    if not _google_libs_available():
        messages.error(request, 'Google API libraries not installed.')
        return redirect('itinerary_calendar')

    from google_auth_oauthlib.flow import Flow
    from google.oauth2.credentials import Credentials
    import os

    client_secrets_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'credentials', 'client_secrets.json')
    if not os.path.exists(client_secrets_file):
        messages.error(request, 'Missing Google OAuth client_secrets.json in core/credentials/.')
        return redirect('itinerary_calendar')

    state = request.session.get('google_oauth_state')
    flow = Flow.from_client_secrets_file(
        client_secrets_file,
        scopes=['https://www.googleapis.com/auth/calendar.events'],
        state=state,
        redirect_uri=request.build_absolute_uri('/oauth2callback/')
    )

    flow.fetch_token(authorization_response=request.build_absolute_uri())
    creds = flow.credentials

    # Store credentials JSON in GoogleCredential for this user.
    import json
    token_json = json.dumps({
        'token': creds.token,
        'refresh_token': creds.refresh_token,
        'token_uri': creds.token_uri,
        'client_id': creds.client_id,
        'client_secret': creds.client_secret,
        'scopes': creds.scopes,
    })

    if request.user.is_authenticated:
        obj, created = GoogleCredential.objects.update_or_create(user=request.user, defaults={'token_json': token_json})
        messages.success(request, 'Google Calendar connected successfully.')
    else:
        messages.error(request, 'Please log in before connecting Google Calendar.')

    return redirect('itinerary_calendar')


@login_required
def sync_itinerary_to_google(request, pk):
    """
    Create or update a Google Calendar event for the requested itinerary.

    This function expects a saved `GoogleCredential` for the user. It will
    create an all-day event spanning the itinerary dates and save the
    `google_event_id` on the `Itinerary` model for future updates.
    """
    if not _google_libs_available():
        messages.error(request, 'Google API libraries not installed. Install: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib')
        return redirect('itinerary_calendar')

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    import json

    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    try:
        cred = GoogleCredential.objects.get(user=request.user)
    except GoogleCredential.DoesNotExist:
        messages.error(request, 'Google Calendar not connected. Please connect first.')
        return redirect('itinerary_calendar')

    data = json.loads(cred.token_json)
    creds = Credentials(**data)

    service = build('calendar', 'v3', credentials=creds)

    # Build a simple all-day event
    event = {
        'summary': itinerary.title,
        'description': itinerary.details,
        'start': {'date': str(itinerary.start_date)},
        'end': {'date': str(itinerary.end_date + timedelta(days=1))},
        'reminders': {'useDefault': True},
    }

    try:
        if itinerary.google_event_id:
            # try update
            created = service.events().update(calendarId='primary', eventId=itinerary.google_event_id, body=event).execute()
        else:
            created = service.events().insert(calendarId='primary', body=event).execute()
            itinerary.google_event_id = created.get('id')
            itinerary.save()
        messages.success(request, 'Itinerary synced to Google Calendar.')
    except Exception as e:
        messages.error(request, f'Failed to sync to Google Calendar: {e}')

    return redirect('itinerary_calendar')


@login_required
def edit_itinerary(request, pk):
    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    if request.method == 'POST':
        form = ItineraryForm(request.POST, instance=itinerary)
        if form.is_valid():
            form.save()
            messages.success(request, 'Itinerary updated.')
            return redirect('itinerary_calendar')
    else:
        form = ItineraryForm(instance=itinerary)
    return render(request, 'core/booking_form.html', {'form': form, 'title': 'Edit Itinerary'})


@login_required
def delete_itinerary(request, pk):
    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    if request.method == 'POST':
        itinerary.delete()
        messages.success(request, 'Itinerary deleted.')
        return redirect('itinerary_calendar')
    return render(request, 'core/confirm_delete.html', {'object': itinerary, 'title': 'Delete Itinerary'})


def package_detail(request, pk):
    package = get_object_or_404(TravelPackage, pk=pk)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, 'Please log in to book a package.')
            return redirect('login')
        form = PackageBookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user
            booking.package = package
            booking.total_price = package.price * booking.traveler_count
            booking.save()
            send_booking_confirmation_email(
                request.user,
                'Package booking confirmed',
                'core/package_booking_confirmation_email.txt',
                {'booking': booking}
            )
            messages.success(request, 'Package booking completed successfully. A confirmation email has been sent.')
            return render(request, 'core/package_booking_success.html')
    else:
        form = PackageBookingForm()
    return render(request, 'core/package_detail.html', {'package': package, 'form': form})


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            activation_link = request.build_absolute_uri(f"/activate/{uid}/{token}/")
            email_subject = 'Activate your Travel Management System account'
            email_body = render_to_string('core/activation_email.txt', {
                'user': user,
                'activation_link': activation_link,
            })
            user.email_user(email_subject, email_body)
            return render(request, 'core/activation_sent.html', {'email': user.email})
    else:
        form = UserRegistrationForm()
    return render(request, 'core/register.html', {'form': form})


def activate(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        return render(request, 'core/activation_complete.html')
    return render(request, 'core/activation_invalid.html')


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
        messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()
    return render(request, 'core/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def profile(request):
    return render(request, 'core/profile.html')

@login_required
def my_bookings(request):
    hotel_bookings = HotelBooking.objects.filter(user=request.user)
    cab_bookings = CabBooking.objects.filter(user=request.user)
    payments = Payment.objects.filter(user=request.user)
    itineraries = Itinerary.objects.filter(user=request.user)
    package_bookings = PackageBooking.objects.filter(user=request.user)
    return render(request, 'core/bookings.html', {
        'hotel_bookings': hotel_bookings,
        'cab_bookings': cab_bookings,
        'payments': payments,
        'itineraries': itineraries,
        'package_bookings': package_bookings,
    })

@login_required
def itinerary_calendar(request):
    today = date.today()
    year = request.GET.get('year')
    month = request.GET.get('month')
    try:
        year = int(year) if year else today.year
        month = int(month) if month else today.month
        current_month = date(year, month, 1)
    except ValueError:
        current_month = date(today.year, today.month, 1)
        year = current_month.year
        month = current_month.month

    calendar_helper = calendar.Calendar(firstweekday=0)
    itineraries = Itinerary.objects.filter(user=request.user)

    events_by_date = {}
    for itinerary in itineraries:
        current = itinerary.start_date
        while current <= itinerary.end_date:
            events_by_date.setdefault(current, []).append(itinerary)
            current += timedelta(days=1)

    weeks = []
    for week in calendar_helper.monthdatescalendar(year, month):
        days = []
        for day in week:
            days.append({
                'date': day,
                'in_month': day.month == month,
                'today': day == today,
                'events': events_by_date.get(day, []),
            })
        weeks.append(days)

    prev_month = (current_month.replace(day=1) - timedelta(days=1)).replace(day=1)
    next_month = (current_month.replace(day=28) + timedelta(days=4)).replace(day=1)

    return render(request, 'core/itinerary_calendar.html', {
        'weeks': weeks,
        'month_name': current_month.strftime('%B'),
        'year': year,
        'prev_month': prev_month,
        'next_month': next_month,
    })

@login_required
def hotel_booking(request):
    if request.method == 'POST':
        form = HotelBookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user
            booking.save()
            send_booking_confirmation_email(
                request.user,
                'Hotel booking confirmed',
                'core/hotel_booking_confirmation_email.txt',
                {'booking': booking}
            )
            messages.success(request, 'Hotel booking created successfully. A confirmation email has been sent.')
            return redirect('my_bookings')
    else:
        form = HotelBookingForm()
    return render(request, 'core/booking_form.html', {'form': form, 'title': 'Book Hotel'})

@login_required
def cab_booking(request):
    if request.method == 'POST':
        form = CabBookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user
            booking.save()
            send_booking_confirmation_email(
                request.user,
                'Cab booking confirmed',
                'core/cab_booking_confirmation_email.txt',
                {'booking': booking}
            )
            messages.success(request, 'Cab booking created successfully. A confirmation email has been sent.')
            return redirect('my_bookings')
    else:
        form = CabBookingForm()
    return render(request, 'core/booking_form.html', {'form': form, 'title': 'Book Cab'})

@login_required
def payment(request):
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment_record = form.save(commit=False)
            payment_record.user = request.user
            payment_record.save()
            messages.success(request, 'Payment recorded successfully.')
            return redirect('my_bookings')
    else:
        form = PaymentForm()
    return render(request, 'core/booking_form.html', {'form': form, 'title': 'Record Payment'})

@login_required
def create_itinerary(request):
    if request.method == 'POST':
        form = ItineraryForm(request.POST)
        if form.is_valid():
            itinerary = form.save(commit=False)
            itinerary.user = request.user
            itinerary.save()
            messages.success(request, 'Itinerary created successfully.')
            return redirect('my_bookings')
    else:
        form = ItineraryForm()
    return render(request, 'core/booking_form.html', {'form': form, 'title': 'Create Itinerary'})

@user_passes_test(lambda u: u.is_superuser)
def admin_dashboard(request):
    package_count = TravelPackage.objects.count()
    booking_count = HotelBooking.objects.count() + CabBooking.objects.count()
    payment_count = Payment.objects.count()
    return render(request, 'core/admin_dashboard.html', {
        'package_count': package_count,
        'booking_count': booking_count,
        'payment_count': payment_count,
    })
