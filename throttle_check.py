#!/usr/bin/env python
"""Check throttle status for all users"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'formbuilder.settings.production')
django.setup()

from django.contrib.auth import get_user_model
from django.core.cache import cache

User = get_user_model()

print("\n" + "="*80)
print("🚦 THROTTLE STATUS CHECK")
print("="*80 + "\n")

throttled_found = False

for user in User.objects.all().order_by('-last_login'):
    key = f'throttle_user_{user.id}'
    data = cache.get(key)
    
    if data:
        throttled_found = True
        count = len(data)
        if count >= 1000:
            status = "🔴 BLOCKED"
        elif count >= 900:
            status = "⚠️  WARNING"
        else:
            status = "✅ OK"
        
        print(f"{status} | User: {user.username:20s} | ID: {user.id:3d} | Requests: {count:4d}/1000")
        print(f"       Email: {user.email}")
        print(f"       Staff: {user.is_staff} | Superuser: {user.is_superuser}")
        print(f"       Last Login: {user.last_login}")
        print()

if not throttled_found:
    print("✅ No users currently have active throttle counters")

print("="*80 + "\n")
