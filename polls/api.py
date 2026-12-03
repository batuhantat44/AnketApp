import json

from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .models import Option, Poll, Vote


def error(message, status):
    return JsonResponse({"error": message}, status=status)


def voter_filter(request):
    """Mevcut ziyaretçinin oyunu bulmak için filtre; oy veremeyecekse None döner."""
    if request.user.is_authenticated:
        return {"user": request.user}
    if request.session.session_key:
        return {"session_key": request.session.session_key}
    return None


def find_vote(request, poll):
    voter = voter_filter(request)
    if voter is None:
        return None
    return Vote.objects.filter(poll=poll, **voter).first()


def split_percents(counts):
    """Yüzdeleri tam sayıya yuvarlar; toplam (oy varsa) tam 100 olur."""
    total = sum(counts)
    if total == 0:
        return [0] * len(counts)
    exact = [count * 100 / total for count in counts]
    percents = [int(value) for value in exact]
    by_remainder = sorted(range(len(counts)), key=lambda i: exact[i] - percents[i], reverse=True)
    for i in by_remainder[: 100 - sum(percents)]:
        percents[i] += 1
    return percents


def results_payload(request, poll):
    options = list(poll.options.annotate(count=Count("votes")))
    counts = [option.count for option in options]
    vote = find_vote(request, poll)
    return {
        "total": sum(counts),
        "open": poll.is_open,
        "my_vote": vote.option_id if vote else None,
        "options": [
            {"id": option.id, "text": option.text, "count": option.count, "percent": percent}
            for option, percent in zip(options, split_percents(counts))
        ],
    }


def parse_option_id(request):
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return None
    option_id = data.get("option_id") if isinstance(data, dict) else None
    if isinstance(option_id, bool) or not isinstance(option_id, int):
        return None
    return option_id


def wants_change(request):
    """İstek gövdesinde {"change": true} varsa mevcut oy değiştirilir."""
    try:
        return json.loads(request.body).get("change") is True
    except (ValueError, UnicodeDecodeError, AttributeError):
        return False


@require_GET
def poll_results(request, pk):
    try:
        poll = Poll.objects.get(pk=pk)
    except Poll.DoesNotExist:
        return error("Anket bulunamadı.", 404)
    return JsonResponse(results_payload(request, poll))


@require_POST
def poll_vote(request, pk):
    try:
        poll = Poll.objects.get(pk=pk)
    except Poll.DoesNotExist:
        return error("Anket bulunamadı.", 404)
    if not poll.is_open:
        return error("Bu anket kapalı.", 403)

    option_id = parse_option_id(request)
    if option_id is None:
        return error("Geçersiz istek: option_id gerekli.", 400)
    option = Option.objects.filter(pk=option_id, poll=poll).first()
    if option is None:
        return error("Seçenek bu ankete ait değil.", 400)

    if not request.user.is_authenticated and not request.session.session_key:
        request.session.create()
    voter = voter_filter(request)
    existing = Vote.objects.filter(poll=poll, **voter).first()
    if existing and wants_change(request):
        existing.option = option
        existing.save(update_fields=["option"])
        return JsonResponse(results_payload(request, poll))
    if existing:
        return error("Bu ankette zaten oy kullandın.", 409)

    try:
        with transaction.atomic():
            Vote.objects.create(poll=poll, option=option, **voter)
    except IntegrityError:
        return error("Bu ankette zaten oy kullandın.", 409)

    return JsonResponse(results_payload(request, poll), status=201)
