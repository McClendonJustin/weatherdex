# Scoring and team selection for expedition recommendations. Pure Python: no database access
# and no Django imports, so it can be tested with plain dictionaries. The view that loads the
# data and calls these functions is ExpeditionRecommendations in views.py; the team-size rule
# is also used by ExpeditionSerializer (serializers.py).
#
# Input shapes (plain dicts built by the view):
#   roster entry: {"roster_id", "pokedex_id", "name", "image", "move_fast_type", "move_charged_type"}
#   team:         {"team_id", "team_name", "members": [{"slot", **roster entry}, ...]}
#   boosted:      the list of move types the expedition's weather boosts, e.g. ["ice", "steel"]
#
# Output (one "candidate", returned for both favorite and generated):
#   {"source", "team_id", "team_name", "total_score", "complete", "members": [...], "notice"}
# where each member is {"slot", "roster_id", "pokedex_id", "name", "image", "score",
# "move_fast_type", "move_charged_type"}.

MAX_TEAM_SIZE = 6
MAX_SCORE_PER_POKEMON = 2


# How many members a team needs to count as complete: 6, or every Pokémon the trainer owns if
# they own fewer than 6. A trainer with no Pokémon can't have a complete team (returns 0).
def required_team_size(roster_count):
    return min(MAX_TEAM_SIZE, roster_count)


# True when a team with this many members is complete for a trainer with this many roster
# entries. Used by the recommender, and by ExpeditionSerializer to refuse incomplete teams.
def is_team_complete(member_count, roster_count):
    required = required_team_size(roster_count)
    return required > 0 and member_count == required


# One point for each of the Pokémon's two move types (fast, charged) that the weather boosts.
# A move type that isn't set (None) scores nothing. Result is 0, 1 or 2.
def score_entry(move_fast_type, move_charged_type, boosted):
    return (move_fast_type in boosted) + (move_charged_type in boosted)


def _member(entry, slot, boosted):
    return {
        "slot": slot,
        "roster_id": entry["roster_id"],
        "pokedex_id": entry["pokedex_id"],
        "name": entry["name"],
        "image": entry["image"],
        "score": score_entry(entry["move_fast_type"], entry["move_charged_type"], boosted),
        "move_fast_type": entry["move_fast_type"],
        "move_charged_type": entry["move_charged_type"],
    }


def _candidate(source, team_id, team_name, members, complete, notice):
    return {
        "source": source,
        "team_id": team_id,
        "team_name": team_name,
        "total_score": sum(m["score"] for m in members),
        "complete": complete,
        "members": members,
        "notice": notice,
    }


# Builds the best team from the whole roster. Entries are ranked by score (ties go to the older
# entry, the lower roster_id). Distinct species are preferred: the best entry of each species is
# taken first, and only if that doesn't reach the required size are the remaining slots filled
# with the next best entries, even if they repeat a species. Members get slots 1, 2, ... in
# rank order. With no roster, the candidate is empty with a notice; with fewer than 6 Pokémon
# the team is partial and carries the "add more" notice (it is still "complete" if it uses
# every Pokémon the trainer owns, because then it can be saved).
def best_generated(roster, boosted):
    if not roster:
        return _candidate("generated", None, None, [], False,
                          "Add Pokémon to your roster to receive a team recommendation.")

    ranked = sorted(
        roster,
        key=lambda e: (-score_entry(e["move_fast_type"], e["move_charged_type"], boosted),
                       e["roster_id"]),
    )
    size = required_team_size(len(roster))

    chosen, species_seen = [], set()
    for entry in ranked:
        if entry["pokedex_id"] not in species_seen:
            species_seen.add(entry["pokedex_id"])
            chosen.append(entry)
    chosen = chosen[:size]
    if len(chosen) < size:
        picked_ids = {e["roster_id"] for e in chosen}
        chosen += [e for e in ranked if e["roster_id"] not in picked_ids][: size - len(chosen)]
    # Distinct-first picks and fillers are re-ranked together so slot 1 is always the best.
    chosen.sort(key=lambda e: (-score_entry(e["move_fast_type"], e["move_charged_type"], boosted),
                               e["roster_id"]))

    members = [_member(entry, slot, boosted) for slot, entry in enumerate(chosen, start=1)]
    notice = None
    if len(members) < MAX_TEAM_SIZE:
        notice = "Add more pokemon to receive a full team recommendation."
    return _candidate("generated", None, None, members, True, notice)


# Picks the best favorite team. Complete favorites are preferred: the highest total score wins,
# ties go to the lower team_id. If none is complete, the best-scoring incomplete favorite is
# shown instead (marked complete: False, with a notice) so the trainer sees why it can't be
# used yet. With no favorites at all, the candidate is empty with a notice.
def best_favorite(teams, boosted, roster_count):
    if not teams:
        return _candidate("favorite", None, None, [], False, "You have no favorite teams yet.")

    candidates = []
    for team in teams:
        members = [_member(m, m["slot"], boosted) for m in sorted(team["members"], key=lambda m: m["slot"])]
        complete = is_team_complete(len(members), roster_count)
        candidates.append((team, members, complete))

    pool = [c for c in candidates if c[2]] or candidates
    team, members, complete = max(
        pool, key=lambda c: (sum(m["score"] for m in c[1]), -c[0]["team_id"])
    )
    notice = None
    if not complete:
        notice = (f"This team needs {required_team_size(roster_count)} Pokémon "
                  "before it can be used on an expedition.")
    return _candidate("favorite", team["team_id"], team["team_name"], members, complete, notice)
