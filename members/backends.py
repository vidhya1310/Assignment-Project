from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

User = get_user_model()

class EmailOrUsernameBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        login_value = username or kwargs.get("email")
        if not login_value or not password:
            return None
        try:
            user = User.objects.get(username__iexact=login_value)
        except User.DoesNotExist:
            try:
                user = User.objects.get(email__iexact=login_value)
            except User.DoesNotExist:
                return None
        return user if user.check_password(password) and self.user_can_authenticate(user) else None
