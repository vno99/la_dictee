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


def test_reordered_words_are_not_validated():
    v = align("le chat noir", "noir chat le")
    assert not all(x["status"] == "valide" for x in v)
    assert score(v) < 20


def test_accent_difference_counts_as_fault():
    v = align("le vestiaire etait leger", "le vestiaire était léger")
    assert any(x["status"] != "valide" for x in v)
    assert score(v) < 20


def test_short_reference_scores_seventeen_when_all_wrong():
    # Spec : 1 faute = -1 point. Une reference de 3 mots entierement fausse
    # donne donc 17, pas 0.
    assert score(align("le chat noir", "")) == 17