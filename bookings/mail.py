"""An email backend for a live site without Gmail details. It sends nothing and prints nothing.

Every email then shows as failed in the admin, so staff know to call the customer.
"""

from django.core.mail.backends.base import BaseEmailBackend


class EmailNotSetUp(Exception):
    pass


class NotSetUpBackend(BaseEmailBackend):
    def open(self):
        raise EmailNotSetUp("Sending emails is not set up. Fill in EMAIL_HOST_USER and EMAIL_HOST_PASSWORD in .env.")

    def send_messages(self, email_messages):
        self.open()
