"""Sacred Heart wrestling stats. Run: streamlit run dashboard/app.py"""
import importlib
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

# Streamlit only reloads code inside dashboard/, so reload the stats modules on every run.
for _name in ("parse", "build", "compute"):
    importlib.reload(importlib.import_module(f"stats.{_name}"))

from stats.build import DATA
from stats.compute import MIN_MATCHES, SCORING, leaders, load_matches, team_stats, wrestler_stats

st.set_page_config(page_title="Sacred Heart Wrestling Stats", layout="wide")
RED, GREEN, NAVY, GRAY = "#C8102E", "#00843D", "#14284B", "#8A94A3"
HOW = {"FALL": "Pin", "TF": "Tech fall", "MD": "Major", "DEC": "Decision", "FOR": "Forfeit",
       "INJ": "Injury default", "DQ": "DQ", "DFF": "Double forfeit"}

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Barlow:wght@400;500;600&display=swap');
html, body, [class*="css"], .stMarkdown, p, td, th, label {{ font-family: 'Barlow', sans-serif; }}
#MainMenu, footer, header [data-testid="stToolbar"] {{ visibility: hidden; }}
.block-container {{ padding-top: 1.5rem; max-width: 1280px; }}
h1, h2, h3 {{ font-family: 'Barlow Condensed', sans-serif; }}
.masthead {{ background: {NAVY}; color: #fff; padding: 1.4rem 1.6rem 1.2rem; border-radius: 4px;
  border-bottom: 6px solid {RED}; box-shadow: inset 0 -6px 0 {GREEN}; margin-bottom: 1.5rem; }}
