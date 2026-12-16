"""Turn FloWrestling result lines into one row per Sacred Heart wrestler per bout.

A line is copied from an event's Results page (Team tab, Sacred Heart, Text layout),
with the weight, bout number and round in front, separated by " | ":

    157 | #50 | Round 2 | Jordan Brown (BING) pinned Anthony Mann (SH), 2:56

Big Red splits its brackets into groups, so those lines start with the group:

    Group Black | 157 | #270 | Round 5 | Owen Anderson (SH) won by forfeit over Jack DiBenedetto (SH)
"""
import re

SHU_CODES = {"SH", "SHU"}

# FloWrestling's short team codes for the opponents we've met so far.
TEAM_NAMES = {
    "AS": "Appalachian State", "ARMY": "Army", "BING": "Binghamton", "BLOO": "Bloomsburg",
    "BRWN": "Brown", "BUFF": "Buffalo", "CALP": "Cal Poly", "CLAR": "Clarion", "COL": "Columbia",
    "COLU": "Columbia", "COR": "Cornell", "CORN": "Cornell", "DAVI": "Davidson", "DUKE": "Duke",
    "F&M": "Franklin & Marshall", "FM": "Franklin & Marshall", "GMU": "George Mason",
    "HARV": "Harvard", "HOFS": "Hofstra", "ILLI": "Illinois", "INDI": "Indiana", "LEHI": "Lehigh",
    "LH": "Lock Haven", "LIU": "LIU", "MARY": "Maryland", "NAVY": "Navy", "NEB": "Nebraska",
    "NIL": "Northern Illinois", "NS": "NC State", "NWU": "Northwestern", "OHIO": "Ohio",
    "ORST": "Oregon State", "PUR": "Purdue", "RUTG": "Rutgers", "SDSU": "South Dakota State",
    "USAF": "Air Force", "VT": "Virginia Tech", "WVU": "West Virginia", "WYO": "Wyoming",
}

VERBS = {
    "dec.": "DEC",
    "major dec.": "MD",
    "tech. fall": "TF",
    "pinned": "FALL",
    "won by forfeit over": "FOR",
    "won by default over": "INJ",
    "vs.": "DFF",
}

BOUT = re.compile(
    r"^(?P<a>.+?) \((?P<ta>[^)]+)\) "
    r"(?P<verb>major dec\.|dec\.|tech\. fall|pinned|won by forfeit over|won by default over|vs\.) "
    r"(?P<b>.+?) \((?P<tb>[^)]+)\)(?:,\s*(?P<rest>.*))?$"
)
SCORE = re.compile(r"(\d+)-(\d+)")
CLOCK = re.compile(r"(\d+:\d\d)")


def team_name(code: str) -> str:
    return TEAM_NAMES.get(code, code)


def parse_line(line: str) -> list[dict]:
    """Rows for every Sacred Heart wrestler in one bout line (two if teammates met)."""
    parts = [p.strip() for p in line.split("|")]
    if parts and parts[0].lower().startswith("group "):
        parts = parts[1:]
    if len(parts) != 4:
        raise ValueError(f"Expected weight | bout | round | result, got: {line!r}")
    weight_field, bout, rnd, text = parts
    weight = int(re.match(r"\d+", weight_field).group())
    m = BOUT.match(text)
    if not m:
        raise ValueError(f"Couldn't read this result: {text!r}")
    how = VERBS[m["verb"]]
    rest = m["rest"] or ""
    if how == "DFF" and "forfeit" not in rest.lower():
        raise ValueError(f"'vs.' without a double forfeit: {text!r}")
    score = SCORE.search(rest)
    clock = CLOCK.search(rest)
    w_pts, l_pts = (int(score[1]), int(score[2])) if score and how in ("DEC", "MD", "TF") else (None, None)
    time = clock[1] if clock and how in ("TF", "FALL", "INJ") else ""

    rows = []
    sides = [(m["a"], m["ta"], m["b"], m["tb"], "W"), (m["b"], m["tb"], m["a"], m["ta"], "L")]
    for name, code, opp, opp_code, result in sides:
        if code not in SHU_CODES:
            continue
        rows.append({
            "weight": weight,
            "round": rnd,
            "bout": bout.lstrip("#"),
            "wrestler": name.strip(),
            "opponent": opp.strip(),
            "opponent_team": "Sacred Heart" if opp_code in SHU_CODES else team_name(opp_code),
            "result": "NC" if how == "DFF" else result,
            "how": how,
            "shu_pts": (w_pts if result == "W" else l_pts),
            "opp_pts": (l_pts if result == "W" else w_pts),
            "time": time,
            "note": "Double forfeit" if how == "DFF" else ("SV" if "SV" in rest else ""),
        })
    if not rows:
        raise ValueError(f"No Sacred Heart wrestler in: {text!r}")
    return rows


def parse_file(text: str) -> list[dict]:
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        rows.extend(parse_line(line))
    return rows
