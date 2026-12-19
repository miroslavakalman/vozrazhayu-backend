from datetime import date

from django.db import transaction
from django.utils import timezone

from .models import Act, AuditLog
from .workflow import ActSnapshot, Kind, Role, Stage, validate_transition


class TransitionError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def roles_for(user) -> set:
    """Superusers act as ADMIN; everyone else gets roles from Django groups named like the Role values."""
    if getattr(user, "is_superuser", False):
        return {Role.ADMIN}
    names = set(user.groups.values_list("name", flat=True))
    return {Role(n) for n in names if n in {r.value for r in Role}}


def snapshot_for(act: Act) -> ActSnapshot:
    return ActSnapshot(
        kind=Kind(act.kind),
        title=act.title,
        lead=act.lead,
        tldr=(act.tldr_what, act.tldr_who, act.tldr_next),
        unknowns=act.unknowns,
        source_url=act.source_url,
        source_checked_at=act.source_checked_at,
        checks=act.checks,
        arguments_count=act.arguments.count(),
        destination_filled=bool(act.destination.get("addressee") and act.destination.get("channel")),
    )


@transaction.atomic
def transition(act: Act, target: str, user, comment: str = "") -> Act:
    """Move an act one stage forward/back if the rules allow it. Raises TransitionError otherwise."""
    act = Act.objects.select_for_update().get(pk=act.pk)
    current = Stage(act.stage)
    errors = validate_transition(snapshot_for(act), current, Stage(target), roles_for(user), comment, date.today())
    if errors:
        raise TransitionError(errors)
    act.stage = target
    act.stage_date = date.today()
    if target == Stage.PUBLISHED.value:
        act.published_at = timezone.now()
    elif current == Stage.PUBLISHED:
        act.published_at = None
    act.save()
    AuditLog.objects.create(act=act, actor=user, from_stage=current.value, to_stage=target, comment=comment)
    return act
