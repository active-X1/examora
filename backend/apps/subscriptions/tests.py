from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.subscriptions.models import UsageRecord
from shared.testing import grant_pro, make_question, make_user, make_world


class AccessTests(TestCase):
    def setUp(self):
        self.world = make_world(limit=2)
        self.user = make_user()
        self.client = APIClient()
        self.client.force_login(self.user)

    def get(self, q):
        return self.client.get(f"/api/v1/questions/{q.id}/")

    def test_free_years_open(self):
        self.assertEqual(self.get(make_question(self.world, 2026)).status_code, 200)
        self.assertEqual(self.get(make_question(self.world, 2025)).status_code, 200)
        self.assertEqual(UsageRecord.objects.count(), 0)

    def test_old_years_need_pro(self):
        r = self.get(make_question(self.world, 2023))
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["error"]["code"], "PRO_REQUIRED")
        self.assertNotIn("stem", r.content.decode())

    def test_limited_allowance_counts_unique_questions_and_reopen_is_free(self):
        qs = [make_question(self.world, 2024) for _ in range(3)]
        self.assertEqual(self.get(qs[0]).status_code, 200)
        self.assertEqual(self.get(qs[0]).status_code, 200)  # refresh: no extra consumption
        self.assertEqual(self.get(qs[1]).status_code, 200)
        self.assertEqual(UsageRecord.objects.filter(user=self.user).count(), 2)
        r = self.get(qs[2])
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["error"]["code"], "ALLOWANCE_EXHAUSTED")
        self.assertEqual(self.get(qs[0]).status_code, 200)  # previously unlocked stays open

    def test_allowance_is_per_user(self):
        qs = [make_question(self.world, 2024) for _ in range(3)]
        for q in qs[:2]:
            self.get(q)
        other = APIClient()
        other.force_login(make_user("other@example.com"))
        self.assertEqual(other.get(f"/api/v1/questions/{qs[2].id}/").status_code, 200)

    def test_active_entitlement_unlocks_everything(self):
        grant_pro(self.user, self.world)
        self.assertEqual(self.get(make_question(self.world, 2018)).status_code, 200)

    def test_expired_or_future_entitlement_does_not_unlock(self):
        now = timezone.now()
        grant_pro(self.user, self.world, starts=now - timedelta(days=60), expires=now - timedelta(days=1))
        grant_pro(self.user, self.world, starts=now + timedelta(days=1), expires=now + timedelta(days=30))
        self.assertEqual(self.get(make_question(self.world, 2018)).status_code, 403)

    def test_unpublished_or_uncleared_content_is_not_served(self):
        self.assertEqual(self.get(make_question(self.world, 2026, status="draft")).status_code, 404)
        self.assertEqual(self.get(make_question(self.world, 2026, rights="unknown")).status_code, 404)

    def test_no_anchor_year_fails_closed(self):
        self.world.exam.latest_year = None
        self.world.exam.save()
        self.assertEqual(self.get(make_question(self.world, 2026)).status_code, 403)

    def test_rolling_forward_is_configuration_only(self):
        q = make_question(self.world, 2026)
        self.world.exam.latest_year = 2029  # 2026 is now 3 years back -> Pro
        self.world.exam.save()
        self.assertEqual(self.get(q).status_code, 403)

    def test_list_returns_metadata_only(self):
        make_question(self.world, 2018)
        body = self.client.get("/api/v1/questions/").content.decode()
        self.assertNotIn("stem", body)
        self.assertNotIn("options", body)
