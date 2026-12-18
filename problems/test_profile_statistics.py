from datetime import datetime, timezone as datetime_timezone

from django.contrib.auth.models import User
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase

from .models import Problem, Profile, Submission
from .views import _profile_statistics, user_profile


class ProfileStatisticsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='stats-user', password='test-pass')
        self.easy = Problem.objects.create(title='Easy task', description='Easy', difficulty=Problem.Difficulty.EASY)
        self.medium = Problem.objects.create(title='Medium task', description='Medium', difficulty=Problem.Difficulty.MEDIUM)

    def add_submission(self, problem, created_at, status=Submission.Status.WRONG_ANSWER, language='Python'):
        submission = Submission.objects.create(
            user=self.user,
            problem=problem,
            code='pass',
            language=language,
            status=status,
        )
        Submission.objects.filter(pk=submission.pk).update(created_at=created_at)
        return submission

    def test_activity_counts_use_tashkent_calendar_days_and_streaks(self):
        self.add_submission(
            self.easy,
            datetime(2025, 5, 1, 18, 59, tzinfo=datetime_timezone.utc),
            language='Python',
        )
        self.add_submission(
            self.medium,
            datetime(2025, 5, 1, 19, 0, tzinfo=datetime_timezone.utc),
            status=Submission.Status.ACCEPTED,
            language='C++',
        )
        self.add_submission(
            self.medium,
            datetime(2025, 5, 2, 4, 0, tzinfo=datetime_timezone.utc),
            language='C++',
        )

        stats = _profile_statistics(
            self.user,
            now=datetime(2025, 5, 2, 6, 0, tzinfo=datetime_timezone.utc),
        )
        activity = {day['date']: day['count'] for day in stats['activity_days']}

        self.assertEqual(activity['2025-05-01'], 1)
        self.assertEqual(activity['2025-05-02'], 2)
        self.assertEqual(stats['activity_total'], 3)
        self.assertEqual(stats['longest_streak'], 2)
        self.assertEqual(stats['solved_total'], 1)
        self.assertEqual({row['name']: row['total'] for row in stats['language_stats']}, {'Python': 1, 'C++': 2})

    def test_empty_profile_has_zeroed_statistics(self):
        stats = _profile_statistics(
            self.user,
            now=datetime(2025, 5, 2, 6, 0, tzinfo=datetime_timezone.utc),
        )

        self.assertEqual(stats['solved_total'], 0)
        self.assertEqual(stats['total_problems'], 2)
        self.assertEqual(stats['activity_total'], 0)
        self.assertEqual(stats['longest_streak'], 0)
        self.assertEqual(stats['language_stats'], [])
        self.assertTrue(all(day['count'] == 0 for day in stats['activity_days']))
        self.assertEqual([item['count'] for item in stats['difficulty_stats']], [0, 0, 0])

    def test_public_profile_does_not_expose_email_or_phone(self):
        self.user.email = 'private@example.test'
        self.user.save(update_fields=['email'])
        Profile.objects.create(user=self.user, phone_number='+998901234567')
        request = RequestFactory().get(f'/users/{self.user.pk}/')
        request.user = AnonymousUser()
        response = user_profile(request, self.user.pk)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'private@example.test')
        self.assertNotContains(response, '+998901234567')