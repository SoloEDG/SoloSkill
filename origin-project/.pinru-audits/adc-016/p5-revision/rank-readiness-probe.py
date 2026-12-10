"""Show version mismatch and provable prefix emission with real Replay rows."""
from fractions import Fraction
import json

from witnesses import Replay, example, native


def main():
    events = example()
    events.append(dict(events[0], id="p-late", effective=7, seen=18, value=99))
    replay = Replay(events)
    def visible(cutoff):
        return [(row.sample,row.feature.event) for row in replay.rows(cutoff)
                if row.label is not None]
    before = visible(15)
    after = visible(20)
    assert before==[("a","p0")] and after==[("a","p-late"),("b","p1")]
    scores = {"a": (10,"p0"), "b": (7,"p1"), "c": (100,"p0")}
    top = native("rank","3 1\n10 10\n20 7\n30 100\n")
    assert top==["30"]
    valid={row:score for row, (score, source) in scores.items() if (row,source) in after}
    assert valid=={"b":7}
    # A score block for the valid source has not arrived. It is still a contender
    # when its remaining contribution could make it exceed B.
    stub={("a","p-late"):(Fraction(6),Fraction(8)),("b","p1"):(Fraction(7),Fraction(7))}
    best = lambda vals: [name for name in vals if all(vals[name][0] > bound[1] for candidate,bound in vals.items() if candidate!=name)]
    assert best(stub)==[]
    close={**stub,("a","p-late"):(Fraction(6),Fraction(13,2))}
    assert best(close)==[("b","p1")]
    print(json.dumps({"pinned_before":before,"candidate_visibility_after":after,
                      "baseline_unqualified_top":top,"available_matching_scores":valid,
                      "unknown_competing_result_blocks_emit":best(stub),
                      "after_narrow_confirmed_interval":best(close)},indent=2))


if __name__=="__main__":
    main()
