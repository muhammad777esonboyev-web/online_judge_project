from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        identifier = kwargs.get('email') or kwargs.get('username') or username
        if identifier is None or password is None:
            return None

        identifier = str(identifier).strip()
        user_model = get_user_model()

        if '@' in identifier:
            user_queryset = user_model.objects.filter(email__iexact=identifier)
            user = user_queryset.order_by('pk').first()
        else:
            user_queryset = user_model.objects.filter(username__iexact=identifier)
            user = user_queryset.order_by('pk').first()

        if user is None:
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

    def get_user(self, user_id):
        user_model = get_user_model()
        try:
            return user_model._default_manager.get(pk=user_id)
        except user_model.DoesNotExist:
            return None
