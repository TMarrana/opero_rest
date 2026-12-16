from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Membership, User


@receiver(post_save, sender=User)
def sync_default_membership(sender, instance, **kwargs):
    """A casa e o perfil por omissão do utilizador têm sempre a linha de
    acesso correspondente (Fase 9). As outras casas gerem-se à parte."""
    if instance.restaurant_id is None:
        return
    Membership.objects.update_or_create(
        user=instance, restaurant_id=instance.restaurant_id, defaults={"role": instance.role}
    )
