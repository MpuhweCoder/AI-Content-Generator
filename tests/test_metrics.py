from content_generator.metrics import count_stats


def test_counts():
    stats = count_stats("Hello world, it's a test.")
    assert stats.words == 5
    assert stats.characters == 25
    assert stats.characters_no_spaces == 21


def test_empty():
    stats = count_stats("")
    assert (stats.words, stats.characters) == (0, 0)
