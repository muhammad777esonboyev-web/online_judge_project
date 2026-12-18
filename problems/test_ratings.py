from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Contest, Problem, Profile, RatingChange, Submission
from .ratings import calculate_contest_ratings, rating_tier


class ContestRatingTests(TestCase):
    def setUp(self):
        now = timezone.now()
        self.contest = Contest.objects.create(
            title='Elo test contest',
            description='Rating regression tests',
            start_time=now - timedelta(days=2),
            end_time=now - timedelta(days=1),
        )
        self.winner = User.objects.create_user(username='elo-winner', password='pass123')
        self.runner_up = User.objects.create_user(username='elo-runner', password='pass123')
        self.contest.participants.add(self.winner, self.runner_up)
        self.problem = Problem.objects.create(title='Elo problem', description='Solve this')
        self.contest.problems.add(self.problem)

    def solve_for(self, user):
        submission = Submission.objects.create(
            user=user,
            problem=self.problem,
            code='pass',
            language='python',
            status=Submission.Status.ACCEPTED,
            contest=self.contest,
        )
        Submission.objects.filter(pk=submission.pk).update(
            created_at=self.contest.start_time + timedelta(minutes=10),
        )
        return submission

    def test_two_player_rating_change_and_history_are_correct(self):
        self.solve_for(self.winner)

        result = calculate_contest_ratings(self.contest, now=self.contest.end_time + timedelta(minutes=1))

        self.assertFalse(result.skipped)
        self.assertEqual(result.changed_users, 2)
        winner_profile = Profile.objects.get(user=self.winner)
        runner_profile = Profile.objects.get(user=self.runner_up)
        self.assertEqual(winner_profile.rating, 1216)
        self.assertEqual(runner_profile.rating, 1184)
        winner_change = RatingChange.objects.get(user=self.winner, contest=self.contest)
        self.assertEqual((winner_change.old_rating, winner_change.new_rating), (1200, 1216))
        self.assertEqual(winner_change.created_at.date(), timezone.localdate())

    def test_recalculation_is_idempotent(self):
        self.solve_for(self.winner)
        now = self.contest.end_time + timedelta(minutes=1)

        first = calculate_contest_ratings(self.contest, now=now)
        winner_rating = Profile.objects.get(user=self.winner).rating
        second = calculate_contest_ratings(self.contest, now=now + timedelta(days=1))

        self.assertEqual(first.changed_users, 2)
        self.assertTrue(second.skipped)
        self.assertEqual(Profile.objects.get(user=self.winner).rating, winner_rating)
        self.assertEqual(RatingChange.objects.filter(contest=self.contest).count(), 2)

    def test_one_participant_contest_is_skipped(self):
        self.contest.participants.remove(self.runner_up)
        result = calculate_contest_ratings(self.contest, now=self.contest.end_time + timedelta(minutes=1))

        self.assertTrue(result.skipped)
        self.assertEqual(RatingChange.objects.filter(contest=self.contest).count(), 0)
        self.assertFalse(Profile.objects.filter(user=self.winner).exists())

    def test_tied_standings_produce_no_rating_change(self):
        self.solve_for(self.winner)
        self.solve_for(self.runner_up)
        result = calculate_contest_ratings(self.contest, now=self.contest.end_time + timedelta(minutes=1))

        self.assertEqual(result.changed_users, 2)
        self.assertEqual(Profile.objects.get(user=self.winner).rating, 1200)
        self.assertEqual(Profile.objects.get(user=self.runner_up).rating, 1200)
        self.assertEqual(
            list(RatingChange.objects.filter(contest=self.contest).values_list('old_rating', 'new_rating')),
            [(1200, 1200), (1200, 1200)],
        )

    def test_rating_tiers_use_codeforces_thresholds(self):
        self.assertEqual(rating_tier(1199)[0], 'Newbie')
        self.assertEqual(rating_tier(1200)[0], 'Pupil')
        self.assertEqual(rating_tier(1400)[0], 'Specialist')
        self.assertEqual(rating_tier(2400)[0], 'Grandmaster')
