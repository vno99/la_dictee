from align import align, score


def test_perfect_copy_scores_twenty():
    v = align("le chat noir", "le chat noir")
    assert all(x["status"] == "valide" for x in v)
    assert score(v) == 20


def test_empty_recognition_scores_zero():
    reference = " ".join(f"mot{i}" for i in range(20))
    assert score(align(reference, "")) == 0


def test_doubt_counts_as_fault():
    v = align("le chat noir", "le chat")
    assert v[-1]["status"] in {"faute", "illisible"}