from django.contrib.auth.models import User
from django.db import connections
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver
from .database import enable_rls
from .models import Profile

@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_migrate)
def protect_new_tables(sender, using, **kwargs):
    """Tables added by any later migration are closed to Supabase's public API too."""
    enable_rls(connections[using])
