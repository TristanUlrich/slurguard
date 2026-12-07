"""A Django validator for usernames and display names, and where to send what is held.

    from .validators import validate_public_name, needs_review
    username = models.CharField(max_length=30, validators=[validate_public_name])

    # in the view or the model's save(): an account whose name is held is created, then hidden
    # until a moderator has looked at it (refusing it would refuse a real surname like Van Dyke)
    user.needs_review = needs_review(user.username)

Not on PyPI yet: from a clone, build the data once (python3 tools/build_data.py) and run with
PYTHONPATH=python.
"""
from django.core.exceptions import ValidationError
from slurguard import create_guard

# max_length: the field's real limit, so that no input can cost more
_guard = create_guard('standard', reserved=True, max_length=30)


def validate_public_name(value):
    result = _guard.check(value)
    if result['verdict'] == 'refuse':
        raise ValidationError(_guard.message(result, 'en'), code='slurguard')


def needs_review(value):
    """True when the name is held for a person: create the account, queue it for moderation."""
    return _guard.check(value)['verdict'] == 'review'
