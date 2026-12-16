import pytest

from stats.parse import parse_file, parse_line


def test_win_by_tech_fall_keeps_score_and_time():
    [r] = parse_line("157 | #1064 | Rd of 32 | Felix Lettini (SHU) dec. Arment Waltenbaugh (USAF), 8-1")
    assert (r["wrestler"], r["result"], r["how"], r["shu_pts"], r["opp_pts"]) == ("Felix Lettini", "W", "DEC", 8, 1)
    [r] = parse_line("157 | #116 | Round 3 | Dj McGee (GMU) tech. fall Anthony Mann (SH), 18-1 (4:26)")
    assert (r["result"], r["how"], r["shu_pts"], r["opp_pts"], r["time"]) == ("L", "TF", 1, 18, "4:26")
    assert r["opponent_team"] == "George Mason"


def test_every_result_type():
    lines = {
        "FALL": "157 | #50 | Round 2 | Jordan Brown (BING) pinned Anthony Mann (SH), 2:56",
        "MD": "125 | #62 | Round 1 | Daniel Goodwin (GMU) major dec. Corey Iannucci (SH), 9-1",
        "FOR": "157 | #249 | Round 5 | Anthony Mann (SH) won by forfeit over Wesley Barnes (CLAR)",
        "INJ": "184 Gold | #3108 | RR Rnd 1 | Leo Varga (FM) won by default over Dom Kraemer (SH), 2:33",
    }
    for how, line in lines.items():
        [r] = parse_line(line)
        assert r["how"] == how
    [r] = parse_line(lines["FALL"])
    assert r["time"] == "2:56" and r["shu_pts"] is None


def test_teammates_give_one_row_each():
    rows = parse_line("Group Black | 157 | #224 | Round 4 | Connor MacDonald (SH) dec. Owen Anderson (SH), 4-0")
    assert [(r["wrestler"], r["result"], r["opponent_team"]) for r in rows] == [
        ("Connor MacDonald", "W", "Sacred Heart"), ("Owen Anderson", "L", "Sacred Heart")]


def test_double_forfeit_counts_for_no_one():
    rows = parse_line("Group Black | 141 | #269 | Round 5 | Solomon Soriente (SH) vs. Will Schmitt (SH), Double forfeit")
    assert {r["result"] for r in rows} == {"NC"} and {r["how"] for r in rows} == {"DFF"}


def test_comments_and_blank_lines_are_skipped():
    text = "# source line\n\n157 | #8 | Round 1 | Jaxon Joy (COR) pinned Anthony Mann (SH), 1:49\n"
    assert len(parse_file(text)) == 1


@pytest.mark.parametrize("line", [
    "157 | Round 1 | Jaxon Joy (COR) pinned Anthony Mann (SH), 1:49",
    "157 | #8 | Round 1 | Jaxon Joy (COR) pinned Kai Owen (IND), 1:49",
    "157 | #8 | Round 1 | Jaxon Joy beat Anthony Mann",
])
def test_bad_lines_are_rejected(line):
    with pytest.raises(ValueError):
        parse_line(line)
