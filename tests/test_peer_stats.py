import pandas as pd

from utils.screener import peer_stats


def test_peer_statistics_skip_missing_and_negative_multiples():
    table = pd.DataFrame({"P/E": [10.0, 20.0, 60.0, -5.0, None], "FCF yield": [0.05, -0.01, 0.02, None, None],
                          "Note": [""] * 5})
    stats = peer_stats(table)
    assert list(stats.index) == ["High", "Mean", "Median", "Low"]
    assert list(stats["P/E"]) == [60.0, 30.0, 20.0, 10.0]
    assert stats.loc["Low", "FCF yield"] == -0.01
    assert "Note" not in stats
