from django.test import TestCase
from rest_framework.test import APIClient

from apps.question_bank.models import Topic
from shared.testing import make_question, make_user, make_world


class TopicListTests(TestCase):
    def setUp(self):
        self.world = make_world()
        self.client = APIClient()
        self.client.force_authenticate(make_user("t@example.com"))

    def test_requires_subject(self):
        self.assertEqual(self.client.get("/api/v1/topics/").status_code, 400)

    def test_requires_login(self):
        self.assertIn(APIClient().get("/api/v1/topics/?subject=MTH").status_code, (401, 403))

    def test_lists_topics_with_counts(self):
        topic = Topic.objects.create(subject=self.world.subject, slug="algebra", name="Algebra")
        for _ in range(2):
            q = make_question(self.world)
            q.topic = topic
            q.save(update_fields=["topic"])
        make_question(self.world)  # no topic: not listed
        r = self.client.get(f"/api/v1/topics/?subject={self.world.subject.code}")
        self.assertEqual(r.status_code, 200)
        data = r.json()["data"]
        self.assertTrue(all({"slug", "name", "count"} <= set(row) for row in data))
        self.assertEqual(data, [{"slug": "algebra", "name": "Algebra", "count": 2}])

    def test_unknown_subject_is_just_empty(self):
        self.assertEqual(self.client.get("/api/v1/topics/?subject=NOPE").json()["data"], [])
