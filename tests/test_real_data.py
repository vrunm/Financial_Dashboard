from utils.data import load_data


def test_real_dataset_loads_completely():
    df = load_data.__wrapped__()
    assert df.Company.nunique() == 10
    assert df.Signed.between(-1, 1).all()
    assert len(df) == 49 * 10
