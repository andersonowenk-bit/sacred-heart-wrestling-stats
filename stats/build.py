"""Combine every source into data/matches.csv, one row per Sacred Heart wrestler per bout.

Sources:
  data/raw/flo/<event_id>.txt   tournament lines copied from FloWrestling results
  data/bouts.csv                 dual meet bouts, typed in from Sacred Heart's box scores
  data/events.csv                one row per event (date, name, dual or tournament, source link)
  data/aliases.csv               spellings in the sources mapped to roster names

Run:  python -m stats.build
"""
import sys
from pathlib import Path

import pandas as pd

from stats.parse import parse_file
from stats import scoring

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FLO = DATA / "raw" / "flo"
OUT = DATA / "matches.csv"

COLUMNS = ["event_id", "date", "event", "kind", "weight", "round", "bout", "wrestler", "opponent",
           "opponent_team", "result", "how", "shu_pts", "opp_pts", "time", "note", "source",
           "td_for", "td_against", "esc_for", "esc_against", "rev_for", "rev_against", "nf_for", "nf_against"]
HOWS = {"FALL", "TF", "MD", "DEC", "FOR", "INJ", "DQ", "DFF"}


def load_events() -> pd.DataFrame:
    return pd.read_csv(DATA / "events.csv", dtype=str).fillna("")


def load_roster() -> pd.DataFrame:
    return pd.read_csv(DATA / "roster.csv", dtype=str).fillna("")


def aliases() -> dict:
    a = pd.read_csv(DATA / "aliases.csv", dtype=str)
    return dict(zip(a.seen_as, a.roster_name))


def _split_score(score: str):
    if not isinstance(score, str) or "-" not in score:
        return None, None
    a, b = score.split("-", 1)
    return int(a), int(b)


def dual_rows() -> list[dict]:
    rows = []
    for r in pd.read_csv(DATA / "bouts.csv", dtype=str).fillna("").itertuples():
        w, l = _split_score(r.score)
        won = r.result == "W"
        rows.append({
            "event_id": r.event_id, "weight": int(r.weight), "round": "Dual", "bout": "",
            "wrestler": r.wrestler, "opponent": r.opponent, "opponent_team": r.opponent_team,
            "result": r.result, "how": r.how,
            "shu_pts": (w if won else l), "opp_pts": (l if won else w),
            "time": r.time, "note": r.note,
        })
    return rows


def on_roster_check():
    """A function that says whether a name (as a source spells it) is on the Sacred Heart roster."""
    names, roster = aliases(), set(load_roster().name)
    return lambda name: names.get(name, name) in roster


def tournament_rows(events: pd.DataFrame) -> list[dict]:
    rows = []
    known = set(events.event_id)
    on_roster = on_roster_check()
    for path in sorted(FLO.glob("*.txt")):
        if path.stem not in known:
            raise ValueError(f"{path.name} has no matching event_id in data/events.csv")
        for row in parse_file(path.read_text(), on_roster):
            rows.append({"event_id": path.stem, **row})
    return rows


def build() -> pd.DataFrame:
    events = load_events().set_index("event_id")
    names = aliases()
    df = pd.DataFrame(dual_rows() + tournament_rows(events.reset_index()))
    for col in ("wrestler", "opponent"):
        df[col] = df[col].map(lambda n: names.get(n, n))
    df["date"] = df.event_id.map(events.date)
    df["event"] = df.event_id.map(events.name)
    df["kind"] = df.event_id.map(events.kind)
    df["source"] = df.event_id.map(events.source)
    for col in ("shu_pts", "opp_pts"):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    df = add_scoring(df, names)
    # Match order inside an event: round number for pool and round-robin events ("Round 3", "RR Rnd 3"),
    # bout number for brackets ("Champ. Round 1", "Quarterfinal" and so on, where bouts are numbered in order).
    rnd = df["round"].str.extract(r"^(?:RR Rnd|Round) (\d+)$")[0].astype(float).fillna(0)
    bout = pd.to_numeric(df.bout.str.extract(r"(\d+)")[0], errors="coerce").fillna(0)
    df = df.assign(_r=rnd, _b=bout).sort_values(["date", "event_id", "wrestler", "_r", "_b"], kind="stable")
    return df[COLUMNS].reset_index(drop=True)


