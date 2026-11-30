from django.contrib.auth import get_user_model

from .models import Follow


def sidebar(request):
    """Data needed by the right rail and follow buttons on every page."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    ids = set(Follow.objects.filter(follower=user).values_list("following_id", flat=True))
    suggested = (
        get_user_model().objects.filter(is_active=True, is_superuser=False)
        .exclude(pk=user.pk).exclude(pk__in=ids)
        .select_related("profile").order_by("?")[:5]
    )
    return {"my_following_ids": ids, "suggested_users": suggested}
