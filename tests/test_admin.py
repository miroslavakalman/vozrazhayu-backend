import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.urls import reverse

from apps.content.models import Act, Argument

pytestmark = pytest.mark.django_db


def test_admin_adds_act_card_with_arguments(client):
    user = get_user_model().objects.create_superuser(
        username="editor",
        email="editor@example.test",
        password="a-strong-password",
    )
    similar = Act.objects.create(slug="related-act", title="Похожий акт")
    client.force_login(user)
    add_url = reverse("admin:content_act_add")

    form_response = client.get(add_url)

    assert form_response.status_code == 200
    assert "Основное" in form_response.content.decode()
    assert "Краткое объяснение" in form_response.content.decode()
    assert "Этап законопроекта" in form_response.content.decode()
    assert "Похожие акты" in form_response.content.decode()
    assert "Аргументы" in form_response.content.decode()

    response = client.post(
        add_url,
        {
            "slug": "new-draft-act",
            "title": "Новый проект",
            "kind": Act.KindChoices.DISCUSSED,
            "topic": "Оборона и безопасность",
            "similar_acts": [str(similar.pk)],
            "stage_step": "1",
            "before_after": "[]",
            "money": "[]",
            "roles": "[]",
            "destination": "{}",
            "sources": "[]",
            "check_1": "",
            "check_2": "",
            "check_3": "",
            "check_4": "",
            "check_5": "",
            "check_6": "",
            "check_7": "",
            "check_8": "",
            "due": "",
            "note": "",
            "_save": "Сохранить",
            "arguments-TOTAL_FORMS": "1",
            "arguments-INITIAL_FORMS": "0",
            "arguments-MIN_NUM_FORMS": "0",
            "arguments-MAX_NUM_FORMS": "1000",
            "arguments-0-position": "0",
            "arguments-0-title": "Проверить предложение",
            "arguments-0-plain_text": "Пояснение простыми словами",
            "arguments-0-letter_text": "Прошу учесть",
            "arguments-0-basis": "Пункт 1 проекта",
        },
    )

    assert response.status_code == 302
    act = Act.objects.get(slug="new-draft-act")
    assert act.stage == "draft"
    assert act.stage_step == 1
    assert act.topic == "Оборона и безопасность"
    assert list(act.similar_acts.values_list("slug", flat=True)) == ["related-act"]
    assert list(act.arguments.values_list("title", flat=True)) == ["Проверить предложение"]
    assert Argument.objects.filter(act=act).count() == 1


def test_seeded_author_can_add_an_act_from_admin(client):
    call_command("seed_roles", stdout=None)
    author_group = Group.objects.get(name="author")
    author = get_user_model().objects.create_user(
        username="author",
        password="a-strong-password",
        is_staff=True,
    )
    author.groups.add(author_group)
    assert author.has_perm("content.add_act")
    assert author.has_perm("content.add_argument")
    assert not author.has_perm("content.delete_act")
    client.force_login(author)

    response = client.get(reverse("admin:content_act_add"))

    assert response.status_code == 200


def test_act_admin_excludes_self_from_similar_act_choices(client):
    user = get_user_model().objects.create_superuser(
        username="editor",
        email="editor@example.test",
        password="a-strong-password",
    )
    act = Act.objects.create(slug="act", title="Текущий акт")
    similar = Act.objects.create(slug="similar", title="Похожий акт")
    client.force_login(user)

    response = client.get(reverse("admin:content_act_change", args=[act.pk]))

    assert response.status_code == 200
    similar_acts = response.context["adminform"].form.fields["similar_acts"].queryset
    assert list(similar_acts) == [similar]