.masthead h1 {{ color: #fff; font-size: 2.6rem; font-weight: 700; margin: 0; line-height: 1; padding: 0; }}
.masthead p {{ color: #C9D1DB; margin: .45rem 0 0; }}
.tiles {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: .8rem; margin-bottom: 1.8rem; }}
.tile {{ background: #fff; border: 1px solid #C9D1DB; border-left: 6px solid var(--c); border-radius: 4px; padding: .8rem 1rem; }}
.tile .big {{ font-family: 'Barlow Condensed', sans-serif; font-size: 2.2rem; font-weight: 700; line-height: 1; }}
.tile .lbl {{ color: #4A5563; margin-top: .25rem; font-size: .92rem; }}
.scroll {{ overflow-x: auto; }}
table.rk {{ width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #C9D1DB; }}
table.rk th {{ text-align: left; font-weight: 600; color: #4A5563; padding: .5rem .42rem; border-bottom: 2px solid {NAVY}; white-space: nowrap; background: #fff; }}
table.rk td {{ padding: .42rem .42rem; border-bottom: 1px solid #E4E8EE; white-space: nowrap; background: #fff; }}
table.rk.wide td:first-child, table.rk.wide th:first-child {{ position: sticky; left: 0; z-index: 1; box-shadow: 1px 0 0 #E4E8EE; }}
table.rk td.big {{ font-family: 'Barlow Condensed', sans-serif; font-size: 1.12rem; font-weight: 600; }}
table.rk td.num, table.rk th.num {{ text-align: right; }}
table.rk tr.none td {{ color: {GRAY}; }}
table.rk td.lead {{ font-weight: 700; }}
table.rk td.lead::before, .crown {{ content: ""; display: inline-block; width: 1.15rem; height: .9rem; margin-right: .3rem;
  vertical-align: -1px; background: no-repeat center/contain url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 18'><path fill='%23D9A400' stroke='%238A6A00' stroke-width='.8' stroke-linejoin='round' d='M2 13 4 3l5 5 3-7 3 7 5-5 2 10z'/><rect x='2' y='14.3' width='20' height='2.7' rx='.6' fill='%23D9A400' stroke='%238A6A00' stroke-width='.8'/></svg>"); }}
.yr {{ color: {GRAY}; font-size: .85rem; margin-left: .3rem; }}
.part {{ color: {GRAY}; cursor: help; margin-left: .1rem; }}
.dot {{ display: inline-block; width: 1.25rem; height: 1.25rem; line-height: 1.25rem; margin-right: 4px;
  text-align: center; color: #fff; font-size: .72rem; font-weight: 600; border-radius: 2px; }}
.card {{ display: grid; grid-template-columns: 240px 1fr; gap: 1.5rem; background: #fff; border: 1px solid #C9D1DB;
  border-radius: 4px; padding: 1.3rem 1.5rem; margin-bottom: 1rem; }}
.card .name {{ font-family: 'Barlow Condensed', sans-serif; font-size: 2rem; font-weight: 700; line-height: 1.05;
  border-left: 8px solid {RED}; padding-left: .8rem; }}
.card .meta {{ color: #4A5563; margin: .35rem 0 0 1.3rem; }}
.card .rec {{ font-family: 'Barlow Condensed', sans-serif; font-size: 3rem; font-weight: 700; line-height: 1; margin: .8rem 0 0 1.3rem; }}
.ratios {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: .6rem 1.2rem; }}
.ratios .v {{ font-family: 'Barlow Condensed', sans-serif; font-size: 1.6rem; font-weight: 700; line-height: 1; }}
.ratios .k {{ color: #4A5563; font-size: .88rem; }}
.split {{ display: flex; height: 14px; border-radius: 2px; overflow: hidden; margin: .25rem 0 .15rem; background: #E4E8EE; }}
.legend {{ color: #4A5563; font-size: .85rem; }}
.note {{ color: #4A5563; font-size: .9rem; }}
@media (max-width: 760px) {{ .tiles {{ grid-template-columns: repeat(2, 1fr); }} .tiles .tile:last-child:nth-child(odd) {{ grid-column: span 2; }} .card {{ grid-template-columns: 1fr; }}
  .ratios {{ grid-template-columns: repeat(2, 1fr); }} }}
</style>""", unsafe_allow_html=True)

matches = load_matches()
stats = wrestler_stats(matches)
team = team_stats(matches)
events = pd.read_csv(DATA / "events.csv", dtype={"end_date": str})
events = events.sort_values(["date", "event_id"], kind="stable")
last = events.iloc[-1]
last_names = " and ".join(events[events.date == last.date].name)
start, end = pd.Timestamp(last.date), pd.Timestamp(last.end_date) if isinstance(last.end_date, str) and last.end_date else None
through = (f"{start:%B %-d}-{end:%-d}, {end:%Y}" if end is not None and end.month == start.month
           else f"{start:%B %-d} to {end:%B %-d, %Y}" if end is not None else f"{start:%B %-d, %Y}")

counts = events.kind.value_counts()
kinds = ", ".join(f"{counts[k]} {label if counts[k] == 1 else label + 's'}"
                  for k, label in (("dual", "dual"), ("tournament", "tournament"), ("open", "open")) if k in counts)

st.markdown(f"""<div class="masthead"><h1>Sacred Heart Wrestling</h1>
<p>2026-27 season stats for every wrestler on the roster. {team['events']} events ({kinds}), through the
{escape(last_names)} ({through}).</p></div>""", unsafe_allow_html=True)


def tile(big, label, color):
    return f'<div class="tile" style="--c:{color}"><div class="big">{big}</div><div class="lbl">{label}</div></div>'


st.markdown('<div class="tiles">'
            + tile(f"{team['dual_wins']}-{team['dual_losses']}", "Dual record", RED)
            + tile(f"{team['wins']}-{team['losses']}", f"Bouts vs. other teams, no forfeits ({team['win_pct']}%)", NAVY)
            + tile(team['falls'] + team['tech_falls'] + team['majors'],
                   f"Bonus wins: {team['falls']} pins, {team['tech_falls']} tech falls, {team['majors']} majors", GREEN)
            + tile(team['takedowns'], f"Takedowns, from {team['td_bouts']} of {team['bouts']} bouts with a move-by-move log", "#3A5A8C")
            + tile(team['wrestlers_used'], f"Wrestlers who have competed (of {len(stats)} on the roster)", GRAY)
            + "</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------- wrestler table
st.markdown("<h2>Every wrestler</h2>", unsafe_allow_html=True)
# Highest first for every stat. Ties go to the guy with more wins, then fewer losses, so a 0-2 sits above a 0-9,
# and anyone with no matches goes to the bottom.
SORTS = {"Wins": ["total_wins", "wins"], "Matches": ["total_matches", "total_wins"],
         "Pins": ["falls", "total_wins"], "Tech falls": ["tech_falls", "total_wins"],
         "Takedowns": ["takedowns", "td_per_match"], "Takedowns per match": ["td_per_match", "takedowns"],
         "Win %": ["win_pct", "total_wins"], "Bonus %": ["bonus_pct", "total_wins"], "Weight": ["main_weight"]}
c1, c2, c3 = st.columns([1.6, 1.4, 1.4])
sort_by = c1.selectbox("Sort by", list(SORTS))
weight_opts = ["All weights"] + [str(w) for w in sorted(matches.weight.unique())]
weight = c2.selectbox("Weight", weight_opts)
min_matches = c3.selectbox("Show", ["Everyone on the roster", "At least 1 match", "At least 5 matches"], index=1)

view = stats.copy()
if weight != "All weights":
    view = view[view.weights.str.split("/").apply(lambda ws: weight in ws)]
if min_matches == "At least 1 match":
    view = view[view.matches >= 1]
elif min_matches == "At least 5 matches":
    view = view[view.matches >= 5]
if sort_by == "Weight":
    view = view.sort_values(["main_weight", "wrestler"], na_position="last", kind="stable")
else:
    view = view.assign(_played=view.total_matches > 0)
    keys = ["_played"] + SORTS[sort_by] + ["total_wins", "total_losses", "wrestler"]
    keys = list(dict.fromkeys(keys))  # drop repeats, keep order
    view = view.sort_values(keys, ascending=[False] * (len(keys) - 2) + [True, True], na_position="last", kind="stable")


def fmt(v, suffix=""):
    return "" if v is None or pd.isna(v) else f"{v:g}{suffix}"


def net(v):
    if v is None or pd.isna(v):
        return ""
    if round(v, 2) == 0:
        return f'<span style="color:{GRAY}">0.00</span>'
    return f'<span style="color:{GREEN if v > 0 else RED}">{v:+.2f}</span>'


lead = leaders(stats)


def td(r):
    """Takedowns, with a mark when some of his matches have no move-by-move log."""
    if r.takedowns is None or pd.isna(r.takedowns):
        return f'<span class="part" title="None of his matches have a move-by-move log">–</span>' if r.matches else ""
    out = str(int(r.takedowns))
    if r.td_missing:
        out += f'<span class="part" title="Logged in {r.td_matches} of {r.matches} matches">*</span>'
    return out


def cls(col, r, base="num"):
    return f'{base} lead' if r.wrestler in lead.get(col, ()) else base


rows = []
for r in view.itertuples():
    none = r.matches == 0 and not (r.forfeit_wins or r.forfeit_losses)
    rec = "No matches yet" if none else r.record
    nf = "" if none else r.record_no_forfeits
    rows.append(
        f'<tr class="{"none" if none else ""}"><td>{escape(r.wrestler)}<span class="yr">{escape(r.year)}</span></td>'
        f'<td>{escape(str(r.weights))}</td>'
        f'<td class="{cls("total_wins", r, "big")}">{rec}</td><td class="{cls("wins", r, "")}">{nf}</td>'
        f'<td class="{cls("total_matches", r)}">{"" if none else r.total_matches}</td>'
        f'<td class="{cls("total_wins", r, "num big")}">{"" if none else r.total_wins}</td>'
        f'<td class="{cls("falls", r)}">{"" if none else r.falls}</td>'
        f'<td class="{cls("tech_falls", r)}">{"" if none else r.tech_falls}</td>'
        f'<td class="{cls("takedowns", r)}">{td(r)}</td>'
        f'<td class="{cls("win_pct", r)}">{fmt(r.win_pct, "%")}</td>'
        f'<td class="{cls("majors", r)}">{"" if none else r.majors}</td>'
        f'<td class="{cls("decisions", r)}">{"" if none else r.decisions}</td>'
        f'<td class="{cls("bonus_pct", r)}">{fmt(r.bonus_pct, "%")}</td>'
        f'<td class="{cls("td_per_match", r)}">{fmt(r.td_per_match)}</td></tr>')
st.markdown(f"""<div class="scroll"><table class="rk wide"><thead><tr><th>Wrestler</th><th>Wt</th>
<th>Record</th><th>No forfeits</th>
<th class="num">Matches</th><th class="num">Wins</th><th class="num">Pins</th><th class="num">Tech</th><th class="num">TDs</th>
<th class="num">Win %</th><th class="num">Major</th><th class="num">Dec</th>
<th class="num">Bonus %</th><th class="num">TD/match</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p class="note"><span class="crown"></span>The crown marks the team leader in that stat, with ties all shown. Percentages and
per-match stats only count wrestlers with at least {MIN_MATCHES} matches. Matches, Wins and Record count forfeits, like an
official record, and Win % comes from that record. No forfeits is the record from matches actually wrestled, and Bonus % and
the other rates use only those. Bonus % is pins, tech falls and majors divided by matches. Records include opens, even
when a wrestler entered unattached.</p>
<p class="note">TDs are takedowns scored, counted from FloWrestling's move-by-move log of each match. {team['td_bouts']} of
the {team['bouts']} bouts against other teams are counted. The Hofstra dual and one Bridgeport Open match were never
logged. In a few logs the scorer typed points without naming the move; those were worked out from the order of the points.
<b>*</b> means some of his matches aren't logged (hover to see how many), and TD/match only divides by the matches that are.</p>""",
            unsafe_allow_html=True)

# ---------------------------------------------------------------- one wrestler
st.markdown('<h2 style="margin-top:2rem">One wrestler</h2>', unsafe_allow_html=True)
active = stats[stats.matches > 0].sort_values("main_weight")
leader = stats.sort_values(["total_wins", "wins", "win_pct"], ascending=False).wrestler.iloc[0]
names = active.wrestler.tolist()
pick = st.selectbox("Wrestler", names, index=names.index(leader),
                    format_func=lambda n: f"{n} ({int(active.set_index('wrestler').main_weight[n])})")
s = stats.set_index("wrestler").loc[pick]
log = matches[matches.wrestler == pick].sort_values(["date", "event_id"], kind="stable")


def bar(parts):
    total = sum(n for n, _ in parts)
    if not total:
        return '<div class="split"></div>'
    return '<div class="split">' + "".join(
        f'<div style="width:{100 * n / total:.1f}%;background:{c}"></div>' for n, c in parts if n) + "</div>"


def key(parts):
    return " &nbsp; ".join(f'<span style="display:inline-block;width:.7rem;height:.7rem;background:{c};'
                           f'border-radius:2px;margin-right:.25rem"></span>{label} {n}' for label, n, c in parts)


W_PARTS = [("Pin", s.falls, NAVY), ("Tech", s.tech_falls, "#3A5A8C"), ("Major", s.majors, GREEN),
           ("Decision", s.decisions, "#7FBF9A"), ("Other", s.other_wins, GRAY)]
L_PARTS = [("Pinned", s.pinned, RED), ("Teched", s.teched, "#E0596E"), ("Majored", s.majored, "#F0A0AC"),
           ("Decision", s.lost_by_dec, "#F6D3D9")]
wins_bar = bar([(s.falls, NAVY), (s.tech_falls, "#3A5A8C"), (s.majors, GREEN), (s.decisions, "#7FBF9A"),
                (s.other_wins, GRAY)])
loss_bar = bar([(s.pinned, RED), (s.teched, "#E0596E"), (s.majored, "#F0A0AC"), (s.lost_by_dec, "#F6D3D9")])
if not s.matches:
    td_line = ""
elif pd.isna(s.takedowns):
    td_line = "Takedowns: none of his matches have a move-by-move log."
elif s.td_missing:
    td_line = (f"Takedowns are from the {s.td_matches} of his {s.matches} matches with a move-by-move log. "
               "The match log below shows which ones.")
else:
    td_line = f"Takedowns are from all {s.matches} of his matches."
st.markdown(f"""<div class="card"><div>
<div class="name">{escape(pick)}</div>
<div class="meta">{escape(s.year)} &nbsp; Weight {escape(str(s.weights))}</div>
<div class="rec"><span style="color:{GREEN}">{s.total_wins}</span><span style="color:#C9D1DB">-</span><span style="color:{RED}">{s.total_losses}</span></div>
<div class="meta">{fmt(s.win_pct, "%") or "0%"} wins. Without forfeits {s.record_no_forfeits}<br>
Duals {s.dual_record} &nbsp; Tournaments {s.tournament_record} &nbsp; Opens {s.open_record}<br>Forfeits {s.forfeit_wins}-{s.forfeit_losses}</div></div>
<div><div class="ratios">
<div><div class="v">{s.total_matches}</div><div class="k">Matches</div></div>
<div><div class="v">{s.total_wins}</div><div class="k">Wins</div></div>
<div><div class="v">{s.falls}</div><div class="k">Pins</div></div>
<div><div class="v">{s.tech_falls}</div><div class="k">Tech falls</div></div>
<div><div class="v">{"–" if pd.isna(s.takedowns) else int(s.takedowns)}</div><div class="k">Takedowns</div></div>
<div><div class="v">{fmt(s.td_per_match) or "–"}</div><div class="k">Takedowns per match</div></div>
<div><div class="v">{fmt(s.bonus_pct, "%") or "0%"}</div><div class="k">Bonus %</div></div>
<div><div class="v">{net(s.net_team_pts_per_match)}</div><div class="k">Net team pts / match</div></div>
</div>
<div style="margin-top:1rem" class="legend">How he won</div>{wins_bar}
<div class="legend">{key(W_PARTS)}</div>
<div style="margin-top:.6rem" class="legend">How he lost</div>{loss_bar}
<div class="legend">{key(L_PARTS)}</div>
<div class="legend" style="margin-top:.6rem">{td_line} Net team pts / match is dual team points he scored minus points
he gave up, per match (pin 6, tech 5, major 4, decision 3).</div>
</div></div>""", unsafe_allow_html=True)


def result_cell(r):
    if r.result == "NC":
        return f'<span class="dot" style="background:{GRAY}">–</span>'
    return f'<span class="dot" style="background:{GREEN if r.result == "W" else RED}">{r.result}</span>'


def detail(r):
    if pd.notna(r.shu_pts) and pd.notna(r.opp_pts):
        hi, lo = max(r.shu_pts, r.opp_pts), min(r.shu_pts, r.opp_pts)
        out = f"{int(hi)}-{int(lo)}"
    else:
        out = ""
    if isinstance(r.time, str) and r.time:
        out = f"{out} ({r.time})" if out else r.time
    if isinstance(r.note, str) and r.note in ("SV", "SV-1"):
        out += " SV"
    return out


def log_td(r):
    if r.how in ("FOR", "DFF"):
        return ""
    if pd.isna(r.td_for):
        return '<span class="part">not logged</span>'
    return str(int(r.td_for))


log_rows = "".join(
    f'<tr><td>{pd.Timestamp(r.date).strftime("%b %-d")}</td><td>{escape(r.event)}</td><td>{r.weight}</td>'
    f'<td>{result_cell(r)}</td><td>{HOW.get(r.how, r.how)}</td><td>{detail(r)}</td><td class="num">{log_td(r)}</td>'
    f'<td>{escape(r.opponent)} <span class="yr">{escape(r.opponent_team)}</span></td></tr>'
    for r in log.itertuples())
st.markdown(f"""<div class="scroll"><table class="rk"><thead><tr><th>Date</th><th>Event</th><th>Wt</th><th></th>
<th>How</th><th>Score</th><th class="num">TDs</th><th>Opponent</th></tr></thead><tbody>{log_rows}</tbody></table></div>
<p class="note">TDs: takedowns he scored. "Not logged" means FloWrestling has no move-by-move log for that match.</p>""",
            unsafe_allow_html=True)

# ---------------------------------------------------------------- duals
st.markdown('<h2 style="margin-top:2rem">Duals</h2>', unsafe_allow_html=True)
dual_rows = []
for e in events[events.kind == "dual"].sort_values("date").itertuples():
    won = e.shu_score > e.opp_score
    bouts = matches[matches.event_id == e.event_id]
    bw = int((bouts.result == "W").sum())
    dual_rows.append(
        f'<tr><td>{pd.Timestamp(e.date).strftime("%b %-d")}</td>'
        f'<td><span class="dot" style="background:{GREEN if won else RED}">{"W" if won else "L"}</span></td>'
        f'<td>{escape(e.name)}</td><td class="big">{int(e.shu_score)}-{int(e.opp_score)}</td>'
        f'<td>{bw} of {len(bouts)} bouts</td><td><a href="{e.source}" target="_blank">Box score</a></td></tr>')
st.markdown(f"""<div class="scroll"><table class="rk"><thead><tr><th>Date</th><th></th><th>Opponent</th><th>Score</th>
<th>Bouts won</th><th></th></tr></thead><tbody>{''.join(dual_rows)}</tbody></table></div>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- downloads and notes
st.markdown('<h2 style="margin-top:2rem">Data</h2>', unsafe_allow_html=True)
d1, d2 = st.columns(2)
# The downloads match the page: takedowns scored are in, takedowns given up and the other scoring moves aren't.
NOT_SHOWN = ["takedowns_allowed", "td_allowed_per_match", "escapes", "reversals", "near_falls", "near_falls_allowed"]
d1.download_button("Download wrestler stats (CSV)", stats.drop(columns=NOT_SHOWN).to_csv(index=False),
                   "shu_wrestler_stats.csv", "text/csv")
d2.download_button("Download every bout (CSV)",
                   matches.drop(columns=[c for c in SCORING if c != "td_for"]).rename(columns={"td_for": "takedowns"})
                   .to_csv(index=False), "shu_bouts.csv", "text/csv")
src = "".join(f'<li>{escape(e.name)}: <a href="{e.source}" target="_blank">{escape(e.source.split("/")[2])}</a></li>'
              for e in events.itertuples())
st.markdown(f"""<p class="note">Results come from Sacred Heart's box scores for duals and FloWrestling's results
for tournaments and opens. Opens count even when a wrestler entered unattached. Bouts between two Sacred Heart wrestlers
count for both wrestlers but not in the team's record against other teams.</p><ul class="note">{src}</ul>""",
            unsafe_allow_html=True)
