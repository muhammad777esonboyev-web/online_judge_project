import math
from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from .models import Contest, Profile, RatingChange


INITIAL_RATING = 1200
ELO_K_FACTOR = 32
RATING_TIERS = (
    (2400, 'Grandmaster', '#ff4b4b'),
    (2300, 'International Master', '#ff8c00'),
    (2100, 'Master', '#ff8c00'),
    (1900, 'Candidate Master', '#aa00aa'),
    (1600, 'Expert', '#0000ff'),
    (1400, 'Specialist', '#03a89e'),
    (1200, 'Pupil', '#008000'),
    (0, 'Newbie', '#808080'),
)


@dataclass(frozen=True)
class ContestRatingResult:
    changed_users: int = 0
    skipped: bool = False


def rating_tier(rating):
    return next((label, color) for floor, label, color in RATING_TIERS if rating >= floor)


def rating_tier_class(rating):
    label, _ = rating_tier(rating)
    return label.lower().replace(' ', '-')


def _expected_score(rating, opponent_rating):
    exponent = max(-12, min(12, (opponent_rating - rating) / 400))
    return 1 / (1 + 10 ** exponent)


def _rounded_delta(value):
    return math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)


def _collect_competitors(contest, standings):
    eligible_ids = set(contest.participants.values_list('id', flat=True))
    assigned_ids = set()
    competitors = []
    for row in standings:
        members = [member for member in row['members'] if member.pk in eligible_ids and member.pk not in assigned_ids]
        if not members:
            continue
        member_ids = {member.pk for member in members}
        # Avoid awarding one user multiple ratings for overlapping team memberships.
        if member_ids & assigned_ids:
            continue
        assigned_ids.update(member_ids)
        competitors.append({
            'members': members,
            'member_ids': member_ids,
            'solved': row['total_solved'],
            'penalty': row['total_penalty'],
        })
    return competitors


@transaction.atomic
def calculate_contest_ratings(contest, now=None):
    now = now or timezone.now()
    if contest.end_time >= now or RatingChange.objects.filter(contest=contest).exists():
        return ContestRatingResult(skipped=True)

    # Import lazily because contest standings live in views and views call this service.
    from .views import _get_contest_standings

    competitors = _collect_competitors(contest, _get_contest_standings(contest))
    if len(competitors) < 2:
        return ContestRatingResult(skipped=True)

    member_ids = set().union(*(competitor['member_ids'] for competitor in competitors))
    users = {user.pk: user for user in contest.participants.filter(pk__in=member_ids).order_by('pk')}
    profiles = {}
    for user in users.values():
        profile, _ = Profile.objects.get_or_create(user=user, defaults={'rating': INITIAL_RATING})
        profiles[user.pk] = profile

    competitor_ratings = []
    for competitor in competitors:
        values = [profiles[user_id].rating for user_id in competitor['member_ids']]
        competitor_ratings.append(sum(values) / len(values))

    deltas = []
    for index, competitor in enumerate(competitors):
        rating = competitor_ratings[index]
        score_delta = 0.0
        for other_index, opponent in enumerate(competitors):
            if index == other_index:
                continue
            opponent_rating = competitor_ratings[other_index]
            expected = _expected_score(rating, opponent_rating)
            if (competitor['solved'], competitor['penalty']) == (opponent['solved'], opponent['penalty']):
                actual = 0.5
            elif (competitor['solved'], -competitor['penalty']) > (opponent['solved'], -opponent['penalty']):
                actual = 1.0
            else:
                actual = 0.0
            score_delta += actual - expected
        deltas.append(_rounded_delta(ELO_K_FACTOR * score_delta / (len(competitors) - 1)))

    changes = []
    for competitor, delta in zip(competitors, deltas):
        for user_id in competitor['member_ids']:
            profile = profiles[user_id]
            old_rating = profile.rating
            new_rating = max(0, old_rating + delta)
            profile.rating = new_rating
            changes.append(RatingChange(
                user_id=user_id,
                contest=contest,
                old_rating=old_rating,
                new_rating=new_rating,
            ))
    Profile.objects.bulk_update(profiles.values(), ['rating'])
    RatingChange.objects.bulk_create(changes)
    return ContestRatingResult(changed_users=len(changes))


def rating_history_chart(changes, width=720, height=180, padding=12):
    changes = list(changes)
    if not changes:
        return []
    ratings = [change.new_rating for change in changes]
    low = min(ratings)
    high = max(ratings)
    spread = max(high - low, 1)
    usable_width = width - 2 * padding
    usable_height = height - 2 * padding
    last_index = max(len(changes) - 1, 1)
    return [
        {
            'x': round(padding + usable_width * index / last_index, 2),
            'y': round(height - padding - usable_height * (change.new_rating - low) / spread, 2),
            'rating': change.new_rating,
            'contest': change.contest.title,
            'date': change.created_at,
        }
        for index, change in enumerate(changes)
    ]
