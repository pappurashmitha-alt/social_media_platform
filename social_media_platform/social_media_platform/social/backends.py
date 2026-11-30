from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class FlexibleLoginBackend(ModelBackend):
    """Lets people log in with their username (any case), their email,
    or a name typed with spaces, e.g. "Priya Reddy" -> priya_reddy."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        if username is None:
            username = kwargs.get(User.USERNAME_FIELD)
        if not username or password is None:
            return None
        ident = username.strip()
        candidates = User.objects.filter(
            Q(username__iexact=ident) | Q(email__iexact=ident) | Q(username__iexact=ident.replace(" ", "_"))
        )
        for user in candidates:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        return None
