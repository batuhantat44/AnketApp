from django.test import TestCase

from accounts.models import User

from .models import Option, Poll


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
