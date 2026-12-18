from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from problems.models import Problem, Submission, CyberCourse


class PhaseOnePageTests(TestCase):
    def test_user_search_and_leaderboard_formula(self):
        alice = User.objects.create_user(username='alice', first_name='Ali', password='pass123')
        bob = User.objects.create_user(username='bob', password='pass123')
        problem_a = Problem.objects.create(title='A', description='A')
        problem_b = Problem.objects.create(title='B', description='B')
        Submission.objects.create(user=alice, problem=problem_a, code='x', language='python', status=Submission.Status.ACCEPTED)
        Submission.objects.create(user=alice, problem=problem_b, code='x', language='python', status=Submission.Status.ACCEPTED)

        response = self.client.get(reverse('user_list'), {'q': 'ali'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([u.username for u in response.context['users']], ['alice'])
        self.assertEqual(response.context['users'][0].robo_rating, 240)

        empty_response = self.client.get(reverse('user_list'), {'q': 'not-present'})
        self.assertEqual(list(empty_response.context['users']), [])

    def test_tests_page_is_coming_soon_not_contest_list(self):
        response = self.client.get(reverse('tests_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Testlar')
        self.assertContains(response, 'Tez orada')

    def test_courses_page_displays_database_announcements(self):
        CyberCourse.objects.create(title='Python kursi', price='Bepul', description='Darslar', is_active=True)
        CyberCourse.objects.create(title='Gizli kurs', price='Bepul', is_active=False)
        response = self.client.get(reverse('courses_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Python kursi')
        self.assertNotContains(response, 'Gizli kurs')

    def test_real_static_help_and_team_pages(self):
        help_response = self.client.get(reverse('how_to_use'))
        team_response = self.client.get(reverse('cyber_team'))
        self.assertEqual(help_response.status_code, 200)
        self.assertContains(help_response, 'Masalani tanlang')
        self.assertEqual(team_response.status_code, 200)
        self.assertContains(team_response, 'Platforma jamoasi')
