import csv
import json
from unittest.mock import Mock, call

import pytest

from sec_ratios.cli import main


@pytest.fixture
def run_cli(tmp_path, monkeypatch):
    client_factory = Mock()
    client_factory.return_value.fetch_financials.side_effect = {
        "ALPHA": {
            "revenue": 100,
            "net_income": 20,
            "shareholders_equity": 50,
            "total_debt": 25,
            "current_assets": 40,
            "current_liabilities": 20,
        },
        "BETA": {
            "revenue": 200,
            "net_income": 20,
            "shareholders_equity": 100,
            "total_debt": 25,
        },
    }.__getitem__
    monkeypatch.setattr("sec_ratios.cli.EdgarClient", client_factory)

    def run(*args):
        main([
            *args,
            "--user-agent",
            "Offline CLI test cli@example.invalid",
            "--cache-db",
            str(tmp_path / "test.sqlite3"),
        ])

    return run, client_factory


def test_single_ticker_preserves_json_output(run_cli, capsys):
    run, client_factory = run_cli
    run("ALPHA")

    data = json.loads(capsys.readouterr().out)
    assert data["ticker"] == "ALPHA"
    assert data["financials"]["revenue"] == 100
    assert data["ratios"]["net_margin"] == 0.2
    client_factory.return_value.fetch_financials.assert_called_once_with("ALPHA")


def test_multiple_tickers_compare_side_by_side_in_input_order(run_cli, capsys):
    run, client_factory = run_cli
    run("beta", "alpha")

    rows = [line.split() for line in capsys.readouterr().out.splitlines()]
    assert rows[0] == ["ratio", "BETA", "ALPHA"]
    assert ["net_margin", "0.1", "0.2"] in rows
    assert ["current_ratio", "-", "2.0"] in rows
    client_factory.assert_called_once()
    assert client_factory.return_value.fetch_financials.call_args_list == [
        call("BETA"),
        call("ALPHA"),
    ]


def test_export_csv_has_one_ratio_row_per_ticker(run_cli, tmp_path, capsys):
    run, _ = run_cli
    path = tmp_path / "comparison.CSV"
    run("BETA", "ALPHA", "--export", str(path))

    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["ticker"] for row in rows] == ["BETA", "ALPHA"]
    assert rows[0]["net_margin"] == "0.1"
    assert rows[0]["current_ratio"] == ""
    assert rows[1]["current_ratio"] == "2.0"
    assert capsys.readouterr().out == ""


def test_export_json_keeps_financials_and_missing_ratios(run_cli, tmp_path, capsys):
    run, _ = run_cli
    path = tmp_path / "comparison.json"
    run("ALPHA", "BETA", "--export", str(path))

    data = json.loads(path.read_text(encoding="utf-8"))
    assert [record["ticker"] for record in data] == ["ALPHA", "BETA"]
    assert data[0]["financials"]["revenue"] == 100
    assert data[0]["ratios"]["current_ratio"] == 2.0
    assert data[1]["ratios"]["current_ratio"] is None
    assert capsys.readouterr().out == ""


def test_unsupported_export_extension_fails_before_fetching(run_cli, tmp_path, capsys):
    run, client_factory = run_cli
    path = tmp_path / "comparison.tsv"
    with pytest.raises(SystemExit) as error:
        run("ALPHA", "--export", str(path))

    assert error.value.code == 2
    assert "--export requires a .csv or .json filename" in capsys.readouterr().err
    assert not path.exists()
    client_factory.assert_not_called()


def test_write_error_is_a_cli_diagnostic(run_cli, tmp_path, capsys):
    run, _ = run_cli
    path = tmp_path / "no-such-directory" / "ratios.csv"
    with pytest.raises(SystemExit) as error:
        run("ALPHA", "--export", str(path))

    assert error.value.code == 2
    assert "cannot write export" in capsys.readouterr().err


def test_export_must_not_overwrite_cache(run_cli, tmp_path, capsys):
    _, client_factory = run_cli
    path = tmp_path / "cache.csv"
    with pytest.raises(SystemExit) as error:
        main([
            "ALPHA",
            "--user-agent",
            "Offline CLI test cli@example.invalid",
            "--cache-db",
            str(path),
            "--export",
            str(path),
        ])

    assert error.value.code == 2
    assert "--export must not overwrite the cache database" in capsys.readouterr().err
    assert not path.exists()
    client_factory.assert_not_called()
