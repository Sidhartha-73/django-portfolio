import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

logger = logging.getLogger(__name__)


def notify_owner(message):
    if not settings.CONTACT_NOTIFY_TO or message.notified_at:
        return False

    email = EmailMessage(
        subject=f"Portfolio contact #{message.pk}",
        body=(
            f"From: {message.name} <{message.email}>\n"
            f"Subject: {message.subject}\n\n{message.message}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.CONTACT_NOTIFY_TO],
        reply_to=[message.email],
    )
    try:
        sent = email.send(using="default")
    except (OSError, ValueError) as error:
        # SMTP errors can contain private addresses or responses from the relay.
        logger.warning("Contact #%s notification failed (%s)", message.pk, type(error).__name__)
        return False
    if sent:
        message.notified_at = timezone.now()
        message.save(update_fields=["notified_at"])
    return bool(sent)
