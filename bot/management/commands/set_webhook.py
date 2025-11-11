from typing import Any

from django.conf import settings
from django.core.management import BaseCommand, CommandError
from django.core.management.base import CommandParser

from bot.bot import bot


class Command(BaseCommand):

    def handle(self, *args: Any, **options: Any):
        bot.remove_webhook()
        tt = bot.set_webhook(settings.BOT_WEBHOOK_URL)
        print(tt)
