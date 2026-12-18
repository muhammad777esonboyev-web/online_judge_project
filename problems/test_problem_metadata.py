from django.contrib.auth.models import User
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from problems.models import Problem, ProblemTag, Submission


class ProblemMetadataTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='metadata-user', password='pass123')
        self.easy_tag = ProblemTag.objects.create(name='Array')
        self.hard_tag = ProblemTag.objects.create(name='Graph Theory')
        self.easy_problem = Problem.objects.create(
            title='Array Walk', description='A small array problem', difficulty=Problem.Difficulty.EASY,
        )
        self.easy_problem.tags.add(self.easy_tag)
        self.hard_problem = Problem.objects.create(
            title='Graph Paths', description='A graph problem', difficulty=Problem.Difficulty.HARD,
        )
        self.hard_problem.tags.add(self.hard_tag)

    def test_tag_slug_is_generated_and_unique(self):
        duplicate_name_tag = ProblemTag.objects.create(name='Array Tricks')
        self.assertEqual(self.easy_tag.slug, 'array')
        self.assertEqual(duplicate_name_tag.slug, 'array-tricks')

    def test_problem_list_filters_by_difficulty_and_tag(self):
        response = self.client.get(reverse('problem_list'), {'difficulty': 'easy', 'tag': self.easy_tag.slug})

        self.assertEqual(response.status_code, 200)
        page_problems = list(response.context['problems'])
        self.assertEqual([problem.pk for problem in page_problems], [self.easy_problem.pk])
        self.assertContains(response, 'Array')
        self.assertNotContains(response, 'Graph Paths')

    def test_list_shows_acceptance_solver_count_and_solved_mark(self):
        Submission.objects.create(
            user=self.user, problem=self.easy_problem, code='one', language='python', status=Submission.Status.ACCEPTED,
        )
        Submission.objects.create(
            user=self.user, problem=self.easy_problem, code='two', language='python', status=Submission.Status.ACCEPTED,
        )
        other_user = User.objects.create_user(username='metadata-other', password='pass123')
        Submission.objects.create(
            user=other_user, problem=self.easy_problem, code='three', language='python', status=Submission.Status.WRONG_ANSWER,
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse('problem_list'))

        self.assertEqual(response.status_code, 200)
        problem = next(item for item in response.context['problems'] if item.pk == self.easy_problem.pk)
        self.assertEqual(problem.solver_count, 1)
        self.assertEqual(problem.acceptance_rate_display, 67)
        self.assertEqual(problem.user_status, 'passed')
        self.assertContains(response, '67%')
        self.assertContains(response, 'yechgan')
        self.assertContains(response, 'fa-check')

    def test_difficulty_is_displayed_in_uzbek(self):
        self.assertEqual(self.easy_problem.get_difficulty_display(), 'Oson')
        self.assertEqual(self.hard_problem.get_difficulty_display(), 'Qiyin')


class ProblemDifficultyMigrationTests(TransactionTestCase):
    migrate_from = ('problems', '0013_alter_submission_status')
    migrate_to = ('problems', '0014_problemtag_alter_problem_difficulty_problem_tags')

    def setUp(self):
        super().setUp()
        MigrationExecutor(connection).migrate([self.migrate_from])

    def tearDown(self):
        MigrationExecutor(connection).migrate([self.migrate_to])
        super().tearDown()

    def test_legacy_difficulty_values_normalize_and_rollback(self):
        old_apps = MigrationExecutor(connection).loader.project_state([self.migrate_from]).apps
        ProblemOld = old_apps.get_model('problems', 'Problem')
        ProblemOld.objects.create(title='Old easy', description='x', difficulty='Oson')
        ProblemOld.objects.create(title='Old percent', description='x', difficulty='23%')
        ProblemOld.objects.create(title='Old hard', description='x', difficulty='Qiyin')

        MigrationExecutor(connection).migrate([self.migrate_to])
        new_apps = MigrationExecutor(connection).loader.project_state([self.migrate_to]).apps
        ProblemNew = new_apps.get_model('problems', 'Problem')
        self.assertEqual(list(ProblemNew.objects.order_by('id').values_list('difficulty', flat=True)), ['easy', 'medium', 'hard'])

        MigrationExecutor(connection).migrate([self.migrate_from])
        old_apps = MigrationExecutor(connection).loader.project_state([self.migrate_from]).apps
        ProblemOld = old_apps.get_model('problems', 'Problem')
        self.assertEqual(list(ProblemOld.objects.order_by('id').values_list('difficulty', flat=True)), ['Oson', '23%', 'Qiyin'])
