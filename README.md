# Sacred Heart Wrestling Stats

Season stats for every wrestler on the Sacred Heart men's wrestling roster: matches, wins, pins, tech falls, takedowns, record with and without forfeits, majors, decisions, bonus rate, and team points per match. Built for our coaching staff by a wrestler on the team.

**Live dashboard:** [shu-wrestling-stats.streamlit.app](https://shu-wrestling-stats.streamlit.app)

## What's in it

- Every wrestler on the 2026-27 roster, with matches, wins, pins, tech falls and takedowns up front, then record (with and without forfeits), win %, majors, decisions, bonus %, takedowns per match and net team points per match.
- A page for each wrestler with how he won, how he lost, and every match he's wrestled this season.
- The dual meet results, with links to the box scores.
- Downloads of the full stats table and every bout as CSV files.

## How results count

- Each wrestler's record counts forfeits, like an official record. Win % comes from that record. A second column shows the record from matches actually wrestled, and bonus % and the other rates use only those matches.
- Double forfeits don't count for anyone.
- Injury defaults and DQs are real results and do count.
- Bonus % is bonus wins (falls, tech falls, majors) divided by matches, the same way WrestleStat shows it.
- Net team points per match uses dual scoring: fall, default or DQ 6, tech fall 5, major 4, decision 3. Points scored minus points given up, divided by matches.
- When two Sacred Heart wrestlers meet at a tournament, the match counts for both of them, but not in the team's record against other teams.
- Opens count, including the ones guys enter unattached. Each wrestler's page splits his record into duals, tournaments and opens.

## Where the numbers come from

- **Duals:** Sacred Heart's box scores on sacredheartpioneers.com, typed into `data/bouts.csv`. The original lines are kept in `data/raw/recaps/`.
- **Tournaments and opens:** FloWrestling results (Results, Team tab, Sacred Heart, Text layout), pasted into `data/raw/flo/<event_id>.txt`.
- **Roster:** sacredheartpioneers.com, in `data/roster.csv`.

## Takedowns

Takedowns come from FloWrestling's move-by-move log of each match (click a bout on an event's results or bracket page and it lists every takedown, escape, reversal and near fall in order). The logs are saved as they appear:

- `data/raw/flo_scoring/<event_id>.txt`: counts per bout for the Journeymen, Big Red and Cliff Keen tournaments.
- `data/raw/flo_transcripts/<event_id>.txt`: every scoring move, in order, for the duals and opens. `stats/scoring.py` counts them.

A wrestler's takedowns in a bout are only used when they can be trusted. Each wrestler's side of the log is judged on its own: points entered without a move name that could be a takedown or a near fall (+3, +4), or a correction big enough to take back a takedown, leave that side out, and every side that's used adds up to the final score Flo shows. Since the site shows takedowns scored, a mess on the opponent's side doesn't cost our guy his count.

A few Sacred Heart sides were messy but could be worked out from the order of the points. A match starts neutral, so a first +3 is a takedown; an escape right after means the other guy was on top. Those are in `data/takedowns.csv`, each with a note saying how it was worked out (Clem and Hook at the Nassau Open, John Hildebrandt at the Nassau Open, Totta at Big Red).

Right now 258 of the 269 bouts against other teams have takedowns. Not covered:

- The Hofstra dual. Flo has its results but no move-by-move log, and neither school's box score lists takedowns.
- Josias Daniels vs Jaxsen Bailey at the Bridgeport Open, which has no log.

On the site, a `*` next to a wrestler's takedowns means some of his matches aren't covered, and takedowns per match only divides by the matches that are. Takedowns for a missing match can be added to `data/takedowns.csv` (`event_id,wrestler,opponent,td_for,td_against,how`) if someone counts them from film.

## Add new results

After a dual, add its ten bouts to `data/bouts.csv` and one line to `data/events.csv`. After a tournament, add a line to `data/events.csv`, then copy the Sacred Heart lines from FloWrestling into `data/raw/flo/<event_id>.txt` in this format:

~~~
157 | #50 | Round 2 | Jordan Brown (BING) pinned Anthony Mann (SH), 2:56
~~~

At an open, guys often enter unattached under a different team code. Add a comment line at the top of the file so that code counts as Sacred Heart for that event (codes `SH` and `SHU` always count):

~~~
# sacred heart code: U-SHU
~~~

If the code is shared with people who aren't on the team, like plain `UNAT`, add "roster names only" and only names on the roster will count:

~~~
# sacred heart code: UNAT, roster names only
~~~

Then rebuild and test:

~~~bash
python -m stats.build
pytest -q
~~~

`stats.build` stops if a name isn't on the roster. If a site spells a name differently, add it to `data/aliases.csv`.

## Data notes

- Bloomsburg dual, 174: the recap calls D'Ambrosio's 19-5 loss a tech fall. A 14-point margin is a major, and the 45-0 team score only adds up with a major, so it's counted as a major.
- LIU dual, 133: Sacred Heart's recap lists Braxton Fries-Appello losing 18-0 to Andrew Szamreta. FloWrestling has Braxton winning by tech fall, 18-2, and with that win the bouts add up to the 20-17 final, so it's counted as a win.
- Davidson dual: the bouts add up to 35 for Davidson, one more than the 34 final. The recap doesn't say why. The individual results are used as listed.
- Scott Viera Open, bout 45: Flo's results list says Jeremiah Cruz won by forfeit over Ryan Hayes, but the bout's log shows a wrestled match (Cruz led 10-9) that ended with an injury. It's counted as an injury default, a real result.
- A few dual scores and times the recaps left out come from FloWrestling: Lettini vs Roberts (LIU, 2-0), Tornambe vs Heap (Davidson, 19-3) and Gilchrist's fall at Mercyhurst (5:00).
- Journeymen Classic, 125: FloWrestling lists Barrett over Loffredo as a tech fall, 20-9. Kept as Flo lists it.
- FloWrestling lists a "Jack Rowland" at 165. The roster's only Rowland is John Rowland at 165, so those matches are his.

## Run it yourself

~~~bash
pip install -r requirements.txt
streamlit run dashboard/app.py
~~~

## Project layout

~~~
stats/       parse FloWrestling lines, build the match table, compute stats
dashboard/   the Streamlit app
data/        roster, events, dual bouts, raw source text, and the built matches.csv
tests/       parser and stat checks, including records checked against the recaps
~~~
