import json
from io import StringIO

import pytest
from django.core.management import call_command

from apps.content.models import Act
from apps.registry.models import Agency
from apps.registry.services import compute_rating

pytestmark = pytest.mark.django_db


def test_rating_includes_agency_without_conclusions_as_zero():
    Agency.objects.create(name="Test Agency", slug="test-agency")

    assert compute_rating() == [
        {
            "agency": "Test Agency",
            "slug": "test-agency",
            "positive": 0,
            "negative": 0,
            "total": 0,
            "positive_share": 0,
            "few_data": True,
        }
    ]


def test_static_export_writes_published_acts_and_real_rating(tmp_path, settings):
    settings.EXPORT_DIR = tmp_path
    Agency.objects.create(name="Test Agency", slug="test-agency")
    (tmp_path / "acts").mkdir()
    (tmp_path / "acts" / "stale-act.json").write_text("{}", encoding="utf-8")
    Act.objects.create(
        slug="draft-act",
        title="Draft act",
        kind=Act.KindChoices.ENACTED,
    )
    Act.objects.create(
        slug="published-act",
        title="Published act",
        kind=Act.KindChoices.ENACTED,
        stage_step=Act.StageStepChoices.IN_FORCE,
        stage=Act.StageChoices.PUBLISHED,
    )

    call_command("export_static", stdout=StringIO())

    assert json.loads((tmp_path / "index.json").read_text(encoding="utf-8")) == [
        {
            "slug": "published-act",
            "title": "Published act",
            "kind": Act.KindChoices.ENACTED,
            "join_count": 0,
        }
    ]
    published_act = json.loads((tmp_path / "acts" / "published-act.json").read_text(encoding="utf-8"))
    assert published_act["stage_step"] == Act.StageStepChoices.IN_FORCE
    assert not (tmp_path / "acts" / "draft-act.json").exists()
    assert not (tmp_path / "acts" / "stale-act.json").exists()
    rating = json.loads((tmp_path / "rating.json").read_text(encoding="utf-8"))
    assert rating["demo"] is False
    assert rating["agencies"][0]["total"] == 0
    assert rating["agencies"][0]["few_data"] is True


def test_static_export_includes_topic_and_published_similar_acts(tmp_path, settings):
    settings.EXPORT_DIR = tmp_path
    act = Act.objects.create(
        slug="published-act",
        title="Published act",
        kind=Act.KindChoices.DISCUSSED,
        topic="Оборона и безопасность",
        stage=Act.StageChoices.PUBLISHED,
    )
    similar = Act.objects.create(
        slug="similar-act",
        title="Similar act",
        kind=Act.KindChoices.ENACTED,
        topic="Оборона",
        stage=Act.StageChoices.PUBLISHED,
    )
    draft = Act.objects.create(
        slug="draft-similar-act",
        title="Draft similar act",
        stage=Act.StageChoices.DRAFT,
    )
    act.similar_acts.add(similar, draft)

    call_command("export_static", stdout=StringIO())

    exported = json.loads((tmp_path / "acts" / "published-act.json").read_text(encoding="utf-8"))
    assert exported["topic"] == "Оборона и безопасность"
    assert [item["slug"] for item in exported["similar_acts"]] == ["similar-act"]
