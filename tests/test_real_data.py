from utils.data import load_data


def test_real_dataset_loads_completely():
    df = load_data.__wrapped__()
    assert df.Company.nunique() == 10
    assert df.Signed.between(-1, 1).all()
    assert df.Year.between(2017, 2025).all()
    assert df.Quarter[df.Form == "10-K"].eq(0).all()
    assert df.Quarter[df.Form == "10-Q"].between(1, 3).all()
    assert not df.duplicated(["Company", "Form", "Year", "Quarter", "Section"]).any()
