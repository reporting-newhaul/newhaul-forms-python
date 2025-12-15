# =============================================================================
# Form Builder - Initialize Settings Command
# Created: 2025-12-08
# Description: Management command to create default system settings
# =============================================================================
"""
Management command to initialize system settings.

Usage:
    python manage.py init_settings
"""

from django.core.management.base import BaseCommand
from apps.settings.models import SystemSettings


class Command(BaseCommand):
    """
    Initialize system settings with default values.
    
    Creates the SystemSettings singleton if it doesn't exist.
    """
    
    help = 'Initialize system settings with default values'
    
    def handle(self, *args, **options):
        """
        Execute the command.
        
        @param args: Command arguments.
        @param options: Command options.
        """
        settings, created = SystemSettings.objects.get_or_create(pk=1)
        
        if created:
            self.stdout.write(
                self.style.SUCCESS('✓ System settings initialized successfully')
            )
            self.stdout.write(f'  - Public registration: {"Enabled" if settings.allow_public_registration else "Disabled"}')
            self.stdout.write(f'  - Site name: {settings.site_name}')
        else:
            self.stdout.write(
                self.style.WARNING('System settings already exist')
            )
            self.stdout.write(f'  - Public registration: {"Enabled" if settings.allow_public_registration else "Disabled"}')
            self.stdout.write(f'  - Site name: {settings.site_name}')
