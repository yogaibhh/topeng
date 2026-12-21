"""Contoh di examples/ harus tetap jalan tanpa model dan tanpa extra apa pun."""

import runpy
from pathlib import Path


def test_contoh_tanpa_model_jalan(capsys):
    runpy.run_path(str(Path(__file__).parents[1] / "examples" / "coba_tanpa_model.py"), run_name="__main__")
    keluaran = capsys.readouterr().out
    assert "tersamar" in keluaran and "Euis" in keluaran
