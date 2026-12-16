# Sacred Heart Wrestling Stats

Season stats for every wrestler on the Sacred Heart men's wrestling roster: record with and without forfeits, falls, tech falls, majors, decisions, bonus rate, takedowns, how often each guy gets pinned, and team points per match. Built for our coaching staff by a wrestler on the team.

**Live dashboard:** [shu-wrestling-stats.streamlit.app](https://shu-wrestling-stats.streamlit.app)

## What's in it

- Every wrestler on the 2026-27 roster, with their record (with and without forfeits), win %, wins by fall, tech fall, major and decision, bonus %, takedowns scored and given up, times pinned, and net team points per match.
- A page for each wrestler with how he won, how he lost, and every match he's wrestled this season.
- The dual meet results, with links to the box scores.
- Downloads of the full stats table and every bout as CSV files.

## How results count

- Each wrestler's record counts forfeits, like an official record. A second column shows the record from matches actually wrestled, and win %, bonus % and the other rates use only those matches.
- Double forfeits don't count for anyone.
- Injury defaults and DQs are real results and do count.
- Bonus % is bonus wins (falls, tech falls, majors) divided by matches, the same way WrestleStat shows it.
- Net team points per match uses dual scoring: fall, default or DQ 6, tech fall 5, major 4, decision 3. Points scored minus points given up, divided by matches.
- When two Sacred Heart wrestlers meet at a tournament, the match counts for both of them, but not in the team's record against other teams.

## Where the numbers come from

- **Duals:** Sacred Heart's box scores on sacredheartpioneers.com, typed into `data/bouts.csv`. The original lines are kept in `data/raw/recaps/`.
- **Tournaments:** FloWrestling results (Results, Team tab, Sacred Heart, Text layout), pasted into `data/raw/flo/<event_id>.txt`.
- **Roster:** sacredheartpioneers.com, in `data/roster.csv`.

- **Takedowns, escapes, reversals, near falls:** FloWrestling's match scoring. Clicking a bout on an event's Results page opens a panel with every scoring move. Those counts are saved per bout in `data/raw/flo_scoring/<event_id>.txt`.

Takedowns are only counted for tournament bouts, since the duals weren't scored on FloWrestling. Two Big Red bouts are left out because the scorer entered points without naming the move (+3, +4), so takedowns can't be told apart from near falls. Dual takedowns can be added by hand in `data/takedowns.csv` (`event_id,wrestler,opponent,td_for,td_against`) if someone logs them from film.

Open tournaments that guys enter unattached aren't included, only events on the team schedule.

## Add new results

After a dual, add its ten bouts to `data/bouts.csv` and one line to `data/events.csv`. After a tournament, add a line to `data/events.csv`, then copy the Sacred Heart lines from FloWrestling into `data/raw/flo/<event_id>.txt` in this format:

~~~
157 | #50 | Round 2 | Jordan Brown (BING) pinned Anthony Mann (SH), 2:56
~~~

Then rebuild and test:

~~~bash
python -m stats.build
pytest -q
~~~

`stats.build` stops if a name isn't on the roster. If a site spells a name differently, add it to `data/aliases.csv`.

## Data notes

- Bloomsburg dual, 174: the recap calls D'Ambrosio's 19-5 loss a tech fall. A 14-point margin is a major, and the 45-0 team score only adds up with a major, so it's counted as a major.
- LIU dual: the box score lists five Sacred Heart wins, all decisions, which adds up to 15-22, not the 20-17 final. The individual results are used as listed.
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
