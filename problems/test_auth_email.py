from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.backends import EmailBackend
from problems.forms import EmailPasswordResetForm
from problems.models import Contest


class EmailAuthenticationTests(TestCase):
    def test_registers_with_gmail_and_allows_email_login(self):
        response = self.client.post(
            '/register/',
            {
                'username': 'cyberdev',
                'email': 'cyberdev@gmail.com',
                'password1': 'secretpass123',
                'password2': 'secretpass123',
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            get_user_model().objects.filter(email='cyberdev@gmail.com', username='cyberdev').exists()
        )

        login_response = self.client.post(
            '/login/',
            {'email': 'cyberdev@gmail.com', 'password': 'secretpass123'},
            follow=False,
        )

        self.assertEqual(login_response.status_code, 302)
        self.assertIn('/problems/', login_response.url)

    def test_duplicate_email_does_not_crash_authentication(self):
        User = get_user_model()
        first = User.objects.create_user(username='firstdup', email='duplicate@gmail.com', password='secretpass123')
        User.objects.create_user(username='seconddup', email='duplicate@gmail.com', password='secretpass456')

        authenticated = EmailBackend().authenticate(None, username='duplicate@gmail.com', password='secretpass123')

        self.assertIsNotNone(authenticated)
        self.assertEqual(authenticated.pk, first.pk)

    def test_contest_computed_status_uses_single_timezone_aware_rule(self):
        now = timezone.now()
        upcoming = Contest.objects.create(
            title='Upcoming',
            description='Soon',
            start_time=now + timedelta(hours=1),
            end_time=now + timedelta(hours=3),
        )
        active = Contest.objects.create(
            title='Active',
            description='Now',
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(hours=1),
        )
        ended = Contest.objects.create(
            title='Ended',
            description='Past',
            start_time=now - timedelta(hours=3),
            end_time=now - timedelta(hours=1),
        )

        self.assertEqual(upcoming.computed_status, 'upcoming')
        self.assertEqual(active.computed_status, 'active')
        self.assertEqual(ended.computed_status, 'ended')

    def test_password_reset_form_rejects_non_gmail_email(self):
        form = EmailPasswordResetForm({'email': 'user@example.com'})

        self.assertFalse(form.is_valid())
        self.assertIn('Gmail', form.errors['email'][0])

    def test_public_user_profile_route_and_stats_render(self):
        User = get_user_model()
        user = User.objects.create_user(username='publicuser', email='publicuser@gmail.com', password='secretpass123')
        response = self.client.get(reverse('user_profile', args=[user.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'publicuser')

    def test_contest_list_status_filter_works(self):
        now = timezone.now()
        active = Contest.objects.create(
            title='Faol musobaqa',
            description='Test',
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(hours=1),
        )
        upcoming = Contest.objects.create(
            title='Kelgusi musobaqa',
            description='Test',
            start_time=now + timedelta(hours=2),
            end_time=now + timedelta(hours=5),
        )
        ended = Contest.objects.create(
            title='Tugagan musobaqa',
            description='Test',
            start_time=now - timedelta(hours=5),
            end_time=now - timedelta(hours=1),
        )

        response = self.client.get('/problems/contests/?status=active')
        self.assertEqual(response.status_code, 200)
        self.assertIn(active, response.context['contests'])
        self.assertNotIn(upcoming, response.context['contests'])
        self.assertNotIn(ended, response.context['contests'])

        upcoming_response = self.client.get('/problems/contests/?status=upcoming')
        self.assertIn(upcoming, upcoming_response.context['contests'])

        ended_response = self.client.get('/problems/contests/?status=ended')
        self.assertIn(ended, ended_response.context['contests'])
