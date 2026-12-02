from PIL import Image

from preprocess import deskew, segment_lines, split_reference


def test_split_reference_keeps_every_word():
    parts = split_reference("un deux trois quatre cinq six", 3)
    assert sum(len(p.split()) for p in parts) == 6


def test_split_reference_returns_empty_list_for_zero_lines():
    assert split_reference("un deux", 0) == []


def test_segment_lines_returns_empty_on_blank_page(tmp_path):
    page = tmp_path / "blank.png"
    Image.new("RGB", (200, 200), "white").save(page)
    assert segment_lines(page) == []


def test_deskew_preserves_image_size():
    assert deskew(Image.new("RGB", (120, 80), "white")).size == (120, 80)