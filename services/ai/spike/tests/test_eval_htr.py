from eval_htr import accent_errors, normalize_words, wer


def test_normalize_ignores_case_accents_and_punctuation():
    assert normalize_words("Le vestiaire, d’échos !") == ["le", "vestiaire", "echos"]


def test_typographic_apostrophe_matches_ascii_one():
    assert wer("d’échos", "d'echos") == 0.0


def test_accent_errors_counts_only_accent_differences():
    assert accent_errors("le vestiaire etait leger", "le vestiaire était léger") == 2
    assert accent_errors("le chat noir", "le chat noir") == 0


def test_wer_is_zero_on_identical_text():
    assert wer("le chat est noir", "Le chat est noir.") == 0.0


def test_wer_is_one_on_empty_hypothesis():
    assert wer("le chat", "") == 1.0


def test_wer_counts_one_substitution():
    assert wer("le chat noir", "le chien noir") == 1 / 3