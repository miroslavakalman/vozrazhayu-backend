from django.db import models


class JoinCounter(models.Model):
    """Aggregate only. One number per act; nothing about who joined."""

    act = models.OneToOneField("content.Act", on_delete=models.CASCADE, related_name="join_counter")
    count = models.PositiveBigIntegerField(default=0)


class Reminder(models.Model):
    """OPTIONAL email reminder about the agency's answer. Not wired to any endpoint yet (sprint 2).

    Personal data. Requirements before it is switched on: operator registered, consent text approved by the
    lawyer, double opt-in, encryption of `email` at application level (see docs/adr/003, TODO), automatic deletion.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Ждёт подтверждения"
        ACTIVE = "active", "Подтверждено"
        SENT = "sent", "Отправлено"
        CANCELLED = "cancelled", "Отменено"

    email = models.TextField()  # TODO(ADR-003): encrypt at application level
    act = models.ForeignKey("content.Act", on_delete=models.CASCADE)
    sent_on = models.DateField(help_text="Date the person sent the letter; used to compute the answer deadline")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    confirm_token_hash = models.CharField(max_length=64, blank=True)
    unsubscribe_token_hash = models.CharField(max_length=64, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    delete_after = models.DateField(help_text="Hard deletion date, set on creation")
    created_at = models.DateTimeField(auto_now_add=True)


class ConsentRecord(models.Model):
    """Separate, versioned consent to processing the email for reminders only."""

    reminder = models.ForeignKey(Reminder, on_delete=models.CASCADE, related_name="consents")
    text_version = models.CharField(max_length=32)
    given_at = models.DateTimeField(auto_now_add=True)
