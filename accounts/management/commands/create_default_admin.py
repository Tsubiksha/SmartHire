"""
SmartHire Management Command: create_default_admin
Usage: python manage.py create_default_admin
"""

from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = 'Create default admin user for SmartHire (dev/testing)'

    def add_arguments(self, parser):
        parser.add_argument('--email', default='admin@smarthire.com', help='Admin email')
        parser.add_argument('--password', default='Admin@123', help='Admin password')
        parser.add_argument('--username', default='admin', help='Admin username')

    def handle(self, *args, **options):
        from accounts.models import CustomUser

        email = options['email']
        password = options['password']
        username = options['username']

        if CustomUser.objects.filter(email__iexact=email).exists():
            self.stdout.write(self.style.WARNING(f'[WARNING] Admin already exists: {email}'))
            return

        try:
            with transaction.atomic():
                user = CustomUser.objects.create_superuser(
                    email=email,
                    username=username,
                    password=password,
                    first_name='Admin',
                    last_name='SmartHire',
                    role='admin',
                    is_active=True,
                    is_staff=True,
                    is_superuser=True,
                )
                self.stdout.write(self.style.SUCCESS(
                    f'✅ Admin created successfully!\n'
                    f'   Email: {email}\n'
                    f'   Password: {password}\n'
                    f'   Username: {username}'
                ))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Failed to create admin: {e}'))
