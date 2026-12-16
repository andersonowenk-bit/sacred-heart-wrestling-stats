"""Takedowns, escapes, reversals and near falls per bout.

Tournament bouts come from FloWrestling's bout panel, saved in data/raw/flo_scoring/<event_id>.txt
(one line per bout, top wrestler first; see the header of each file). Dual bouts can be added by hand
in data/takedowns.csv when someone logs them from film.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FLO_SCORING = DATA / "raw" / "flo_scoring"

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


def per_wrestler(aliases: dict) -> pd.DataFrame:
    """One row per Sacred Heart wrestler per scored bout, from his side of the mat."""
    out = []
    for path in sorted(FLO_SCORING.glob("*.txt")):
        for r in read_file(path).itertuples():
            for me, them in (("top", "bottom"), ("bottom", "top")):
                if getattr(r, f"{me}_team") != SHU:
                    continue
                name = getattr(r, me)
                row = {"event_id": path.stem, "bout": r.bout, "wrestler": aliases.get(name, name),
                       "scored_win": r.winner == me}
                # A scorer sometimes enters points without naming the move (+3, +4, or a -3 correction).
                # Those bouts can't be split into takedowns and near falls, so they count as not scored.
                # A plain +1 is a penalty point and doesn't change the moves.
                known = r.unlabeled == 0
                for m in MOVES:
                    row[f"{m}_for"] = getattr(r, f"{m}_{me}") if known else None
                    row[f"{m}_against"] = getattr(r, f"{m}_{them}") if known else None
                out.append(row)
    cols = ["event_id", "bout", "wrestler", "scored_win"] + [f"{m}_{s}" for m in MOVES for s in ("for", "against")]
    return pd.DataFrame(out, columns=cols)


def manual() -> pd.DataFrame:
    """Takedowns logged by hand (for duals or anything Flo didn't score)."""
    path = DATA / "takedowns.csv"
    td = pd.read_csv(path, dtype={"event_id": str, "wrestler": str, "opponent": str})
    return td.rename(columns={"td_for": "manual_td_for", "td_against": "manual_td_against"})
