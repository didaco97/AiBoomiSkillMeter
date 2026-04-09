from django.contrib.auth.models import User

from .models import ConceptProgress, Roadmap


def user_has_roadmap_for_concept(user, concept):
    return Roadmap.objects.filter(user=user, course=concept.chapter.course).exists()


def _build_leaderboard_base_entries():
    entries = []
    users_with_progress = User.objects.filter(concept_progress__completed=True).distinct()

    for user in users_with_progress:
        concepts_completed = ConceptProgress.objects.filter(user=user, completed=True).count()
        roadmaps_count = Roadmap.objects.filter(user=user).count()
        entries.append({
            'rank': 0,
            'name': f"{user.first_name} {user.last_name}".strip() or user.username,
            'username': user.username,
            'points': (concepts_completed * 10) + (roadmaps_count * 50),
            'badge': '',
        })

    return entries


def build_leaderboard_entries(*, include_user=None, limit=None):
    entries = _build_leaderboard_base_entries()

    if include_user and not any(entry['username'] == include_user.username for entry in entries):
        roadmaps_count = Roadmap.objects.filter(user=include_user).count()
        entries.append({
            'rank': 0,
            'name': f"{include_user.first_name} {include_user.last_name}".strip() or include_user.username,
            'username': include_user.username,
            'points': roadmaps_count * 50,
            'badge': '',
        })

    entries.sort(key=lambda entry: (-entry['points'], entry['username']))

    if limit is not None:
        entries = entries[:limit]

    for index, entry in enumerate(entries, start=1):
        entry['rank'] = index
        entry['badge'] = f'#{index}' if index <= 3 else str(index)

    return entries


def get_user_rank(user):
    for entry in build_leaderboard_entries(include_user=user):
        if entry['username'] == user.username:
            return entry['rank']
    return 0
