# Travel Management System

A Django prototype for travel management, including user profiles, travel packages, hotel and cab bookings, payments, and itineraries.

## Getting Started

1. Install Python 3.11+.
2. Create and activate a virtual environment:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Run migrations:

```powershell
python manage.py makemigrations
python manage.py migrate
```

5. Create a superuser:

```powershell
python manage.py createsuperuser
```

6. Run the development server:

```powershell
python manage.py runserver
```

7. Visit the app:

- Home: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## MySQL Support

To use MySQL instead of SQLite, install MySQL and the Python driver:

```powershell
pip install mysqlclient
```

Then export or set the following environment variables before running migrations:

```powershell
$env:DB_ENGINE = 'django.db.backends.mysql'
$env:DB_NAME = 'travel_management'
$env:DB_USER = 'root'
$env:DB_PASSWORD = 'yourpassword'
$env:DB_HOST = '127.0.0.1'
$env:DB_PORT = '3306'
```

Finally run migrations again:

```powershell
python manage.py makemigrations
python manage.py migrate
```

## Project Structure

- `travel_management/` - Django project settings and configuration.
- `core/` - Main app containing models, views, admin, and templates.
- `requirements.txt` - Python dependencies.

## Next Enhancements

- Add user registration and profile UI
- Add booking and payment forms
- Integrate MySQL by updating `DATABASES` in `travel_management/settings.py`
- Add authentication, package search, and itinerary management pages
- Add email activation for new accounts
- Improve admin package management and dashboard reporting
