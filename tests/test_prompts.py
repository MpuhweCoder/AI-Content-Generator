import pytest

from content_generator.prompts import CONTENT_TYPES, TONES, build_prompt


def test_all_three_types_available():
    assert set(CONTENT_TYPES) == {"blog", "caption", "summary"}


@pytest.mark.parametrize("key", list(CONTENT_TYPES))
def test_prompt_contains_inputs(key):
    system, user = build_prompt(key, "solar energy", "Casual", 300)
    assert system
    assert "solar energy" in user
    assert "casual" in user
    assert "300" in user


def test_refinement_is_included():
    _, user = build_prompt("blog", "x", "Professional", 200, refinement="make it shorter")
    assert "make it shorter" in user


def test_unknown_type():
    with pytest.raises(ValueError):
        build_prompt("poem", "x", "Casual", 100)


def test_assignment_tones_available():
    assert {"Professional", "Informative", "Casual", "Friendly", "Persuasive", "Creative"} <= set(TONES)


def test_previous_content_is_sent_for_refinement():
    _, user = build_prompt(
        "blog",
        "topic",
        "Professional",
        200,
        refinement="make it shorter",
        previous_content="Existing draft text.",
    )
    assert "Existing draft text." in user
    assert "make it shorter" in user
