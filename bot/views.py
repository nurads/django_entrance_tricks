import json

import telebot
from django.http.response import JsonResponse
from django.shortcuts import render

# Create your views here.
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .bot import bot


@require_http_methods(["POST"])
@csrf_exempt
def webhook(request, *args, **kwargs):
    data = request.body
    update = telebot.types.Update.de_json(json.loads(data))
    bot.process_new_updates([update])
    return JsonResponse("Ok", safe=False)


def test(request):
    return JsonResponse("Bot Deployed Succesfully on /bot/", safe=False)
