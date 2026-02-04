from django.contrib.auth.models import User
from django.db.models import Q

def get_target_user(username):
    return User.objects.get(username=username)


def get_linked_friends(user):
    return User.objects.filter(
        Q(received_links__sender=user, received_links__status="accepted") |
        Q(sent_links__receiver=user, sent_links__status="accepted")
    ).distinct()


def get_people_you_may_know(user):
    linked = get_linked_friends(user)
    excluded_ids = list(linked.values_list("id", flat=True)) + [user.id]

    return User.objects.exclude(id__in=excluded_ids)