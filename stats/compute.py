"""Season stats for every wrestler on the roster, and for the team.

How results count:
  - Each wrestler's record counts forfeits, like an official record. A second record leaves them out.
  - Win % comes from that record, forfeits included.
  - Bonus % and every other rate leave forfeits out, since nobody wrestled.
  - Double forfeits (DFF) count for no one.
  - Injury defaults (INJ) and disqualifications (DQ) are real results and count.
  - Bonus wins are falls, tech falls and major decisions.
  - Bonus % = bonus wins / matches, the way WrestleStat shows it.
  - Team points use dual meet scoring: fall, default or DQ 6, tech fall 5, major 4, decision 3.
"""
import pandas as pd

from stats.build import DATA, build, load_roster

DUAL_POINTS = {"FALL": 6, "INJ": 6, "DQ": 6, "FOR": 6, "TF": 5, "MD": 4, "DEC": 3}
BONUS = {"FALL", "TF", "MD"}


SCORING = ["td_for", "td_against", "esc_for", "esc_against", "rev_for", "rev_against", "nf_for", "nf_against"]


def load_matches() -> pd.DataFrame:
    path = DATA / "matches.csv"
    df = pd.read_csv(path, dtype={"bout": str}) if path.exists() else build()
    for col in ("shu_pts", "opp_pts", *SCORING):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def wrestler_stats(matches: pd.DataFrame) -> pd.DataFrame:
    roster = load_roster()
    rows = []
    for r in roster.itertuples():
        m = matches[matches.wrestler == r.name]
        real = m[~m.how.isin(["FOR", "DFF"])]
        wins, losses = real[real.result == "W"], real[real.result == "L"]
        n = len(real)
        won = wins.how.value_counts()
        lost = losses.how.value_counts()
        bonus = int(sum(won.get(h, 0) for h in BONUS))
        pts_for = int(sum(DUAL_POINTS[h] for h in wins.how))
        pts_against = int(sum(DUAL_POINTS[h] for h in losses.how))
        scored = real.dropna(subset=["shu_pts", "opp_pts"])
        fw = m[(m.how == "FOR") & (m.result == "W")]
        fl = m[(m.how == "FOR") & (m.result == "L")]
        weights = sorted(m.weight.unique())
        scored_moves = real.dropna(subset=["td_for"])
        td_n = len(scored_moves)
        rows.append({
            "wrestler": r.name,
            "year": r.year,
            "weights": "/".join(str(w) for w in weights) or r.roster_weight,
            "main_weight": int(m.weight.mode().iloc[0]) if len(m) else None,
            "matches": n,
            "record": f"{len(wins) + len(fw)}-{len(losses) + len(fl)}",
            "total_wins": len(wins) + len(fw),
            "total_losses": len(losses) + len(fl),
            "total_matches": n + len(fw) + len(fl),
            "record_no_forfeits": f"{len(wins)}-{len(losses)}",
            "wins": len(wins),
            "losses": len(losses),
            "win_pct": pct(len(wins) + len(fw), n + len(fw) + len(fl)),
            "win_pct_no_forfeits": pct(len(wins), n),
            "falls": int(won.get("FALL", 0)),
            "tech_falls": int(won.get("TF", 0)),
            "majors": int(won.get("MD", 0)),
            "decisions": int(won.get("DEC", 0)),
            "other_wins": int(won.get("INJ", 0) + won.get("DQ", 0)),
            "bonus_wins": bonus,
            "bonus_pct": pct(bonus, n),
            "bonus_share_of_wins": pct(bonus, len(wins)),
            "pinned": int(lost.get("FALL", 0)),
            "teched": int(lost.get("TF", 0)),
            "majored": int(lost.get("MD", 0)),
            "lost_by_dec": int(lost.get("DEC", 0)),
            "bonus_given_up": int(sum(lost.get(h, 0) for h in BONUS)),
            "team_pts_for": pts_for,
            "team_pts_against": pts_against,
            "net_team_pts_per_match": round((pts_for - pts_against) / n, 2) if n else None,
            "match_pts_for": int(scored.shu_pts.sum()) if len(scored) else 0,
            "match_pts_against": int(scored.opp_pts.sum()) if len(scored) else 0,
            "avg_margin": round((scored.shu_pts - scored.opp_pts).mean(), 1) if len(scored) else None,
            "dual_record": f"{(real.kind.eq('dual') & real.result.eq('W')).sum()}-"
                           f"{(real.kind.eq('dual') & real.result.eq('L')).sum()}",
            "tournament_record": f"{(real.kind.eq('tournament') & real.result.eq('W')).sum()}-"
                                 f"{(real.kind.eq('tournament') & real.result.eq('L')).sum()}",
            "open_record": f"{(real.kind.eq('open') & real.result.eq('W')).sum()}-"
                           f"{(real.kind.eq('open') & real.result.eq('L')).sum()}",
            "forfeit_wins": len(fw),
            "forfeit_losses": len(fl),
            "td_matches": td_n,
            "td_missing": n - td_n,
            "takedowns": int(scored_moves.td_for.sum()) if td_n else None,
            "takedowns_allowed": int(scored_moves.td_against.sum()) if td_n else None,
            "td_per_match": round(scored_moves.td_for.sum() / td_n, 2) if td_n else None,
            "td_allowed_per_match": round(scored_moves.td_against.sum() / td_n, 2) if td_n else None,
            "escapes": int(scored_moves.esc_for.sum()) if td_n else None,
            "reversals": int(scored_moves.rev_for.sum()) if td_n else None,
            "near_falls": int(scored_moves.nf_for.sum()) if td_n else None,
            "near_falls_allowed": int(scored_moves.nf_against.sum()) if td_n else None,
        })
    return pd.DataFrame(rows)


