from state import StateFilter


def feed(state_filter, frames):
    """frames : une chaîne, « x » = objet vu, « . » = objet absent."""
    return [state_filter.update({"person"} if frame == "x" else set())["person"]
            for frame in frames]


def test_turns_on_only_after_enough_frames():
    assert feed(StateFilter(["person"], 3, 2), "xxx") == [False, False, True]


def test_turns_off_only_after_enough_frames():
    assert feed(StateFilter(["person"], 1, 3), "x...") == [True, True, True, False]


def test_isolated_detections_are_ignored():
    assert not any(feed(StateFilter(["person"], 3, 3), "xx.xx.x.xx"))


def test_isolated_misses_are_ignored():
    assert all(feed(StateFilter(["person"], 1, 3), "x..x..x.x"))


def test_objects_are_independent():
    state_filter = StateFilter(["person", "bottle"], 2, 2)
    state_filter.update({"person", "bottle"})
    assert state_filter.update({"bottle"}) == {"person": False, "bottle": True}


def test_returned_states_are_a_copy():
    state_filter = StateFilter(["person"], 1, 1)
    state_filter.update(set())["person"] = True
    assert state_filter.states == {"person": False}
