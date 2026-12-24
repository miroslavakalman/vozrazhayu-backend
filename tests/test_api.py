"""Django-level tests (pytest-django). NOT RUN by the author: no Django available offline. Run: pytest"""
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

from apps.content.models import Act, Argument, AuditLog
from apps.content.services import TransitionError, transition

pytestmark = pytest.mark.django_db


def make_act(**kw):
    data = dict(slug="a", title="T", lead="L", tldr_what="a", tldr_who="b", tldr_next="c", unknowns="u",
                source_url="https://example.org", source_checked_at="2026-12-05", kind="discussed",
                destination={"addressee": "X", "channel": "Y"})
    data.update(kw)
    return Act.objects.create(**data)


def user_with_role(role):
    user = get_user_model().objects.create_user(username=role, password="x")
    user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


def test_api_lists_only_published_acts():
    make_act(slug="draft")
    make_act(slug="pub", stage="published")
    res = APIClient().get("/api/v1/acts/")
    assert [a["slug"] for a in res.json()] == ["pub"]


def test_public_api_returns_admin_selected_stage_step():
    make_act(slug="pub", stage="published", stage_step=1)

    res = APIClient().get("/api/v1/acts/pub/")

    assert res.json()["stage_step"] == 1


def test_join_increments_counter_for_discussed_act():
    make_act(slug="pub", stage="published")
    client = APIClient()
    assert client.post("/api/v1/acts/pub/join/").json()["join_count"] == 1
    assert client.post("/api/v1/acts/pub/join/").json()["join_count"] == 2


def test_join_rejected_for_enacted_act():
    make_act(slug="old", stage="published", kind="enacted")
    assert APIClient().post("/api/v1/acts/old/join/").status_code == 400


def test_enacted_act_hides_arguments():
    act = make_act(slug="old", stage="published", kind="enacted")
    Argument.objects.create(act=act, title="t", plain_text="p", letter_text="l", basis="b")
    assert APIClient().get("/api/v1/acts/old/").json()["arguments"] == []


def test_transition_writes_audit_log_and_blocks_without_checklist():
    act = make_act(stage="legal_review")
    for i in range(1, 4):
        Argument.objects.create(act=act, title=str(i), plain_text="p", letter_text="l", basis="b")
    lawyer = user_with_role("lawyer")
    with pytest.raises(TransitionError):
        transition(act, "ready", lawyer)  # checklist not closed
    for i in range(1, 9):
        setattr(act, f"check_{i}", True)
    act.save()
    transition(act, "ready", lawyer)
    assert AuditLog.objects.filter(act=act, to_stage="ready").count() == 1


def test_audit_log_is_append_only():
    act = make_act()
    log = AuditLog.objects.create(act=act, from_stage="draft", to_stage="tone_review")
    with pytest.raises(RuntimeError):
        log.delete()
