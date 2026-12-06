from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from shared.testing import make_question, make_user, make_world


class AllFreeTests(TestCase):
    """With no access rules the fail-closed default is Pro-only; the free-for-now switch must open it up."""

    def setUp(self):
        self.world = make_world()
        make_question(self.world)
        self.client = APIClient()
        self.client.force_authenticate(make_user("f@example.com"))

    def _start(self):
        body = {"examination": self.world.exam.code, "subject": self.world.subject.code, "count": 1}
        return self.client.post("/api/v1/practice/sessions/", body, format="json")

    @override_settings(EXAMORA_ALL_FREE=False)
    def test_paywall_still_applies_when_switch_is_off(self):
        from apps.subscriptions.models import AccessRule
        AccessRule.objects.filter(examination=self.world.exam).delete()
        self.assertEqual(self._start().status_code, 403)

    @override_settings(EXAMORA_ALL_FREE=True)
    def test_everything_is_open_when_switch_is_on(self):
        from apps.subscriptions.models import AccessRule
        AccessRule.objects.filter(examination=self.world.exam).delete()
        self.assertEqual(self._start().status_code, 201)
