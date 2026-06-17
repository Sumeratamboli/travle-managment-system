from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from core.models import Itinerary


class Command(BaseCommand):
    help = 'Send email reminders for upcoming itineraries'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=3, help='Send reminders for itineraries starting in this many days')

    def handle(self, *args, **options):
        days = options['days']
        today = timezone.localdate()
        target = today + timedelta(days=days)
        itineraries = Itinerary.objects.filter(start_date=target, reminder_sent=False)
        count = 0
        for it in itineraries:
            if it.user and it.user.email:
                subject = f"Reminder: upcoming itinerary '{it.title}' starts on {it.start_date}"
                body = f"Hello {it.user.username},\n\nThis is a reminder that your itinerary '{it.title}' starts on {it.start_date}.\n\nDetails:\n{it.details}\n\nRegards,\nTravel Management System"
                try:
                    it.user.email_user(subject, body)
                    it.reminder_sent = True
                    it.save()
                    count += 1
                except Exception as e:
                    self.stdout.write(f"Failed to send reminder for {it.pk}: {e}")
        self.stdout.write(self.style.SUCCESS(f"Sent {count} reminders for itineraries starting on {target}"))
