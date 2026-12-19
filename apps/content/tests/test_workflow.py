"""Pure-Python tests of the editorial rules. Run: python -m unittest apps.content.tests.test_workflow"""
import unittest
from dataclasses import replace
from datetime import date, timedelta

from apps.content.workflow import (
    ActSnapshot, Kind, Role, Stage, validate_transition,
)

TODAY = date(2026, 11, 22)


def snap(**kw):
    base = dict(
        kind=Kind.DISCUSSED, title="Заголовок", lead="Лид", tldr=("a", "b", "c"),
        unknowns="Не знаем срок вступления в силу", source_url="https://example.org/act",
        source_checked_at=TODAY, checks=(True,) * 8, arguments_count=4, destination_filled=True,
    )
    base.update(kw)
    return ActSnapshot(**base)


def check(s, cur, tgt, roles, comment=""):
    return validate_transition(s, cur, tgt, set(roles), comment, TODAY)


class ForwardRules(unittest.TestCase):
    def test_happy_path(self):
        s = snap()
        self.assertEqual(check(s, Stage.DRAFT, Stage.TONE_REVIEW, [Role.AUTHOR]), [])
        self.assertEqual(check(s, Stage.TONE_REVIEW, Stage.LEGAL_REVIEW, [Role.TONE_EDITOR]), [])
        self.assertEqual(check(s, Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]), [])
        self.assertEqual(check(s, Stage.READY, Stage.PUBLISHED, [Role.PUBLISHER]), [])

    def test_wrong_role_is_rejected(self):
        self.assertTrue(check(snap(), Stage.DRAFT, Stage.TONE_REVIEW, [Role.LAWYER]))
        self.assertTrue(check(snap(), Stage.READY, Stage.PUBLISHED, [Role.AUTHOR]))

    def test_admin_may_move_but_not_skip_stages(self):
        self.assertEqual(check(snap(), Stage.DRAFT, Stage.TONE_REVIEW, [Role.ADMIN]), [])
        self.assertTrue(check(snap(), Stage.DRAFT, Stage.LEGAL_REVIEW, [Role.ADMIN]))
        self.assertTrue(check(snap(), Stage.DRAFT, Stage.PUBLISHED, [Role.ADMIN]))

    def test_empty_unknowns_blocks_every_forward_move(self):
        s = snap(unknowns="  ")
        for cur, tgt, role in [
            (Stage.DRAFT, Stage.TONE_REVIEW, Role.AUTHOR),
            (Stage.TONE_REVIEW, Stage.LEGAL_REVIEW, Role.TONE_EDITOR),
            (Stage.LEGAL_REVIEW, Stage.READY, Role.LAWYER),
            (Stage.READY, Stage.PUBLISHED, Role.PUBLISHER),
        ]:
            errors = check(s, cur, tgt, [role])
            self.assertTrue(any("Что мы не знаем" in e for e in errors), (cur, errors))

    def test_missing_source_check_date_blocks(self):
        errors = check(snap(source_checked_at=None), Stage.DRAFT, Stage.TONE_REVIEW, [Role.AUTHOR])
        self.assertTrue(any("сверки" in e for e in errors))

    def test_incomplete_checklist_blocks_ready_and_publish(self):
        s = snap(checks=(True,) * 7 + (False,))
        self.assertTrue(check(s, Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]))
        self.assertTrue(check(s, Stage.READY, Stage.PUBLISHED, [Role.PUBLISHER]))

    def test_checklist_not_required_before_ready(self):
        s = snap(checks=(False,) * 8)
        self.assertEqual(check(s, Stage.TONE_REVIEW, Stage.LEGAL_REVIEW, [Role.TONE_EDITOR]), [])

    def test_check_7_is_not_required_for_discussed_acts(self):
        checks = (True,) * 6 + (False,) + (True,)
        self.assertEqual(check(snap(checks=checks), Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]), [])

    def test_check_7_is_required_for_enacted_acts(self):
        checks = (True,) * 6 + (False,) + (True,)
        s = snap(kind=Kind.ENACTED, checks=checks, arguments_count=0)
        self.assertTrue(check(s, Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]))

    def test_enacted_act_cannot_have_arguments(self):
        s = snap(kind=Kind.ENACTED, arguments_count=3)
        errors = check(s, Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER])
        self.assertTrue(any("не должно быть аргументов" in e for e in errors))

    def test_discussed_act_needs_between_3_and_7_arguments(self):
        self.assertTrue(check(snap(arguments_count=2), Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]))
        self.assertTrue(check(snap(arguments_count=8), Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]))
        self.assertEqual(check(snap(arguments_count=7), Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]), [])

    def test_discussed_act_needs_destination(self):
        errors = check(snap(destination_filled=False), Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER])
        self.assertTrue(any("адресат" in e.lower() for e in errors))

    def test_stale_source_check_blocks_publication_only(self):
        old = snap(source_checked_at=TODAY - timedelta(days=8))
        self.assertEqual(check(old, Stage.LEGAL_REVIEW, Stage.READY, [Role.LAWYER]), [])
        self.assertTrue(check(old, Stage.READY, Stage.PUBLISHED, [Role.PUBLISHER]))
        fresh = snap(source_checked_at=TODAY - timedelta(days=7))
        self.assertEqual(check(fresh, Stage.READY, Stage.PUBLISHED, [Role.PUBLISHER]), [])


class BackwardRules(unittest.TestCase):
    def test_back_requires_comment(self):
        self.assertTrue(check(snap(), Stage.LEGAL_REVIEW, Stage.TONE_REVIEW, [Role.LAWYER]))
        self.assertTrue(check(snap(), Stage.LEGAL_REVIEW, Stage.TONE_REVIEW, [Role.LAWYER], "   "))
        self.assertEqual(check(snap(), Stage.LEGAL_REVIEW, Stage.TONE_REVIEW, [Role.LAWYER], "Уточнить сумму"), [])

    def test_back_requires_reviewer_role(self):
        self.assertTrue(check(snap(), Stage.LEGAL_REVIEW, Stage.TONE_REVIEW, [Role.AUTHOR], "нет"))

    def test_only_publisher_or_admin_can_withdraw_published(self):
        self.assertEqual(check(snap(), Stage.PUBLISHED, Stage.READY, [Role.PUBLISHER], "Ошибка в сумме"), [])
        self.assertTrue(check(snap(), Stage.PUBLISHED, Stage.READY, [Role.LAWYER], "Ошибка"))


if __name__ == "__main__":
    unittest.main()
