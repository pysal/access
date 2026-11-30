"""Regression tests for pysal/access #79 + #25.

1. fca.py functions honor the `supply_index` kwarg instead of hardcoding "geoid".
2. three_stage_fca does not mutate the caller's cost_df.
"""
import pandas as pd

import access.fca as fca


class _Spy:
    def __init__(self, real):
        self.real = real
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append(kwargs.get("loc_index"))
        return self.real(*args, **kwargs)


def test_two_stage_fca_honors_supply_index():
    spy = _Spy(fca.weighted_catchment)
    real = fca.weighted_catchment
    fca.weighted_catchment = spy
    try:
        demand_df = pd.DataFrame(
            {"demand": [10.0, 20.0]}, index=["d1", "d2"]
        )
        demand_df.index.name = "geoid"
        supply_df = pd.DataFrame({"supply": [1.0]}, index=["s1"])
        supply_df.index.name = "sp_id"  # NOT geoid
        cost_df = pd.DataFrame(
            {"origin": ["d1", "d1", "d2", "d2"],
             "dest": ["s1", "s1", "s1", "s1"],
             "cost": [1.0, 1.0, 1.0, 1.0]}
        )
        fca.two_stage_fca(
            demand_df, supply_df, cost_df, max_cost=10,
            supply_index="sp_id", weight_fn=lambda c: 1.0,
        )
        # first weighted_catchment call uses demand_index; the second
        # (over the supply frame) must use supply_index, not "geoid"
        assert "sp_id" in spy.calls, f"loc_index kwargs seen: {spy.calls}"
        assert "geoid" not in spy.calls[1:], f"hardcoded geoid in calls: {spy.calls}"
    finally:
        fca.weighted_catchment = real


def test_three_stage_fca_honors_supply_index():
    spy = _Spy(fca.weighted_catchment)
    real = fca.weighted_catchment
    fca.weighted_catchment = spy
    try:
        demand_df = pd.DataFrame(
            {"demand": [10.0, 20.0]}, index=["d1", "d2"]
        )
        demand_df.index.name = "geoid"
        supply_df = pd.DataFrame({"supply": [1.0]}, index=["s1"])
        supply_df.index.name = "sp_id"
        cost_df = pd.DataFrame(
            {"origin": ["d1", "d1", "d2", "d2"],
             "dest": ["s1", "s1", "s1", "s1"],
             "cost": [1.0, 1.0, 1.0, 1.0]}
        )
        fca.three_stage_fca(
            demand_df, supply_df, cost_df, max_cost=10,
            supply_index="sp_id", weight_fn=lambda c: 1.0,
        )
        assert "geoid" not in spy.calls[1:], f"hardcoded geoid in calls: {spy.calls}"
    finally:
        fca.weighted_catchment = real


def test_three_stage_fca_does_not_mutate_cost_df():
    demand_df = pd.DataFrame({"demand": [10.0, 20.0]}, index=["d1", "d2"])
    demand_df.index.name = "geoid"
    supply_df = pd.DataFrame({"supply": [1.0]}, index=["s1"])
    supply_df.index.name = "geoid"
    cost_df = pd.DataFrame(
        {"origin": ["d1", "d1", "d2", "d2"],
         "dest": ["s1", "s1", "s1", "s1"],
         "cost": [1.0, 1.0, 1.0, 1.0]}
    )
    before = list(cost_df.columns)
    fca.three_stage_fca(
        demand_df, supply_df, cost_df, max_cost=10, weight_fn=lambda c: 1.0
    )
    assert list(cost_df.columns) == before, (
        f"caller cost_df mutated: gained {set(cost_df.columns) - set(before)}"
    )
