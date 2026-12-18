from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from problems.management.commands.seed_problems import PROBLEM_DATA
from problems.models import Contest, Problem, TestCase as ProblemTestCase


class SeedProblemsCommandTests(TestCase):
    def test_seed_command_creates_all_data_and_is_idempotent(self):
        call_command('seed_problems', stdout=StringIO())
        problem_count = Problem.objects.count()
        case_count = ProblemTestCase.objects.count()
        contest = Contest.objects.get(title='Birinchi musobaqa')

        self.assertEqual(problem_count, 20)
        self.assertEqual(case_count, 100)
        self.assertEqual(contest.problems.count(), 4)
        self.assertEqual(contest.computed_status, 'active')

        for problem in Problem.objects.all():
            self.assertGreaterEqual(problem.test_cases.count(), 5)
            self.assertTrue(problem.tags.exists())
            self.assertIn('Kirish formati:', problem.description)
            self.assertIn('Chiqish formati:', problem.description)
            self.assertIn('Namuna 1', problem.description)

        call_command('seed_problems', stdout=StringIO())

        self.assertEqual(Problem.objects.count(), problem_count)
        self.assertEqual(ProblemTestCase.objects.count(), case_count)
        self.assertEqual(Contest.objects.filter(title='Birinchi musobaqa').count(), 1)

    def test_problem_catalog_has_requested_difficulty_distribution(self):
        self.assertEqual(len(PROBLEM_DATA), 20)
        self.assertEqual(sum(p['difficulty'] == Problem.Difficulty.EASY for p in PROBLEM_DATA), 8)
        self.assertEqual(sum(p['difficulty'] == Problem.Difficulty.MEDIUM for p in PROBLEM_DATA), 8)
        self.assertEqual(sum(p['difficulty'] == Problem.Difficulty.HARD for p in PROBLEM_DATA), 4)
        self.assertTrue(all(len(p['tests']) >= 5 for p in PROBLEM_DATA))
        self.assertTrue(all(len(p['statement']) > 30 for p in PROBLEM_DATA))
