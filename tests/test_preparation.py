from unittest.mock import Mock

import pandas as pd
import pytest

from project import preparation


@pytest.mark.parametrize("failed", [False, True])
def test_online_acquisition_status(monkeypatch, failed):
    connection = Mock()
    monkeypatch.setattr(preparation, "ensure_directories", Mock())
    monkeypatch.setattr(preparation, "connect_wrds", lambda: connection)
    for name in ("download_futures", "download_equities"):
        monkeypatch.setattr(preparation, name, Mock())
    records = [{"dataset": "vix", "status": "downloaded", "rows": 5}]
    if failed:
        records.append({"dataset": "cot_2025", "status": "failed", "error": "timeout"})
    monkeypatch.setattr(preparation, "download_public", Mock(return_value=pd.DataFrame(records)))
    if failed:
        with pytest.raises(RuntimeError, match=r"(?s)cot_2025.*timeout"):
            preparation.acquire_data()
    else:
        preparation.acquire_data()
    connection.close.assert_called_once()
