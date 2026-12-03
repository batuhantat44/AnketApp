from django import forms
from django.db import transaction

from .models import Option, Poll

MIN_OPTIONS = 2
MAX_OPTIONS = 4
MAX_OPTION_LENGTH = 100


class PollForm(forms.Form):
    question = forms.CharField(label="Soru", max_length=200)

    def __init__(self, data=None, *args, **kwargs):
        super().__init__(data, *args, **kwargs)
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
        poll = Poll.objects.create(author=author, question=self.cleaned_data["question"])
        Option.objects.bulk_create(
            Option(poll=poll, text=text, order=index) for index, text in enumerate(self.options)
        )
        return poll
