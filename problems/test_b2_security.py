from io import BytesIO

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from problems.models import Algorithm, BlogPost
from problems.security import sanitize_rich_text, validate_profile_image


class BlogAndAlgorithmTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_superuser(username='staff', email='staff@gmail.com', password='pass123')

    def test_draft_post_is_hidden_and_returns_404(self):
        draft = BlogPost.objects.create(title='Draft post', slug='draft-post', body='Hidden', author=self.author, category='article', status='draft')
        response = self.client.get(reverse('blog_detail', args=[draft.slug]))
        self.assertEqual(response.status_code, 404)

    def test_published_post_is_visible_and_staff_sees_draft(self):
        published = BlogPost.objects.create(title='Published post', slug='published-post', body='Visible', author=self.author, status='published')
        public_response = self.client.get(reverse('blog_detail', args=[published.slug]))
        self.assertEqual(public_response.status_code, 200)

        draft = BlogPost.objects.create(title='Staff draft', slug='staff-draft', body='Draft', author=self.author, status='draft')
        self.client.force_login(self.author)
        staff_response = self.client.get(reverse('blog_detail', args=[draft.slug]))
        self.assertEqual(staff_response.status_code, 200)

    def test_slug_duplicate_is_rejected_by_database_and_model(self):
        BlogPost.objects.create(title='First', slug='same-slug', body='A', status='published')
        with self.assertRaises(Exception):
            BlogPost.objects.create(title='Second', slug='same-slug', body='B', status='published')

    def test_only_published_algorithm_is_public(self):
        published = Algorithm.objects.create(title='Dijkstra', slug='dijkstra', body='Shortest paths', status='published')
        draft = Algorithm.objects.create(title='Secret algorithm', slug='secret-algorithm', body='Draft', status='draft')
        self.assertEqual(self.client.get(reverse('algorithm_detail', args=[published.slug])).status_code, 200)
        self.assertEqual(self.client.get(reverse('algorithm_detail', args=[draft.slug])).status_code, 404)

    def test_rich_text_sanitizer_removes_scripts_and_event_attributes(self):
        dirty = '<p onclick="alert(1)">Hello</p><script>alert(1)</script><a href="javascript:alert(1)">link</a>'
        cleaned = sanitize_rich_text(dirty)
        self.assertNotIn('<script', cleaned.lower())
        self.assertNotIn('onclick', cleaned.lower())
        self.assertNotIn('javascript:', cleaned.lower())
        self.assertIn('Hello', cleaned)

    def test_profile_image_rejects_large_or_wrong_format(self):
        text_file = SimpleUploadedFile('avatar.txt', b'not an image', content_type='text/plain')
        with self.assertRaises(Exception):
            validate_profile_image(text_file)

        large_file = SimpleUploadedFile('avatar.png', b'x' * (2 * 1024 * 1024 + 1), content_type='image/png')
        with self.assertRaises(Exception):
            validate_profile_image(large_file)

    def test_login_is_blocked_after_five_failed_attempts(self):
        cache.clear()
        for _ in range(5):
            response = self.client.post(reverse('login_view'), {'email': 'nobody@gmail.com', 'password': 'wrongpassword'})
            self.assertIn(response.status_code, (200, 429))
        blocked = self.client.post(reverse('login_view'), {'email': 'nobody@gmail.com', 'password': 'wrongpassword'})
        self.assertEqual(blocked.status_code, 429)