# Columns that get a team leader, and what has to be true for a wrestler to qualify.
# Counting stats need only a nonzero value. Percentages and per-match stats need MIN_MATCHES,
# so a guy who went 1-0 doesn't lead win % over a starter.
MIN_MATCHES = 5
LEADER_STATS = {
    "total_matches": "count", "total_wins": "count", "wins": "count", "falls": "count", "tech_falls": "count", "majors": "count",
    "decisions": "count", "takedowns": "count",
    "win_pct": "matches", "bonus_pct": "matches", "net_team_pts_per_match": "matches",
    "td_per_match": "td_matches",
}


def leaders(stats: pd.DataFrame) -> dict:
    """{stat: set of wrestlers tied for the team lead}. A stat nobody has scored in has no leader."""
    out = {}
    for col, rule in LEADER_STATS.items():
        pool = stats.dropna(subset=[col])
        if rule != "count":
            pool = pool[pool[rule] >= MIN_MATCHES]
        if pool.empty:
            out[col] = set()
            continue
        best = pool[col].max()
        out[col] = set(pool[pool[col] == best].wrestler) if (rule != "count" or best > 0) else set()
    return out


def team_stats(matches: pd.DataFrame) -> dict:
    events = pd.read_csv(DATA / "events.csv")
    duals = events[events.kind == "dual"]
    real = matches[~matches.how.isin(["FOR", "DFF"])]
    # A bout between two Sacred Heart wrestlers shows up twice (one W, one L). Count it once.
    intra = real[real.opponent_team == "Sacred Heart"]
    outside = real[real.opponent_team != "Sacred Heart"]
    wins = outside[outside.result == "W"]
    return {
        "dual_wins": int((duals.shu_score > duals.opp_score).sum()),
        "dual_losses": int((duals.shu_score < duals.opp_score).sum()),
        "events": len(events),
        "wrestlers_used": int(matches.wrestler.nunique()),
        "bouts": len(outside),
        "wins": len(wins),
        "losses": int((outside.result == "L").sum()),
        "win_pct": pct(len(wins), len(outside)),
        "falls": int((wins.how == "FALL").sum()),
        "tech_falls": int((wins.how == "TF").sum()),
        "majors": int((wins.how == "MD").sum()),
        "decisions": int((wins.how == "DEC").sum()),
        "bonus_pct": pct(int(wins.how.isin(BONUS).sum()), len(outside)),
        "times_pinned": int(((outside.result == "L") & (outside.how == "FALL")).sum()),
        "td_bouts": int(outside.td_for.notna().sum()),
        "takedowns": int(outside.td_for.sum()),
        "takedowns_allowed": int(outside.td_against.sum()),
        "teammate_bouts": len(intra) // 2,
        "through": matches.date.max(),
    }


if __name__ == "__main__":
    m = load_matches()
    s = wrestler_stats(m)
    cols = ["wrestler", "weights", "wins", "losses", "win_pct", "falls", "tech_falls", "majors",
            "decisions", "bonus_pct", "net_team_pts_per_match", "record"]
    print(s[s.matches > 0].sort_values(["wins", "win_pct"], ascending=False)[cols].to_string(index=False))
    print(team_stats(m))
