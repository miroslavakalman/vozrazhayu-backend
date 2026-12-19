from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError

from apps.content.workflow import Role

ROLE_PERMISSIONS = {
    Role.AUTHOR: {
        "add_act",
        "change_act",
        "view_act",
        "add_argument",
        "change_argument",
        "view_argument",
        "view_auditlog",
    },
    Role.TONE_EDITOR: {
        "change_act",
        "view_act",
        "add_argument",
        "change_argument",
        "view_argument",
        "view_auditlog",
    },
    Role.LAWYER: {
        "change_act",
        "view_act",
        "add_argument",
        "change_argument",
        "view_argument",
        "view_auditlog",
    },
    Role.PUBLISHER: {
        "change_act",
        "view_act",
        "add_argument",
        "change_argument",
        "view_argument",
        "view_auditlog",
    },
    Role.ADMIN: {
        "add_act",
        "change_act",
        "view_act",
        "add_argument",
        "change_argument",
        "view_argument",
        "view_auditlog",
    },
}


class Command(BaseCommand):
    help = "Create the Django groups that represent editorial roles (author, tone_editor, lawyer, publisher, admin)."

    def handle(self, *args, **options):
        for role in Role:
            group, created = Group.objects.get_or_create(name=role.value)
            required_permissions = ROLE_PERMISSIONS[role]
            permissions = list(
                Permission.objects.filter(
                    content_type__app_label="content",
                    codename__in=required_permissions,
                )
            )
            found_permissions = {permission.codename for permission in permissions}
            missing_permissions = required_permissions - found_permissions
            if missing_permissions:
                raise CommandError(
                    "Content permissions are missing. Run `python manage.py migrate` first: "
                    + ", ".join(sorted(missing_permissions))
                )
            group.permissions.add(*permissions)
            self.stdout.write(f"{'created' if created else 'exists '} {role.value}")
