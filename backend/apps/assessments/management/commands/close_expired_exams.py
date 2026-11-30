from django.core.management.base import BaseCommand

from apps.assessments import exam_services


class Command(BaseCommand):
    help = "Auto-submit timed exams whose server deadline has passed. Schedule every minute (Render cron job)."

    def handle(self, *args, **options):
        self.stdout.write(f"Closed {exam_services.close_expired()} expired exam(s).")
