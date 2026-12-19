"""Editorial workflow rules. Framework-free on purpose: no Django imports here.

Everything that decides "may this act move to that stage?" lives in this file,
so it can be tested with the standard library alone (python -m unittest).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum


class Stage(str, Enum):
    DRAFT = "draft"
    TONE_REVIEW = "tone_review"
    LEGAL_REVIEW = "legal_review"
    READY = "ready"
    PUBLISHED = "published"


STAGE_ORDER = [Stage.DRAFT, Stage.TONE_REVIEW, Stage.LEGAL_REVIEW, Stage.READY, Stage.PUBLISHED]


class Role(str, Enum):
    AUTHOR = "author"
    TONE_EDITOR = "tone_editor"
    LAWYER = "lawyer"
    PUBLISHER = "publisher"
    ADMIN = "admin"


class Kind(str, Enum):
    DISCUSSED = "discussed"  # can still be influenced: shows the "Возражаю" button
    ENACTED = "enacted"      # already in force: explanation only, no button, no arguments


# The 8-point checklist from the analysis template (order matters: index = check number - 1).
CHECKLIST = (
    "Факты и цифры взяты из первоисточника, указана дата сверки",
    "Нет оценок, ярлыков и призывов, кроме обращения в установленном порядке",
    "Заполнен блок «Что мы не знаем»",
    "«Было / Станет» построен парами со ссылками на статьи",
    "Заголовок понятен без знания закона",
    "Нет обещаний результата",
    "Для принятых актов нет кнопки «Возражаю» и блока аргументов",
    "Юрист проверил аргументы, адресата и «Что можно сделать»",
)
ENACTED_ONLY_CHECK = 6  # zero-based index of check 7: not applicable to discussed acts

# Tunable policy (move to settings once the team agrees on the numbers).
MIN_ARGUMENTS = 3
MAX_ARGUMENTS = 7
MAX_SOURCE_AGE_DAYS = 7

# Who may move an act FORWARD out of a stage.
FORWARD_ROLES = {
    Stage.DRAFT: {Role.AUTHOR, Role.ADMIN},
    Stage.TONE_REVIEW: {Role.TONE_EDITOR, Role.ADMIN},
    Stage.LEGAL_REVIEW: {Role.LAWYER, Role.ADMIN},
    Stage.READY: {Role.PUBLISHER, Role.ADMIN},
}
# Who may send an act BACK out of a stage (reviewers of that stage; publisher may withdraw).
BACK_ROLES = {
    Stage.TONE_REVIEW: {Role.TONE_EDITOR, Role.ADMIN},
    Stage.LEGAL_REVIEW: {Role.LAWYER, Role.ADMIN},
    Stage.READY: {Role.PUBLISHER, Role.LAWYER, Role.ADMIN},
    Stage.PUBLISHED: {Role.PUBLISHER, Role.ADMIN},
}


@dataclass(frozen=True)
class ActSnapshot:
    """Plain data the rules need. Built from the ORM object by services.snapshot_for()."""

    kind: Kind
    title: str
    lead: str
    tldr: tuple  # (what, who, next)
    unknowns: str
    source_url: str
    source_checked_at: date | None
    checks: tuple  # 8 booleans
    arguments_count: int
    destination_filled: bool


def checklist_errors(s: ActSnapshot) -> list[str]:
    errors = []
    for i, text in enumerate(CHECKLIST):
        if i == ENACTED_ONLY_CHECK and s.kind == Kind.DISCUSSED:
            continue
        if len(s.checks) != len(CHECKLIST) or not s.checks[i]:
            errors.append(f"Не закрыт пункт {i + 1} чек-листа: {text}")
    return errors


def content_errors(s: ActSnapshot) -> list[str]:
    errors = []
    if not s.title.strip():
        errors.append("Нет заголовка")
    if not s.lead.strip():
        errors.append("Нет лида")
    if len(s.tldr) != 3 or not all(part.strip() for part in s.tldr):
        errors.append("Блок «За 30 секунд» заполнен не полностью (нужны три части)")
    if not s.unknowns.strip():
        errors.append("Блок «Что мы не знаем» пуст: он обязателен")
    if not s.source_url.strip():
        errors.append("Не указан первоисточник")
    if s.source_checked_at is None:
        errors.append("Не указана дата сверки с первоисточником")
    return errors


def argument_errors(s: ActSnapshot) -> list[str]:
    if s.kind == Kind.ENACTED:
        return ["У принятого акта не должно быть аргументов и кнопки «Возражаю»"] if s.arguments_count else []
    errors = []
    if not MIN_ARGUMENTS <= s.arguments_count <= MAX_ARGUMENTS:
        errors.append(f"Аргументов должно быть от {MIN_ARGUMENTS} до {MAX_ARGUMENTS}, сейчас {s.arguments_count}")
    if not s.destination_filled:
        errors.append("Не указан адресат и канал отправки")
    return errors


def freshness_errors(s: ActSnapshot, today: date) -> list[str]:
    if s.source_checked_at is None:
        return []
    age = (today - s.source_checked_at).days
    if age > MAX_SOURCE_AGE_DAYS:
        return [f"Сверка с первоисточником устарела ({age} дн.), перепроверьте перед публикацией"]
    return []


def validate_transition(
    s: ActSnapshot,
    current: Stage,
    target: Stage,
    roles: set,
    comment: str = "",
    today: date | None = None,
) -> list[str]:
    """Return a list of human-readable reasons the move is NOT allowed (empty list = allowed)."""
    today = today or date.today()
    step = STAGE_ORDER.index(target) - STAGE_ORDER.index(current)
    if abs(step) != 1:
        return ["Переход возможен только на соседний этап"]

    if step < 0:  # sending back
        if not roles & BACK_ROLES.get(current, set()):
            return ["У вашей роли нет права вернуть акт с этого этапа"]
        if not comment.strip():
            return ["При возврате нужен комментарий: что исправить"]
        return []

    if not roles & FORWARD_ROLES.get(current, set()):
        return ["У вашей роли нет права передать акт дальше с этого этапа"]

    errors: list[str] = []
    if target in (Stage.TONE_REVIEW, Stage.LEGAL_REVIEW, Stage.READY, Stage.PUBLISHED):
        errors += content_errors(s)
    if target in (Stage.READY, Stage.PUBLISHED):
        errors += argument_errors(s)
        errors += checklist_errors(s)
    if target == Stage.PUBLISHED:
        errors += freshness_errors(s, today)
    return errors
