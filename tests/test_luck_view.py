import pytest
from streamlit.testing.v1 import AppTest


def page(beaten):
    import numpy as np

    from utils.backtest_views import show_luck

    show_luck("Momentum", {"rule": 0.12, "random": np.linspace(0, 0.2, 1000), "beaten": beaten})


@pytest.mark.parametrize("beaten, short_of_bar", [(0.97, False), (0.6, True)])
def test_the_random_portfolio_section_renders(beaten, short_of_bar):
    at = AppTest.from_function(page, args=(beaten,)).run(timeout=30)
    assert not at.exception
    assert [m.value for m in at.metric] == ["12.0%", "10.0%", f"{beaten:.0%}"]
    text = " ".join(m.value for m in at.markdown)
    assert f"{1 - beaten:.1%} of random picks" in text
    assert ("95% bar" in text) == short_of_bar
