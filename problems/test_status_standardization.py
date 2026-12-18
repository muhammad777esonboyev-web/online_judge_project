from django.contrib.auth.models import User
from django.db import connection
from django.db import models
from django.db.migrations.executor import MigrationExecutor
from django.db.models import Count, Q
from django.test import TestCase, TransactionTestCase

from problems.models import Problem, Submission


class SubmissionStatusTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='status-user', password='pass123')
        self.problem = Problem.objects.create(title='Status Problem', description='Test', time_limit=1000, memory_limit=64)

    def test_status_choices_have_uzbek_labels(self):
        submission = Submission.objects.create(
            problem=self.problem,
            user=self.user,
            code='print(1)',
            language='python',
            status=Submission.Status.ACCEPTED,
        )
        self.assertEqual(submission.get_status_display(), 'Qabul qilindi')

    def test_solved_counts_unique_users_and_acceptance_is_submission_based(self):
        second_user = User.objects.create_user(username='second-status-user', password='pass123')

        Submission.objects.create(problem=self.problem, user=self.user, code='a', language='python', status=Submission.Status.ACCEPTED)
        Submission.objects.create(problem=self.problem, user=self.user, code='b', language='python', status=Submission.Status.ACCEPTED)
        Submission.objects.create(problem=self.problem, user=second_user, code='c', language='python', status=Submission.Status.WRONG_ANSWER)

        problem = Problem.objects.annotate(
            solver_count=Count('p_submissions__user', filter=Q(p_submissions__status=Submission.Status.ACCEPTED), distinct=True),
            total_attempts=Count('p_submissions', distinct=True),
            accepted_count=Count('p_submissions', filter=Q(p_submissions__status=Submission.Status.ACCEPTED), distinct=True),
        ).get(pk=self.problem.pk)

        self.assertEqual(problem.solver_count, 1)
        self.assertEqual(problem.total_attempts, 3)
        self.assertEqual(round(problem.accepted_count / problem.total_attempts * 100), 67)

        user = User.objects.annotate(
            solved_count=Count('u_submissions__problem', filter=Q(u_submissions__status=Submission.Status.ACCEPTED), distinct=True)
        ).get(pk=self.user.pk)
        self.assertEqual(user.solved_count, 1)


class SubmissionStatusMigrationTests(TransactionTestCase):
    migrate_from = ('problems', '0012_contestteam_submission_contest_team')
    migrate_to = ('problems', '0013_alter_submission_status')

    def setUp(self):
        super().setUp()
        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_from])

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_to])
        super().tearDown()

    def test_old_statuses_are_normalized_and_migration_is_reversible(self):
        old_apps = MigrationExecutor(connection).loader.project_state([self.migrate_from]).apps
        UserOld = old_apps.get_model('auth', 'User')
        ProblemOld = old_apps.get_model('problems', 'Problem')
        SubmissionOld = old_apps.get_model('problems', 'Submission')

        user = UserOld.objects.create(username='migration-user')
        problem = ProblemOld.objects.create(title='Migration', description='Test', time_limit=1000, memory_limit=64)
        SubmissionOld.objects.create(problem=problem, user=user, code='print(1)', language='python', status='Qabul qilindi')
        SubmissionOld.objects.create(problem=problem, user=user, code='print(2)', language='python', status='Vaqt yetmadi')

        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_to])

        new_apps = executor.loader.project_state([self.migrate_to]).apps
        SubmissionNew = new_apps.get_model('problems', 'Submission')
        self.assertEqual(list(SubmissionNew.objects.order_by('id').values_list('status', flat=True)), ['accepted', 'time_limit'])

        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_from])

        old_apps = executor.loader.project_state([self.migrate_from]).apps
        SubmissionOld = old_apps.get_model('problems', 'Submission')
        self.assertEqual(list(SubmissionOld.objects.order_by('id').values_list('status', flat=True)), ['Qabul qilindi', 'Vaqt yetmadi'])
