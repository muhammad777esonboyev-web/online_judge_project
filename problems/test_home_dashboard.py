from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from problems.models import Contest, Problem, Submission


class HomeDashboardTests(TestCase):
    def create_contest(self, title, start_time, end_time):
        return Contest.objects.create(
            title=title,
            description=f'{title} description',
            start_time=start_time,
            end_time=end_time,
        )

    def test_upcoming_contests_exclude_live_and_ended_and_sort_by_start(self):
        now = timezone.now()
        later = self.create_contest('Later contest', now + timedelta(days=3), now + timedelta(days=3, hours=2))
        earlier = self.create_contest('Earlier contest', now + timedelta(hours=2), now + timedelta(hours=4))
        self.create_contest('Live contest', now - timedelta(minutes=5), now + timedelta(hours=1))
        self.create_contest('Ended contest', now - timedelta(days=2), now - timedelta(days=1))

        response = self.client.get(reverse('home_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['upcoming_contests']), [earlier, later])
        self.assertEqual(response.context['active_contest'].title, 'Live contest')
        self.assertContains(response, 'Hozir ketmoqda')
        self.assertNotContains(response, 'Ended contest')

    def test_top_five_order_matches_leaderboard_ranking(self):
        user_scores = {
            'delta': 1,
            'charlie': 2,
            'bravo': 3,
            'alpha': 3,
            'echo': 0,
            'foxtrot': 0,
        }
        for username, solved_count in user_scores.items():
            user = User.objects.create_user(username=username, password='pass123')
            for index in range(solved_count):
                problem = Problem.objects.create(title=f'{username}-{index}', description='Test')
                Submission.objects.create(
                    user=user,
                    problem=problem,
                    code='pass',
                    language='python',
                    status=Submission.Status.ACCEPTED,
                )

        home_response = self.client.get(reverse('home_dashboard'))
        leaderboard_response = self.client.get(reverse('leaderboard'))

        self.assertEqual(home_response.status_code, 200)
        self.assertEqual(leaderboard_response.status_code, 200)
        home_order = [user.username for user in home_response.context['top_users']]
        leaderboard_order = [user.username for user in leaderboard_response.context['users'][:5]]
        self.assertEqual(home_order, ['alpha', 'bravo', 'charlie', 'delta', 'echo'])
        self.assertEqual(home_order, leaderboard_order)

    def test_empty_database_shows_truthful_stats_and_empty_states(self):
        response = self.client.get(reverse('home_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_users'], 0)
        self.assertEqual(response.context['total_problems'], 0)
        self.assertEqual(response.context['total_submissions'], 0)
        self.assertEqual(response.context['accepted_submissions'], 0)
        self.assertEqual(list(response.context['upcoming_contests']), [])
        self.assertIsNone(response.context['active_contest'])
        self.assertEqual(response.context['top_users'], [])
        self.assertContains(response, 'Hozircha rejalashtirilgan musobaqa yo‘q')
        self.assertContains(response, 'Hali ishtirokchilar yo‘q')
