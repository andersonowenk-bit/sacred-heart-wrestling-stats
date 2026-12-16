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
    assert len(saved) == len(M) == 296
    assert saved.wrestler.tolist() == M.wrestler.tolist()


def test_every_roster_wrestler_gets_a_row():
    assert len(S) == 47
    assert set(S[S.matches == 0].index) == {"Jonathan Majoub", "Owen Pavao"}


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
    assert won.to_dict() == {"2026-10-31-hofstra": 2, "2026-11-07-bloomsburg": 0, "2026-11-07-liu": 6,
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


def test_dual_team_points_add_up_to_the_final_scores():
    P = {"FALL": 6, "INJ": 6, "DQ": 6, "FOR": 6, "TF": 5, "MD": 4, "DEC": 3}
    events = pd.read_csv("data/events.csv").set_index("event_id")
    for ev, g in M[M.kind == "dual"].groupby("event_id"):
        shu = sum(P[h] for h in g[g.result == "W"].how)
        opp = sum(P[h] for h in g[g.result == "L"].how)
        final = (events.loc[ev, "shu_score"], events.loc[ev, "opp_score"])
        if ev == "2026-11-14-davidson":
            # The bouts give Davidson 35; the final is 34. The recap doesn't say why.
            assert (shu, opp) == (3, 35) and final == (3, 34)
        else:
            assert (shu, opp) == final, ev


def test_injury_default_and_dq_count_as_losses():
    assert rec("Dominick Kraemer") == "0-5"
    # Braxton: lost to Hofstra, beat LIU 18-2 (the recap had it backwards), DQ loss at Davidson.
    assert rec("Braxton Fries-Appello") == "1-2"
    assert S.loc["Braxton Fries-Appello"].tech_falls == 1


def test_opens_count():
    opens = M[M.kind == "open"]
    assert opens.groupby("event_id").size().to_dict() == {
        "2026-11-01-esu-open": 8, "2026-11-01-princeton-open": 13, "2026-11-21-bridgeport-open": 2,
        "2026-12-06-patriot-open": 4, "2026-12-12-nassau-open": 23, "2026-12-12-scott-viera-open": 10}
    t = S.loc["Joe Tornambe"]
    assert t.open_record == "1-4" and t.dual_record == "1-1" and t.tournament_record == "0-3"
    assert S.loc["John Hildebrandt"].open_record == "4-0"
    # Nassau lists everyone as plain Unattached; only roster names count.
    assert not opens.wrestler.isin(["Jomar Mena", "Tommy Aiello", "Danny Church"]).any()
    hook = opens[(opens.wrestler == "Nolan Hook") & (opens.opponent == "Jomar Mena")]
    assert hook.opponent_team.tolist() == ["Unattached"]
    # Medical forfeits at opens are forfeit losses: in the record, not in the rates.
    assert S.loc["Anthony Clem"].forfeit_losses == 1 and S.loc["Will Schmitt"].forfeit_losses == 1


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
    assert real[real.kind.isin(["dual", "open"])].td_for.isna().all()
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
    # Takedowns only exist for the matches Flo logged move by move, so they don't get a crown.
    assert "takedowns" not in lead and "td_per_match" not in lead
    assert lead["tech_falls"] == {"Anthony Clem"}
    assert lead["falls"] == {"John Hildebrandt"}
    assert lead["win_pct"] == {"AJ Falcone", "Brendan Gilchrist"}  # ties all get a crown
    # Rate stats need 5 matches.
    assert all(S.loc[w].matches >= 5 for w in lead["win_pct"] | lead["bonus_pct"] | lead["net_team_pts_per_match"])
