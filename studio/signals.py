from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from .models import Brief


@receiver(post_delete, sender=Brief)
def clean_attachments(sender, instance, **kwargs):
    for field in (instance.room, instance.design):
        if field.name:
            transaction.on_commit(lambda name=field.name, storage=field.storage: storage.delete(name))

