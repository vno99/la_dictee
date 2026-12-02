from PIL import Image

from finetune import build_dataset


def test_build_dataset_writes_one_example_per_detected_line(tmp_path, monkeypatch):
    import preprocess

    crops = [Image.new("RGB", (20, 10), "white") for _ in range(6)]
    monkeypatch.setattr(preprocess, "segment_lines", lambda path: crops)

    pairs = [(tmp_path / "copie.jpeg", "un deux trois quatre cinq six")]
    assert build_dataset(pairs, tmp_path / "ds") == 6


def test_split_reference_refuses_more_lines_than_words():
    import pytest

    from preprocess import split_reference

    with pytest.raises(ValueError):
        split_reference("un deux trois", 10)