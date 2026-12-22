"""
What the Super Admin can do to an account, with the rules from Phase 2 (manage-users.js).
The views only show the buttons that make sense; these functions check every rule again, so a
request sent by hand can't get around them.

  * Never your own account and never another Super Admin.
  * Pending admin request  -> Approve (becomes Active) or Reject (the request is deleted).
  * Active account         -> change role (user <-> admin), Deactivate, or Delete.
  * Deactivated account    -> Reactivate or Delete.
  * When an admin is demoted or deleted, their movies are handed over to the Super Admin,
    so no movie is ever left without an owner.

Each function returns the message to show, or raises NotAllowed with the reason.
"""
from django.db import transaction

from movies.models import Movie

from .models import User

ROLE_LABELS = dict(User.Role.choices)
# Which status changes are allowed from each status.
NEXT_STATUS = {
    User.Status.PENDING: [User.Status.ACTIVE],
    User.Status.ACTIVE: [User.Status.DEACTIVATED],
    User.Status.DEACTIVATED: [User.Status.ACTIVE],
}


class NotAllowed(Exception):
    pass


def plural(n, word):
    return f'{n} {word}{"" if n == 1 else "s"}'


def is_protected(actor, account):
    return account.pk == actor.pk or account.role == User.Role.SUPERADMIN


def check_target(actor, account):
    if not actor.is_superadmin:
        raise NotAllowed('Only the Super Admin can manage accounts.')
    if is_protected(actor, account):
        raise NotAllowed('That account is protected and cannot be changed here.')


def hand_over_movies(account, to):
    """Gives every movie `account` added to `to`. Returns how many moved."""
    return Movie.objects.filter(created_by=account).update(created_by=to)


def handed_over_text(n):
    return f' {plural(n, "movie")} handed over to you.' if n else ''


@transaction.atomic
def change_role(actor, account, role):
    check_target(actor, account)
    if role not in (User.Role.USER, User.Role.ADMIN):
        raise NotAllowed('Choose User or Administrator.')
    if account.status != User.Status.ACTIVE:
        raise NotAllowed('Only active accounts can change role.')
    if account.role == role:
        raise NotAllowed(f'{account.username} is already {ROLE_LABELS[role]}.')
    moved = hand_over_movies(account, actor) if account.role == User.Role.ADMIN else 0
    account.role = role
    account.save(update_fields=['role'])
    return f'{account.username} is now {ROLE_LABELS[role]}.{handed_over_text(moved)}'


def set_status(actor, account, status):
    check_target(actor, account)
    if status not in NEXT_STATUS.get(account.status, []):
        raise NotAllowed('That status change is not allowed.')
    was = account.status
    account.status = status
    account.save(update_fields=['status'])
    if was == User.Status.PENDING:
        return f'{account.username}’s admin request was approved. They can log in now.'
    if status == User.Status.ACTIVE:
        return f'{account.username} was reactivated.'
    return f'{account.username} was deactivated and can no longer log in.'


@transaction.atomic
def delete_account(actor, account):
    check_target(actor, account)
    name, was_request = account.username, account.status == User.Status.PENDING
    moved = hand_over_movies(account, actor)
    reviews = account.reviews.count()
    account.delete()  # their reviews go with it (on_delete=CASCADE)
    if was_request:
        return f'{name}’s admin request was rejected and removed.'
    return f'Deleted {name} and {plural(reviews, "review")}.{handed_over_text(moved)}'
