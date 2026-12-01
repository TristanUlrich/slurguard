"""A Django validator for usernames and display names.

    from .validators import validate_public_name
    username = models.CharField(max_length=30, validators=[validate_public_name])
"""
from django.core.exceptions import ValidationError
from slurguard import create_guard

_guard = create_guard('standard', reserved=True)


def validate_public_name(value):
    if _guard.check(value)['verdict'] == 'refuse':
        raise ValidationError('This name is not available.', code='slurguard')
