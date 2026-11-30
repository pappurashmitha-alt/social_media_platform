from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.management.base import BaseCommand

from .seed_data import PASSWORD, USERS

User = get_user_model()


class Command(BaseCommand):
    help = "Shows which users exist and tests the sample login. Use --fix to reset sample passwords."

    def add_arguments(self, parser):
        parser.add_argument("--fix", action="store_true", help="Reset the sample users' passwords to Pass@1234.")

    def handle(self, *args, **options):
        self.stdout.write(f"Database file: {settings.DATABASES['default']['NAME']}")
        self.stdout.write(f"Users in database: {User.objects.count()}")
        sample = [u[0] for u in USERS]
        found = list(User.objects.filter(username__in=sample).values_list("username", flat=True))
        self.stdout.write(f"Sample users found: {len(found)} of {len(sample)}")
        if not found:
            self.stdout.write(self.style.ERROR(
                "No sample users exist in this database. Run:  python manage.py seed_data --reset"))
            others = list(User.objects.values_list("username", flat=True)[:10])
            if others:
                self.stdout.write(f"Users that DO exist: {', '.join(others)}")
            return
        if options["fix"]:
            for user in User.objects.filter(username__in=sample):
                user.set_password(PASSWORD)
                user.is_active = True
                user.save()
            self.stdout.write(self.style.SUCCESS("Passwords reset to " + PASSWORD))
        ok = authenticate(None, username="priya_reddy", password=PASSWORD)
        if ok:
            self.stdout.write(self.style.SUCCESS(f"Login test passed: priya_reddy / {PASSWORD} works."))
        else:
            self.stdout.write(self.style.ERROR(
                "Login test FAILED. Run:  python manage.py check_login --fix"))
