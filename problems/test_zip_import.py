import io
import zipfile
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase as DjangoTestCase
from django.urls import reverse

from problems.models import Problem, Profile, Submission, TestCase as ProblemTestCase
from problems.utils import handle_uploaded_test_zip


class TestCaseZipImportTests(DjangoTestCase):
    app_label = 'problems'

    def setUp(self):
        self.problem = Problem.objects.create(
            title='Sample Problem',
            description='Sample description',
            time_limit=1000,
            memory_limit=64,
        )

    def make_zip(self, files):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            for name, content in files.items():
                zf.writestr(name, content)
        buffer.seek(0)
        return buffer

    def test_valid_zip_import_creates_testcases(self):
        zip_file = self.make_zip({
            'case1.in': '1\n2\n',
            'case1.out': '3\n',
            'case2.in': '5\n',
            'case2.out': '5\n',
            'notes.txt': 'ignore me',
        })

        created_count = handle_uploaded_test_zip(self.problem, zip_file)

        self.assertEqual(created_count, 2)
        self.assertEqual(self.problem.test_cases.count(), 2)
        self.assertEqual(self.problem.test_cases.order_by('id').first().input_data, '1\n2\n')
        self.assertEqual(self.problem.test_cases.order_by('id').last().expected_output, '5\n')

    def test_rejects_zip_slash_traversal(self):
        zip_file = self.make_zip({
            '../evil.txt': 'bad',
        })

        with self.assertRaises(ValidationError):
            handle_uploaded_test_zip(self.problem, zip_file)

    def test_rejects_zip_bomb_like_file_count(self):
        files = {f'case{i}.in': '1\n' for i in range(201)}
        zip_file = self.make_zip(files)

        with self.assertRaises(ValidationError):
            handle_uploaded_test_zip(self.problem, zip_file)

    def test_ignores_executable_and_unsupported_files(self):
        zip_file = self.make_zip({
            'script.py': 'print("pwn")',
            'unsafe.exe': 'not real',
            'valid.in': '7\n',
            'valid.out': '7\n',
        })

        created_count = handle_uploaded_test_zip(self.problem, zip_file)

        self.assertEqual(created_count, 1)
        self.assertEqual(self.problem.test_cases.count(), 1)

    def test_rejects_non_zip_upload(self):
        zip_file = io.BytesIO(b'not a zip file')
        zip_file.name = 'notzip.txt'

        with self.assertRaises(ValueError):
            handle_uploaded_test_zip(self.problem, zip_file)


class LeaderboardPageTests(DjangoTestCase):
    def setUp(self):
        self.problem = Problem.objects.create(
            title='Leaderboard Problem',
            description='Sample',
            time_limit=1000,
            memory_limit=64,
        )
        self.user_ali = User.objects.create_user(username='ali', first_name='Ali', last_name='Valiyev', password='pass123')
        self.user_bobur = User.objects.create_user(username='bobur', first_name='Bobur', last_name='Nazarov', password='pass123')
        self.user_davron = User.objects.create_user(username='davron', first_name='Davron', last_name='Sattorov', password='pass123')

        Profile.objects.create(user=self.user_ali)
        Profile.objects.create(user=self.user_bobur)
        Profile.objects.create(user=self.user_davron)

        for user, accepted_count in [(self.user_ali, 3), (self.user_bobur, 2), (self.user_davron, 1)]:
            for _ in range(accepted_count):
                Submission.objects.create(
                    problem=self.problem,
                    user=user,
                    code='print("hello")',
                    language='Python',
                    status='Qabul qilindi',
                )

    def test_leaderboard_has_search_and_active_users_block(self):
        response = self.client.get(reverse('leaderboard'), {'q': 'ali'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['users']), 1)
        self.assertIn('Qidirish', response.content.decode())
        self.assertIn('Faol foydalanuvchilar', response.content.decode())
        self.assertIn('Tizimdagi reyting', response.content.decode())
        self.assertIn('RoboRating', response.content.decode())

    def test_profile_page_has_dark_uzbek_dashboard_layout(self):
        user = User.objects.create_user(username='testuser', first_name='Test', last_name='User', password='pass123')
        Profile.objects.create(user=user)
        self.client.login(username='testuser', password='pass123')

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('Rasm o\'zgartirish', content)
        self.assertIn('Robo Rank', content)
        self.assertIn('Robo Rating', content)
        self.assertIn('Yechilgan masalalar', content)
        self.assertIn('Urinishlar', content)
        self.assertIn('Bosh sahifa', content)
