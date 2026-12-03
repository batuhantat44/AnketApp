from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import MAX_OPTIONS, MIN_OPTIONS, PollForm
from .models import Poll

POLLS_PER_PAGE = 10


def poll_queryset():
    # Count ile gruplanan sorgularda Meta.ordering uygulanmaz, o yüzden sıralama açıkça verilir.
    return (
        Poll.objects.select_related("author")
        .annotate(option_count=Count("options", distinct=True), vote_count=Count("votes", distinct=True))
        .order_by("-created_at", "-id")
    )


def paginate(request, queryset):
    return Paginator(queryset, POLLS_PER_PAGE).get_page(request.GET.get("page"))


def home(request):
    page = paginate(request, poll_queryset())
    return render(request, "polls/home.html", {"page": page})


def poll_detail(request, pk):
    poll = get_object_or_404(Poll.objects.select_related("author"), pk=pk)
    return render(request, "polls/detail.html", {"poll": poll, "options": poll.options.all()})


@login_required
def poll_new(request):
    form = PollForm(request.POST if request.method == "POST" else None, author=request.user)
    if request.method == "POST" and form.is_valid():
        poll = form.save(request.user)
        return redirect("poll_detail", pk=poll.pk)
    context = {"form": form, "min_options": MIN_OPTIONS, "max_options": MAX_OPTIONS}
    return render(request, "polls/new.html", context)


@login_required
def my_polls(request):
    page = paginate(request, poll_queryset().filter(author=request.user))
    return render(request, "polls/me.html", {"page": page})


@login_required
@require_POST
def poll_delete(request, pk):
    poll = get_object_or_404(Poll, pk=pk, author=request.user)
    poll.delete()
    messages.success(request, "Anket silindi.")
    return redirect("my_polls")


@login_required
@require_POST
def poll_close(request, pk):
    poll = get_object_or_404(Poll, pk=pk, author=request.user)
    poll.is_active = False
    poll.save(update_fields=["is_active"])
    messages.success(request, "Anket kapatıldı.")
    return redirect("poll_detail", pk=poll.pk)
