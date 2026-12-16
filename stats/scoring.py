"""Takedowns, escapes, reversals and near falls per bout.

Two kinds of source files, both from FloWrestling's bout panel (click a bout on an event's results or bracket):

  data/raw/flo_scoring/<event_id>.txt      counts per bout, tallied when the panel was read (the first three
                                           tournaments)
  data/raw/flo_transcripts/<event_id>.txt  every scoring move in order, tallied here (duals and opens)

A bout's moves are only used when they can be trusted: no points entered without a move name that could be a
takedown or a near fall (+3, +4), no correction big enough to wipe out a takedown, and the moves add up to the
final score Flo shows. Anything else counts as not logged. Bouts can also be added by hand in data/takedowns.csv
when someone logs them from film.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FLO_SCORING = DATA / "raw" / "flo_scoring"
FLO_TRANSCRIPTS = DATA / "raw" / "flo_transcripts"

FIELDS = ["bout", "top", "top_team", "bottom", "bottom_team", "winner", "entries",
          "td_top", "td_bottom", "esc_top", "esc_bottom", "rev_top", "rev_bottom", "nf_top", "nf_bottom",
          "pts_top", "pts_bottom", "unlabeled"]
MOVES = ["td", "esc", "rev", "nf"]
SHU = "Sacred Heart"


def read_file(path: Path) -> pd.DataFrame:
    rows = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        if len(parts) != len(FIELDS):
            raise ValueError(f"{path.name}: expected {len(FIELDS)} fields, got {len(parts)}: {line!r}")
        rows.append(dict(zip(FIELDS, parts)))
    df = pd.DataFrame(rows, columns=FIELDS)
    for col in FIELDS[6:]:
        df[col] = df[col].astype(int)
    return df


TX_FIELDS = ["bout", "top", "top_team", "top_won", "bottom", "bottom_team", "bottom_won", "result",
             "top_score", "bottom_score", "moves"]
TOKEN = re.compile(r"[tb]\.(?:\[[^\]]*\]|[A-Z]+)\d*")
ENTRY = re.compile(r"^(?P<side>[tb])\.(?:(?P<code>TD|E|R|N|RT|S|P|C)|\[(?P<raw>[^\]]*)\])(?P<pts>\d+)?$")
MOVE_CODES = {"TD": "td", "E": "esc", "R": "rev", "N": "nf"}
TEAM_LINE = re.compile(r"^#\s*sacred heart team:\s*(?P<team>[^,]+?)\s*(?P<only>,\s*roster names only)?\s*$", re.I)
SHU_TEAM = re.compile(r"sacred ?heart", re.I)


def tally(moves: str, top_score: str, bottom_score: str) -> dict:
    """Counts for one bout's moves, plus the reasons (if any) its moves can't be trusted."""
    c = {f"{m}_{s}": 0 for m in MOVES for s in ("top", "bottom")}
    pts = {"top": 0, "bottom": 0}      # everything that changes the score
    penalty = {"top": 0, "bottom": 0}  # +1 and +2 entered without a move name: penalty points
    fixes = {"top": [], "bottom": []}  # corrections like -1 or -4
    problems = []  # (side, why)
    tokens = TOKEN.findall(moves)
    if " ".join(tokens) != moves.strip():
        raise ValueError(f"Can't read moves {moves!r}")
    for tok in tokens:
        m = ENTRY.match(tok)
        if not m:
            raise ValueError(f"Can't read move {tok!r}")
        side = "top" if m["side"] == "t" else "bottom"
        val = int(m["pts"]) if m["pts"] else 0
        if m["code"] in MOVE_CODES:
            c[f"{MOVE_CODES[m['code']]}_{side}"] += 1
            pts[side] += val
        elif m["code"] == "RT":
            pts[side] += val
        elif m["code"]:
            continue  # stalling, penalty, caution: the points show up as a separate entry
        elif pen := re.fullmatch(r"Penalty (\d+)", m["raw"]):
            # Some scorers log the penalty on the side that committed it; the point goes to the other wrestler.
            other = "bottom" if side == "top" else "top"
            pts[other] += int(pen[1])
            penalty[other] += int(pen[1])
        elif re.fullmatch(r"[+-]\d+", m["raw"]):
            n = int(m["raw"])
            pts[side] += n
            if n >= 3:
                problems.append((side, f"{side} has {m['raw']} with no move name (a takedown or a near fall?)"))
            elif n > 0:
                penalty[side] += n
            else:
                fixes[side].append(-n)
        elif val:
            problems.append((side, f"{side} has {val} points for {m['raw']!r}"))
    for side in ("top", "bottom"):
        # A correction of 3 or more could be taking back a takedown, unless penalty points cover it.
        if sum(fixes[side]) >= 3 and sum(fixes[side]) > penalty[side]:
            problems.append((side, f"{side} has corrections of {sum(fixes[side])} that could undo a takedown"))
    final = {"top": top_score, "bottom": bottom_score}
    for side in ("top", "bottom"):
        if str(final[side]).isdigit() and pts[side] != int(final[side]):
            problems.append((side, f"{side}'s moves add up to {pts[side]}, but the score is {final[side]}"))
    c["pts_top"], c["pts_bottom"] = pts["top"], pts["bottom"]
    # Each wrestler's own moves are judged on their own: a mess on the other side of the log doesn't change
    # how many takedowns this side scored, as long as this side's moves are clean and add up.
    c["bad_top"] = sum(1 for s, _ in problems if s == "top")
    c["bad_bottom"] = sum(1 for s, _ in problems if s == "bottom")
    c["problems"] = [why for _, why in problems]
    return c


def read_transcripts(path: Path, on_roster=None) -> pd.DataFrame:
    """One row per logged bout in a transcript file, with the same columns as read_file()."""
    teams, roster_only = [SHU_TEAM], set()
    rows = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if m := TEAM_LINE.match(line):
                teams.append(re.compile("^" + re.escape(m["team"]) + "$"))
                if m["only"]:
                    roster_only.add(m["team"])
            continue
        parts = line.split("|")
        if len(parts) != len(TX_FIELDS):
            raise ValueError(f"{path.name}: expected {len(TX_FIELDS)} fields, got {len(parts)}: {line!r}")
        r = dict(zip(TX_FIELDS, parts))
        if not r["moves"].strip():
            continue  # forfeits and bouts with no log
        for side in ("top", "bottom"):
            team = r[f"{side}_team"]
            shu = any(p.search(team) for p in teams)
            if shu and team in roster_only:
                shu = bool(on_roster and on_roster(r[side]))
            r[f"{side}_team"] = SHU if shu else team
        c = tally(r["moves"], r["top_score"], r["bottom_score"])
        if r["top_won"] or r["bottom_won"]:
            winner = "top" if r["top_won"] else "bottom"
        else:
            winner = "top" if int(r["top_score"]) > int(r["bottom_score"]) else "bottom"
        rows.append({"bout": r["bout"], "top": r["top"], "top_team": r["top_team"], "bottom": r["bottom"],
                     "bottom_team": r["bottom_team"], "winner": winner, "entries": len(TOKEN.findall(r["moves"])),
                     **{k: c[k] for k in FIELDS[7:17]}, "unlabeled": len(c["problems"]),
                     "bad_top": c["bad_top"], "bad_bottom": c["bad_bottom"], "problems": "; ".join(c["problems"])})
    return pd.DataFrame(rows, columns=FIELDS + ["bad_top", "bad_bottom", "problems"])


def all_bouts(on_roster=None) -> list[tuple[str, pd.DataFrame]]:
    """(event_id, bouts) for every scoring source."""
    out = [(p.stem, read_file(p)) for p in sorted(FLO_SCORING.glob("*.txt"))]
    out += [(p.stem, read_transcripts(p, on_roster)) for p in sorted(FLO_TRANSCRIPTS.glob("*.txt"))]
    return out


def per_wrestler(aliases: dict, on_roster=None) -> pd.DataFrame:
    """One row per Sacred Heart wrestler per scored bout, from his side of the mat."""
    out = []
    for event_id, bouts in all_bouts(on_roster):
        for r in bouts.itertuples():
            for me, them in (("top", "bottom"), ("bottom", "top")):
                if getattr(r, f"{me}_team") != SHU:
                    continue
                name = getattr(r, me)
                row = {"event_id": event_id, "bout": r.bout, "wrestler": aliases.get(name, name),
                       "scored_win": r.winner == me}
                # A scorer sometimes enters points without naming the move (+3, +4, or a -3 correction).
                # Those can't be split into takedowns and near falls, so that side counts as not scored.
                # Transcript files say which side the mess is on; the older count files don't, so there
                # the whole bout counts as not scored.
                mine_ok = getattr(r, f"bad_{me}", r.unlabeled) == 0
                theirs_ok = getattr(r, f"bad_{them}", r.unlabeled) == 0
                for m in MOVES:
                    row[f"{m}_for"] = getattr(r, f"{m}_{me}") if mine_ok else None
                    row[f"{m}_against"] = getattr(r, f"{m}_{them}") if theirs_ok else None
                out.append(row)
    cols = ["event_id", "bout", "wrestler", "scored_win"] + [f"{m}_{s}" for m in MOVES for s in ("for", "against")]
    return pd.DataFrame(out, columns=cols)


def manual() -> pd.DataFrame:
    """Takedowns entered by hand: counted from film, or worked out from the order of a messy Flo log.
    Each row says how in its "how" column. They only fill in bouts that have no clean count."""
    path = DATA / "takedowns.csv"
    td = pd.read_csv(path, dtype={"event_id": str, "wrestler": str, "opponent": str})
    td = td[["event_id", "wrestler", "opponent", "td_for", "td_against"]]
    return td.rename(columns={"td_for": "manual_td_for", "td_against": "manual_td_against"})
