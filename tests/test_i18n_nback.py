from cognitive_data_arcade.engine.i18n import EN, PL


def test_nback_strings_en():
    assert EN.nback_level_title == "N-Back Memory Grid"
    assert EN.nback_level_1 == "1-back"
    assert EN.nback_level_2 == "2-back"
    assert EN.nback_level_3 == "3-back"
    assert EN.nback_level_adaptive == "Adaptive"
    assert len(EN.nback_level_descs) == 4


def test_nback_strings_pl():
    assert PL.nback_level_title == "N-Back Memory Grid"
    assert PL.nback_level_1 == "1-back"
    assert PL.nback_level_2 == "2-back"
    assert PL.nback_level_3 == "3-back"
    assert PL.nback_level_adaptive == "Adaptacyjny"
    assert PL.nback_level_descs[1] == "o 2 kroki wstecz"
    assert PL.nback_hint_keys == (("A", "pozycja się powtarza"), ("L", "litera się powtarza"))
