from datetime import timedelta
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.utils import timezone

from accounts.models import User

from .api import split_percents
from .models import Option, Poll, Vote


def make_poll(author, question="Soru?", options=("A", "B")):
    poll = Poll.objects.create(author=author, question=question)
    for index, text in enumerate(options):
        Option.objects.create(poll=poll, text=text, order=index)
    return poll


class PollCreateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ayse", "ayse@example.com", "Sifre-12345x")

    def post(self, options, question="Spora gitsem mi?"):
        return self.client.post("/poll/new/", {"question": question, "options": options})

    def test_anonymous_redirected_to_login(self):
        response = self.client.get("/poll/new/")
        self.assertRedirects(response, "/login/?next=/poll/new/")

    def test_option_count_must_be_2_to_4(self):
        self.client.force_login(self.user)
        for options in (["A"], ["A", "B", "C", "D", "E"], []):
            self.assertEqual(self.post(options).status_code, 200)
        self.assertEqual(Poll.objects.count(), 0)
        for options in (["A", "B"], ["A", "B", "C"], ["A", "B", "C", "D"]):
            self.assertEqual(self.post(options).status_code, 302)
        self.assertEqual(Poll.objects.count(), 3)

    def test_empty_duplicate_and_blank_question_rejected(self):
        self.client.force_login(self.user)
        self.assertEqual(self.post(["A", "  "]).status_code, 200)
        self.assertEqual(self.post(["Kahve", "kahve"]).status_code, 200)
        self.assertEqual(self.post(["A", "B"], question="   ").status_code, 200)
        self.assertEqual(Poll.objects.count(), 0)

    def test_created_poll_keeps_option_order_and_shows_in_list(self):
        self.client.force_login(self.user)
        response = self.post(["Bir", "İki", "Üç"])
        poll = Poll.objects.get()
        self.assertRedirects(response, f"/poll/{poll.pk}/")
        self.assertEqual([o.text for o in poll.options.all()], ["Bir", "İki", "Üç"])
        self.assertContains(self.client.get("/"), "Spora gitsem mi?")


class PollViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("sahip", "sahip@example.com", "Sifre-12345x")
        self.other = User.objects.create_user("baska", "baska@example.com", "Sifre-12345x")

    def test_list_shows_username_not_email_and_paginates(self):
        for i in range(12):
            make_poll(self.owner, question=f"Anket {i}")
        response = self.client.get("/")
        self.assertEqual(len(response.context["page"]), 10)
        self.assertContains(response, "sahip")
        self.assertNotContains(response, "sahip@example.com")
        self.assertEqual(len(self.client.get("/?page=2").context["page"]), 2)
        self.assertEqual(response.context["page"][0].question, "Anket 11")

    def test_my_polls_requires_login_and_lists_only_own(self):
        make_poll(self.owner, "Benim")
        make_poll(self.other, "Başkasının")
        self.assertEqual(self.client.get("/me/").status_code, 302)
        self.client.force_login(self.owner)
        response = self.client.get("/me/")
        self.assertContains(response, "Benim")
        self.assertNotContains(response, "Başkasının")

    def test_only_owner_can_delete(self):
        poll = make_poll(self.owner)
        url = f"/poll/{poll.pk}/delete/"
        self.assertEqual(self.client.post(url).status_code, 302)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(self.client.post(url), "/me/")
        self.assertFalse(Poll.objects.exists())

    def test_delete_button_only_for_owner(self):
        poll = make_poll(self.owner)
        self.assertNotContains(self.client.get(f"/poll/{poll.pk}/"), "Anketi Sil")
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(f"/poll/{poll.pk}/"), "Anketi Sil")


class VoteApiTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("sahip", "sahip@example.com", "Sifre-12345x")
        self.poll = make_poll(self.owner, options=("A", "B", "C"))
        self.a, self.b, self.c = self.poll.options.all()

    def vote(self, option_id, client=None, poll=None):
        return (client or self.client).post(
            f"/api/poll/{(poll or self.poll).pk}/vote/",
            data={"option_id": option_id},
            content_type="application/json",
        )

    def test_guest_can_vote_once_per_browser(self):
        response = self.vote(self.a.id)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["my_vote"], self.a.id)
        self.assertEqual(self.vote(self.a.id).status_code, 409)
        self.assertEqual(self.vote(self.b.id).status_code, 409)
        self.assertEqual(self.poll.votes.count(), 1)

    def test_other_guest_browser_can_vote(self):
        self.vote(self.a.id)
        self.assertEqual(self.vote(self.b.id, client=Client()).status_code, 201)
        self.assertEqual(self.poll.votes.count(), 2)

    def test_logged_in_user_cannot_vote_twice_from_other_browser(self):
        user = User.objects.create_user("ayse", "ayse@example.com", "Sifre-12345x")
        first, second = Client(), Client()
        first.force_login(user)
        second.force_login(user)
        self.assertEqual(self.vote(self.a.id, client=first).status_code, 201)
        self.assertEqual(self.vote(self.b.id, client=second).status_code, 409)
        self.assertEqual(self.poll.votes.get().user, user)

    def test_invalid_requests(self):
        other = make_poll(self.owner, "Başka")
        foreign = other.options.first()
        self.assertEqual(self.vote(foreign.id).status_code, 400)
        self.assertEqual(self.vote(999999).status_code, 400)
        self.assertEqual(self.vote("1").status_code, 400)
        self.assertEqual(self.vote(True).status_code, 400)
        bad_json = self.client.post(f"/api/poll/{self.poll.pk}/vote/", data="{", content_type="application/json")
        self.assertEqual(bad_json.status_code, 400)
        self.assertEqual(self.client.post("/api/poll/999/vote/", {"option_id": 1}).status_code, 404)
        self.assertEqual(self.client.get(f"/api/poll/{self.poll.pk}/vote/").status_code, 405)
        self.assertEqual(self.poll.votes.count(), 0)

    def test_csrf_is_enforced(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(self.vote(self.a.id, client=client).status_code, 403)

    def test_closed_poll_rejects_votes(self):
        self.poll.is_active = False
        self.poll.save()
        self.assertEqual(self.vote(self.a.id).status_code, 403)

    def test_results_counts_and_percents_sum_to_100(self):
        for _ in range(2):
            self.vote(self.a.id, client=Client())
        self.vote(self.b.id, client=Client())
        self.vote(self.c.id, client=Client())
        data = self.client.get(f"/api/poll/{self.poll.pk}/results/").json()
        self.assertEqual(data["total"], 4)
        self.assertIsNone(data["my_vote"])
        self.assertEqual([o["count"] for o in data["options"]], [2, 1, 1])
        self.assertEqual(sum(o["percent"] for o in data["options"]), 100)

    def test_results_without_votes_and_my_vote(self):
        data = self.client.get(f"/api/poll/{self.poll.pk}/results/").json()
        self.assertEqual((data["total"], [o["percent"] for o in data["options"]]), (0, [0, 0, 0]))
        self.vote(self.b.id)
        self.assertEqual(self.client.get(f"/api/poll/{self.poll.pk}/results/").json()["my_vote"], self.b.id)

    def test_split_percents(self):
        self.assertEqual(split_percents([1, 1, 1]), [34, 33, 33])
        self.assertEqual(sum(split_percents([1, 1, 1, 0])), 100)
        self.assertEqual(split_percents([0, 0]), [0, 0])

    def test_db_constraints_block_duplicates_and_foreign_option(self):
        user = User.objects.create_user("ayse", "ayse@example.com", "Sifre-12345x")
        Vote.objects.create(poll=self.poll, option=self.a, user=user)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vote.objects.create(poll=self.poll, option=self.b, user=user)
        Vote.objects.create(poll=self.poll, option=self.a, session_key="abc")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vote.objects.create(poll=self.poll, option=self.b, session_key="abc")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vote.objects.create(poll=self.poll, option=self.a)
        foreign = make_poll(self.owner, "Başka").options.first()
        with self.assertRaises(ValidationError):
            Vote.objects.create(poll=self.poll, option=foreign, session_key="zzz")

    def test_home_card_shows_vote_count(self):
        self.vote(self.a.id)
        self.vote(self.b.id, client=Client())
        self.assertContains(self.client.get("/"), "3 seçenek · 2 oy")


class EnableRlsCommandTests(TestCase):
    def test_skips_on_non_postgres(self):
        out = StringIO()
        call_command("enable_rls", stdout=out)
        self.assertIn("atlandı", out.getvalue())


class Phase7Tests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("sahip", "sahip@example.com", "Sifre-12345x")
        self.other = User.objects.create_user("baska", "baska@example.com", "Sifre-12345x")
        self.poll = make_poll(self.owner, options=("A", "B"))
        self.a, self.b = self.poll.options.all()

    def vote(self, option_id, client=None, **extra):
        return (client or self.client).post(
            f"/api/poll/{self.poll.pk}/vote/",
            data={"option_id": option_id, **extra},
            content_type="application/json",
        )

    def test_duration_sets_closes_at(self):
        self.client.force_login(self.owner)
        self.client.post("/poll/new/", {"question": "Süreli?", "options": ["A", "B"], "duration": "1d"})
        poll = Poll.objects.get(question="Süreli?")
        self.assertAlmostEqual(poll.closes_at, timezone.now() + timedelta(days=1), delta=timedelta(minutes=1))
        self.client.post("/poll/new/", {"question": "Süresiz?", "options": ["A", "B"]})
        self.assertIsNone(Poll.objects.get(question="Süresiz?").closes_at)

    def test_expired_poll_is_closed(self):
        self.poll.closes_at = timezone.now() - timedelta(minutes=1)
        self.poll.save()
        self.assertFalse(self.poll.is_open)
        self.assertEqual(self.vote(self.a.id).status_code, 403)
        self.assertFalse(self.client.get(f"/api/poll/{self.poll.pk}/results/").json()["open"])

    def test_only_owner_can_close(self):
        url = f"/poll/{self.poll.pk}/close/"
        self.assertEqual(self.client.post(url).status_code, 302)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.poll.refresh_from_db()
        self.assertFalse(self.poll.is_active)
        self.assertEqual(self.vote(self.a.id).status_code, 403)

    def test_daily_poll_limit(self):
        self.client.force_login(self.owner)
        for i in range(4):  # setUp'taki anketle birlikte 5
            make_poll(self.owner, f"Ek {i}")
        response = self.client.post("/poll/new/", {"question": "Fazla", "options": ["A", "B"]})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Poll.objects.filter(question="Fazla").exists())
        Poll.objects.filter(author=self.owner).update(created_at=timezone.now() - timedelta(days=2))
        response = self.client.post("/poll/new/", {"question": "Fazla", "options": ["A", "B"]})
        self.assertEqual(response.status_code, 302)

    def test_change_vote_only_when_requested(self):
        self.assertEqual(self.vote(self.a.id).status_code, 201)
        self.assertEqual(self.vote(self.b.id).status_code, 409)
        response = self.vote(self.b.id, change=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["my_vote"], self.b.id)
        self.assertEqual(self.poll.votes.count(), 1)

    def test_change_without_existing_vote_creates_vote(self):
        self.assertEqual(self.vote(self.a.id, change=True).status_code, 201)

    def test_closed_poll_blocks_vote_change(self):
        self.vote(self.a.id)
        self.poll.is_active = False
        self.poll.save()
        self.assertEqual(self.vote(self.b.id, change=True).status_code, 403)
        self.assertEqual(self.poll.votes.get().option, self.a)
