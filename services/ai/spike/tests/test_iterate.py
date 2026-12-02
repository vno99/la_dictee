import pytest

from iterate import append_log, split_copies


def test_split_copies_never_leaks_test_into_train(tmp_path):
    copies = [tmp_path / f"c{i}.png" for i in range(4)]
    train, test = split_copies(copies, ratio=0.25)
    assert len(test) == 1
    assert set(train).isdisjoint(test)


def test_split_copies_refuses_a_single_copy(tmp_path):
    with pytest.raises(ValueError):
        split_copies([tmp_path / "only.png"], ratio=0.25)


def test_append_log_writes_one_line_per_iteration(tmp_path):
    log = tmp_path / "iterations.jsonl"
    append_log(log, {"iteration": 1, "wer": 0.42})
    append_log(log, {"iteration": 2, "wer": 0.31})
    assert len(log.read_text(encoding="utf-8").strip().splitlines()) == 2