def add_scoring(df: pd.DataFrame, names: dict) -> pd.DataFrame:
    """Attach takedowns and other scoring moves to each bout that has them."""
    sc = scoring.per_wrestler(names, on_roster_check())
    df = df.merge(sc.drop(columns="scored_win"), on=["event_id", "bout", "wrestler"], how="left")
    man = scoring.manual()
    if len(man):
        df = df.merge(man, on=["event_id", "wrestler", "opponent"], how="left")
        df["td_for"] = df.td_for.fillna(df.manual_td_for)
        df["td_against"] = df.td_against.fillna(df.manual_td_against)
        df = df.drop(columns=["manual_td_for", "manual_td_against"])
    for col in COLUMNS[-8:]:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    return df


def scoring_problems(df: pd.DataFrame) -> list[str]:
    """Every Flo scoring line must match a bout, and the winner must agree with the result."""
    problems = []
    sc = scoring.per_wrestler(aliases(), on_roster_check())
    keyed = df.set_index(["event_id", "bout", "wrestler"])
    for r in sc.itertuples():
        key = (r.event_id, r.bout, r.wrestler)
        if key not in keyed.index:
            problems.append(f"Scoring for bout {r.bout} ({r.wrestler}) at {r.event_id} has no matching result")
            continue
        result = keyed.loc[key, "result"]
        if (result == "W") != r.scored_win:
            problems.append(f"Bout {r.bout} at {r.event_id}: Flo's scoring panel and the result disagree on who won")
    return problems


def check(df: pd.DataFrame) -> list[str]:
    """Problems that would make a number on the dashboard wrong."""
    problems = []
    roster = set(load_roster().name)
    for name in sorted(set(df.wrestler) - roster):
        problems.append(f"{name} isn't on the roster. Add a line to data/aliases.csv or data/roster.csv.")
    if missing := set(df.event_id) - set(load_events().event_id):
        problems.append(f"Unknown event_id(s): {sorted(missing)}")
    if bad := set(df.how) - HOWS:
        problems.append(f"Unknown result type(s): {sorted(bad)}")
    if bad := set(df.result) - {"W", "L", "NC"}:
        problems.append(f"Result must be W, L or NC: {sorted(bad)}")
    problems += scoring_problems(df)
    dup = df[df.duplicated(["event_id", "wrestler", "opponent", "round", "bout"], keep=False)]
    for r in dup.itertuples():
        problems.append(f"Duplicate bout: {r.event_id} {r.wrestler} vs {r.opponent}")
    return problems


def margin_notes(df: pd.DataFrame) -> list[str]:
    """Bouts where the result type and the score margin disagree (kept as the source labels them)."""
    notes = []
    scored = df.dropna(subset=["shu_pts", "opp_pts"])
    for r in scored.itertuples():
        margin = abs(int(r.shu_pts) - int(r.opp_pts))
        expected = "TF" if margin >= 15 else "MD" if margin >= 8 else "DEC"
        if r.how in ("DEC", "MD", "TF") and r.how != expected and not r.note:
            notes.append(f"{r.date} {r.event}: {r.wrestler} vs {r.opponent} is listed as {r.how} "
                         f"with a {margin}-point margin ({r.shu_pts}-{r.opp_pts})")
    return notes


def main():
    df = build()
    problems = check(df)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df)} rows for {df.wrestler.nunique()} wrestlers across {df.event_id.nunique()} events "
          f"to {OUT.relative_to(ROOT)}")
    for n in margin_notes(df):
        print("Note:", n)


if __name__ == "__main__":
    main()
