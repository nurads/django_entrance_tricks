from typing import Any

from django.core.management import BaseCommand, CommandError
from django.core.management.base import CommandParser

from bot.bot import bot


class Command(BaseCommand):
    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--bot", type=int)

    def handle(self, *args: Any, **options: Any):
        bot.remove_webhook()
