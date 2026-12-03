"""Rank a complete set of single-action counterfactuals against the same baseline.

Raw measures are exact numbers. The caller chooses the primary and secondary
quantities and supplies their baselines in that order. No cutoffs enter the
ranking. Element directions are projections of single-action changes.
"""
from collections.abc import Mapping
from decimal import Decimal
from fractions import Fraction
from itertools import combinations


ELEMENTS = ('木', '火', '土', '金', '水')
STEM_ELEMENTS = dict(zip('甲乙丙丁戊己庚辛壬癸', '木木火火土土金金水水'))
PLACEMENTS = ('visible', 'hidden')


def _number(value, field):
    if isinstance(value, bool) or not isinstance(value, (Fraction, int, str, Decimal)):
        raise ValueError(f'{field} must be an exact number (integer, fraction or decimal string)')
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError(f'invalid exact number for {field}') from exc


def _changes(primary, secondary, probes):
    baseline_primary = _number(primary, 'baseline primary')
    baseline_secondary = _number(secondary, 'baseline secondary')
    if probes is None or isinstance(probes, (Mapping, str, bytes)):
        raise ValueError('probes must be a sequence of 20 single actions')
    try:
        probes = iter(probes)
    except TypeError as exc:
        raise ValueError('probes must be iterable') from exc

    changes = {}
    for probe in probes:
        if not isinstance(probe, Mapping):
            raise ValueError('each probe must contain stem, placement, primary and secondary')
        stem, placement = probe.get('stem'), probe.get('placement')
        if not isinstance(stem, str) or stem not in STEM_ELEMENTS or placement not in PLACEMENTS:
            raise ValueError('invalid single-action stem or placement')
        actor = (stem, placement)
        if actor in changes:
            raise ValueError(f'duplicate single action: {stem} {placement}')
        changes[actor] = (_number(probe.get('primary'), 'probe primary') - baseline_primary,
                          _number(probe.get('secondary'), 'probe secondary') - baseline_secondary)
    if len(changes) != len(STEM_ELEMENTS) * len(PLACEMENTS):
        raise ValueError('all 20 single actions must be present')
    return changes


def _top_rows(scored, k, scope):
    if k is None:
        k = 3
    if type(k) is not int or k < 1:
        raise ValueError('k must be a positive integer')
    scored.sort(key=lambda item: item[0], reverse=True)
    rows = []
    previous = None
    for seat, (key, row) in enumerate(scored, 1):
        if key != previous:
            if seat > k:
                break
            rank = seat
            previous = key
        rows.append(dict(rank=rank, **row))
    return dict(scope=scope, k=k, candidate_count=len(scored), rows=rows)


def rank_actions(primary, secondary, probes, k=3):
    """Rank all 20 observed one-action changes. Preserve ties at the last seat."""
    changes = _changes(primary, secondary, probes)
    scored = []
    for stem, element in STEM_ELEMENTS.items():
        for placement in PLACEMENTS:
            gain = changes[(stem, placement)]
            row = dict(stem=stem, placement=placement, element=element,
                       delta_primary=str(gain[0]), delta_secondary=str(gain[1]))
            scored.append((gain, row))
    return _top_rows(scored, k, 'single_action')


def rank_directions(primary, secondary, probes, k=3):
    """Rank the 32 unit directions formed from the five best element responses.

    For each element, select the largest pair (primary gain, secondary gain)
    in lexicographic order. A direction with n active elements has a score
    equal to the sum of their pairs divided by sqrt(n). This adds measured
    single-action gains, so it does not compute a joint counterfactual.
    The empty direction represents the unchanged baseline with score (0, 0).
    """
    changes = _changes(primary, secondary, probes)
    best = {}
    for element in ELEMENTS:
        actors = [(stem, place) for stem, member in STEM_ELEMENTS.items() if member == element
                  for place in PLACEMENTS]
        best_gain = max(changes[actor] for actor in actors)
        best[element] = (best_gain, [actor for actor in actors if changes[actor] == best_gain])

    scored = []
    for size in range(len(ELEMENTS) + 1):
        for elements in combinations(ELEMENTS, size):
            primary_sum = sum((best[e][0][0] for e in elements), Fraction(0))
            secondary_sum = sum((best[e][0][1] for e in elements), Fraction(0))
            divisor_squared = max(1, size)
            # sign(x) * x² / n orders x / sqrt(n) exactly, including negatives.
            key = tuple(s * abs(s) / divisor_squared for s in (primary_sum, secondary_sum))
            representatives = {e: [dict(stem=stem, placement=placement) for stem, placement in best[e][1]]
                               for e in elements}
            row = dict(elements=list(elements), primary_sum=str(primary_sum), secondary_sum=str(secondary_sum),
                       divisor_squared=divisor_squared, representatives=representatives)
            scored.append((key, row))
    return _top_rows(scored, k, 'element_direction_projection')
