from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from problems.models import Contest, ContestTeam, Problem, Submission
from problems.views import _get_contest_problem_results, _get_team_contest_problem_results


class ContestStandingsTests(TestCase):
    def setUp(self):
        now = timezone.now()
        self.contest = Contest.objects.create(
            title='Standings test',
            description='Scoring rules',
            start_time=now - timedelta(hours=2),
            end_time=now + timedelta(hours=1),
        )
        self.problem_a = Problem.objects.create(title='A problem', description='A')
        self.problem_b = Problem.objects.create(title='B problem', description='B')
        self.contest.problems.add(self.problem_a, self.problem_b)
        self.user = User.objects.create_user(username='standings-user', password='pass123')
        self.other_user = User.objects.create_user(username='standings-other', password='pass123')
        self.team = ContestTeam.objects.create(contest=self.contest, team_name='Team Red', created_by=self.user)
        self.team.members.add(self.user, self.other_user)
        self.contest.participants.add(self.user, self.other_user)

    def create_submission(self, user, problem, status, minutes, team=None):
        submission = Submission.objects.create(
            user=user,
            problem=problem,
            code='pass',
            language='python',
            status=status,
            contest=self.contest,
            contest_team=team,
        )
        Submission.objects.filter(pk=submission.pk).update(
            created_at=self.contest.start_time + timedelta(minutes=minutes),
        )
        submission.refresh_from_db()
        return submission

    def test_penalty_counts_only_wrong_attempts_before_first_accept(self):
        self.create_submission(self.user, self.problem_a, Submission.Status.WRONG_ANSWER, 5)
        self.create_submission(self.user, self.problem_a, Submission.Status.COMPILE_ERROR, 7)
        accepted = self.create_submission(self.user, self.problem_a, Submission.Status.ACCEPTED, 30)
        self.create_submission(self.user, self.problem_a, Submission.Status.WRONG_ANSWER, 40)
        self.create_submission(self.user, self.problem_a, Submission.Status.ACCEPTED, 45)

        summary = _get_contest_problem_results(self.contest, self.user)
        result = next(item for item in summary['results'] if item['problem'].pk == self.problem_a.pk)

        self.assertTrue(result['solved'])
        self.assertEqual(result['failed_attempts'], 1)
        self.assertEqual(result['penalty'], 50)
        self.assertEqual(result['solve_time'], 30)
        self.assertEqual(summary['total_penalty'], 50)

    def test_submissions_outside_contest_window_are_ignored(self):
        self.create_submission(self.user, self.problem_a, Submission.Status.WRONG_ANSWER, -2)
        self.create_submission(self.user, self.problem_a, Submission.Status.WRONG_ANSWER, 10)
        self.create_submission(self.user, self.problem_a, Submission.Status.ACCEPTED, 20)
        self.create_submission(self.user, self.problem_a, Submission.Status.WRONG_ANSWER, 70)
        self.create_submission(self.user, self.problem_a, Submission.Status.ACCEPTED, 80)

        summary = _get_contest_problem_results(self.contest, self.user)
        result = next(item for item in summary['results'] if item['problem'].pk == self.problem_a.pk)

        self.assertEqual(result['failed_attempts'], 1)
        self.assertEqual(result['penalty'], 40)

    def test_team_penalty_uses_contest_window_and_first_accept(self):
        self.create_submission(self.user, self.problem_a, Submission.Status.WRONG_ANSWER, -1, self.team)
        self.create_submission(self.other_user, self.problem_a, Submission.Status.ACCEPTED, 25, self.team)
        self.create_submission(self.user, self.problem_a, Submission.Status.WRONG_ANSWER, 35, self.team)

        summary = _get_team_contest_problem_results(self.contest, self.team)
        result = next(item for item in summary['results'] if item['problem'].pk == self.problem_a.pk)

        self.assertEqual(result['failed_attempts'], 0)
        self.assertEqual(result['penalty'], 25)

    def test_scoreboard_contains_individual_and_team_ranked_together(self):
        self.create_submission(self.user, self.problem_a, Submission.Status.ACCEPTED, 10, self.team)
        self.create_submission(self.other_user, self.problem_a, Submission.Status.ACCEPTED, 20, self.team)
        self.create_submission(self.user, self.problem_b, Submission.Status.WRONG_ANSWER, 3, self.team)
        individual = User.objects.create_user(username='solo', password='pass123')
        self.contest.participants.add(individual)
        self.create_submission(individual, self.problem_a, Submission.Status.ACCEPTED, 5)

        response = self.client.get(reverse('contest_scoreboard', args=[self.contest.pk]))

        self.assertEqual(response.status_code, 200)
        rows = response.context['contestants']
        self.assertEqual([row['rank'] for row in rows], [1, 2])
        self.assertEqual(rows[0]['display_name'], 'solo')
        self.assertEqual(rows[1]['display_name'], 'Team Red')
        self.assertContains(response, 'A problem')
        self.assertContains(response, '-1')
        self.assertContains(response, '10 m')

        detail_response = self.client.get(reverse('contest_detail', args=[self.contest.pk]))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, 'Ishtirokchi / jamoa')
        self.assertContains(detail_response, 'Team Red')
        self.assertContains(detail_response, 'solo')

    def test_contest_list_exposes_participants_and_duration(self):
        now = timezone.now()
        upcoming = Contest.objects.create(
            title='Upcoming test event',
            description='Scheduled',
            start_time=now + timedelta(days=1),
            end_time=now + timedelta(days=1, minutes=90),
        )
        upcoming.participants.add(self.user)
        ended = Contest.objects.create(
            title='Past test event',
            description='Finished',
            start_time=now - timedelta(days=2),
            end_time=now - timedelta(days=2) + timedelta(minutes=45),
        )

        response = self.client.get(reverse('contest_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Upcoming · Kelgusi musobaqalar')
        self.assertContains(response, 'Running · Davom etayotgan musobaqalar')
        self.assertContains(response, 'Past · Tugagan musobaqalar')
        self.assertContains(response, upcoming.title)
        self.assertContains(response, ended.title)
        self.assertContains(response, 'Ishtirokchilar')
        self.assertContains(response, 'Davomiyligi')
        upcoming_row = next(item for item in response.context['contests'] if item.pk == upcoming.pk)
        self.assertEqual(upcoming_row.participant_count, 1)
        self.assertEqual(upcoming_row.duration_minutes, 30)
