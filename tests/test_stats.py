import pandas as pd

from stats.build import OUT, build, check
from stats.compute import team_stats, wrestler_stats

M = build()
S = wrestler_stats(M).set_index("wrestler")


def rec(name):
    r = S.loc[name]
    return f"{r.wins}-{r.losses}"


def event_rec(name, event_id):
    m = M[(M.wrestler == name) & (M.event_id == event_id) & ~M.how.isin(["FOR", "DFF"])]
    return f"{(m.result == 'W').sum()}-{(m.result == 'L').sum()}"


def test_sources_pass_checks_and_saved_file_is_current():
    assert check(M) == []
    saved = pd.read_csv(OUT, dtype={"bout": str})
    assert len(saved) == len(M) == 236
    assert saved.wrestler.tolist() == M.wrestler.tolist()


def test_every_roster_wrestler_gets_a_row():
    assert len(S) == 47
    assert set(S[S.matches == 0].index) == {"Josias Daniels", "Nick Franzen", "Tyler Hildebrandt",
                                             "Jonathan Majoub", "Owen Pavao"}


def test_records_match_sacred_heart_cliff_keen_recap():
    # Recap: Gilchrist 2-2, Lettini 1-2, eight others 0-2.
    assert event_rec("Brendan Gilchrist", "2026-12-04-cliff-keen") == "2-2"
    assert event_rec("Felix Lettini", "2026-12-04-cliff-keen") == "1-2"
    for name in ["Austin Zimmerman", "Anthony Clem", "Joe Clem", "John Sheehy", "Jack DiBenedetto",
                 "Jayden D'Ambrosio", "Henry Downing", "Kevin Taylor"]:
        assert event_rec(name, "2026-12-04-cliff-keen") == "0-2", name


def test_dual_bouts_add_up_to_the_box_scores():
    duals = M[M.kind == "dual"]
    assert duals.groupby("event_id").size().eq(10).all()
    won = duals[duals.result == "W"].groupby("event_id").size().reindex(duals.event_id.unique(), fill_value=0)
    assert won.to_dict() == {"2026-10-31-hofstra": 2, "2026-11-07-bloomsburg": 0, "2026-11-07-liu": 5,
                             "2026-11-14-davidson": 1, "2026-11-22-mercyhurst": 6}


def test_forfeits_stay_out_of_the_record():
    g = S.loc["Brendan Gilchrist"]
    assert rec("Brendan Gilchrist") == "6-3"
    assert (g.falls, g.tech_falls, g.majors, g.decisions) == (2, 0, 2, 2)
    assert round(g.bonus_pct, 1) == 44.4
    o = S.loc["Owen Anderson"]
    assert o.record == "1-6" and rec("Owen Anderson") == "0-6" and o.pinned == 4
    assert o.win_pct == 14.3 and o.win_pct_no_forfeits == 0
    assert S.loc["Jack DiBenedetto"].record == "0-9"


def test_injury_default_and_dq_count_as_losses():
    assert rec("Dominick Kraemer") == "0-3"
    assert rec("Braxton Fries-Appello") == "0-3"


def test_team_numbers():
    t = team_stats(M)
    assert (t["dual_wins"], t["dual_losses"]) == (2, 3)
    assert t["teammate_bouts"] == 5
    # Team record vs other teams + bouts between teammates = every counted individual result.
    assert t["wins"] + t["losses"] + 2 * t["teammate_bouts"] == int(S.matches.sum())


def test_takedowns_come_from_flo_scoring_for_tournament_bouts():
    real = M[~M.how.isin(["FOR", "DFF"])]
    tourn = real[real.kind == "tournament"]
    unscored = tourn[tourn.td_for.isna()]
    # Only the two Big Red bouts where the scorer entered points without naming the move.
    assert sorted(unscored.bout) == ["159", "63"]
    assert real[real.kind == "dual"].td_for.isna().all()
    assert M[M.how == "FOR"].td_for.isna().all()


def test_takedown_totals():
    g = S.loc["Brendan Gilchrist"]
    assert (g.takedowns, g.takedowns_allowed, g.td_matches) == (6, 12, 4)
    o = S.loc["Owen Anderson"]
    assert (o.takedowns, o.takedowns_allowed, o.td_matches) == (0, 11, 6)
    # A bout between teammates gives one wrestler's takedowns to the other as takedowns allowed.
    a = M[(M.bout == "31") & (M.event_id == "2026-11-22-big-red")].set_index("wrestler")
    assert a.loc["Jack DiBenedetto", "td_for"] == a.loc["Connor MacDonald", "td_against"]


def test_team_leaders():
    from stats.compute import leaders
    lead = leaders(wrestler_stats(M))
    assert lead["total_wins"] == {"Brendan Gilchrist"}
    assert lead["takedowns"] == {"Jake Samuels"}
    assert lead["tech_falls"] == {"Connor MacDonald", "Jake Samuels"}  # ties all get gold
    # Rate stats need 5 matches: Gilchrist has the best TD/match but only 4 scored matches.
    assert "Brendan Gilchrist" not in lead["td_per_match"]
