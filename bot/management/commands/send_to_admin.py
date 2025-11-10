from typing import Any

from django.core.management import BaseCommand, CommandError
from django.core.management.base import CommandParser

from bot.bot import bot
from bot.models import Contact


class Command(BaseCommand):

    def handle(self, *args: Any, **options: Any):
        admins = Contact.objects.filter(is_admin=True).all()
        for admin in admins:
            bot.send_message(admin.chat_id, "Hello, admin!")
