from utils import theme


def test_change_color_follows_the_value_as_shown():
    assert theme.change_color(1.5) == f"color: {theme.POSITIVE}"
    assert theme.change_color(-1.5) == f"color: {theme.NEGATIVE}"
    for flat in (0, -0.001, float("nan")):
        assert theme.change_color(flat) == f"color: {theme.NEUTRAL}"
