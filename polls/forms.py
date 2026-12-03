from datetime import timedelta

from django import forms
from django.db import transaction
from django.utils import timezone

from .models import Option, Poll

MIN_OPTIONS = 2
MAX_OPTIONS = 4
MAX_OPTION_LENGTH = 100
DAILY_POLL_LIMIT = 5

DURATION_CHOICES = [
    ("", "Süresiz"),
    ("1h", "1 saat"),
    ("1d", "1 gün"),
    ("7d", "7 gün"),
]
DURATIONS = {"1h": timedelta(hours=1), "1d": timedelta(days=1), "7d": timedelta(days=7)}


class PollForm(forms.Form):
    question = forms.CharField(label="Soru", max_length=200)
    duration = forms.ChoiceField(label="Süre", choices=DURATION_CHOICES, required=False)

    def __init__(self, data=None, *args, author=None, **kwargs):
        super().__init__(data, *args, **kwargs)
        self.author = author
        if data is None:
            self.options = [""] * MIN_OPTIONS
        else:
            self.options = [text.strip() for text in data.getlist("options")]

    def clean_question(self):
        question = self.cleaned_data["question"].strip()
        if not question:
            raise forms.ValidationError("Soru boş olamaz.")
        return question

    def clean(self):
        cleaned = super().clean()
        if self.author is not None:
            since = timezone.now() - timedelta(days=1)
            if Poll.objects.filter(author=self.author, created_at__gte=since).count() >= DAILY_POLL_LIMIT:
                self.add_error(None, f"Günde en fazla {DAILY_POLL_LIMIT} anket açabilirsin.")
                return cleaned
        options = self.options
        if not MIN_OPTIONS <= len(options) <= MAX_OPTIONS:
            self.add_error(None, f"Anketin {MIN_OPTIONS} ile {MAX_OPTIONS} arasında seçeneği olmalı.")
        elif any(not text for text in options):
            self.add_error(None, "Seçenekler boş olamaz.")
        elif any(len(text) > MAX_OPTION_LENGTH for text in options):
            self.add_error(None, f"Her seçenek en fazla {MAX_OPTION_LENGTH} karakter olabilir.")
        elif len({text.casefold() for text in options}) != len(options):
            self.add_error(None, "Aynı metne sahip iki seçenek olamaz.")
        return cleaned

    @transaction.atomic
    def save(self, author):
        delta = DURATIONS.get(self.cleaned_data.get("duration"))
        poll = Poll.objects.create(
            author=author,
            question=self.cleaned_data["question"],
            closes_at=timezone.now() + delta if delta else None,
        )
        Option.objects.bulk_create(
            Option(poll=poll, text=text, order=index) for index, text in enumerate(self.options)
        )
        return poll
