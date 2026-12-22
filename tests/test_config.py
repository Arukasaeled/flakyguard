from pathlib import Path

import pytest

from flakyguard.cli import main
from flakyguard.config import ConfigError, load_config


def write_config(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "pyproject.toml"
    path.write_text("[tool.flakyguard]\n" + body, encoding="utf-8")
    return path


def write_run(path: Path, failed: bool) -> None:
    failure = "<failure message='boom'/>" if failed else ""
    path.write_text(
        "<testsuite><testcase classname='pkg' name='test_a'>"
        + failure
        + "</testcase></testsuite>",
        encoding="utf-8",
    )


def flaky_reports(tmp_path: Path) -> list[str]:
    # Pass, pass, fail: one flaky test (score ~0.92) over 3 runs.
    reports = []
    for index, failed in enumerate([False, False, True], start=1):
        path = tmp_path / f"run{index}.xml"
        write_run(path, failed)
        reports.append(str(path))
    return reports


def test_load_config_missing_file(tmp_path):
    assert load_config(tmp_path / "pyproject.toml") == {}


def test_load_config_without_section(tmp_path):
    path = tmp_path / "pyproject.toml"
    path.write_text("[project]\nname = 'demo'\n", encoding="utf-8")
    assert load_config(path) == {}


def test_load_config_parses_all_keys(tmp_path):
    path = write_config(
        tmp_path,
        "min_runs = 5\nmin_score = 1\nmax_flaky = 0\nsort = 'name'\nfail_on_flaky = true\n",
    )
    assert load_config(path) == {
        "min_runs": 5,
        "min_score": 1.0,
        "max_flaky": 0,
        "fail_on_flaky": True,
        "sort": "name",
    }


def test_load_config_invalid_toml(tmp_path):
    path = write_config(tmp_path, "min_runs = \n")
    with pytest.raises(ConfigError, match="invalid TOML"):
        load_config(path)


def test_load_config_unknown_key(tmp_path):
    path = write_config(tmp_path, "min_run = 5\n")
    with pytest.raises(ConfigError, match="unknown"):
        load_config(path)


@pytest.mark.parametrize(
    "body",
    [
        "min_runs = '5'\n",
        "min_runs = true\n",
        "max_flaky = 1.5\n",
        "min_score = 'high'\n",
        "fail_on_flaky = 'yes'\n",
        "sort = 'fast'\n",
    ],
)
def test_load_config_wrong_types(tmp_path, body):
    with pytest.raises(ConfigError, match="must be"):
        load_config(write_config(tmp_path, body))


def test_cli_uses_config_max_flaky(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_config(tmp_path, "max_flaky = 0\n")
    reports = flaky_reports(tmp_path)
    assert main(reports) == 1
    # CLI flags take precedence over the config file.
    assert main(reports + ["--max-flaky", "5"]) == 0


def test_cli_uses_config_min_runs_and_fail_on_flaky(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_config(tmp_path, "min_runs = 5\nfail_on_flaky = true\n")
    reports = flaky_reports(tmp_path)
    # Only 3 runs, so nothing is flaky yet under the config threshold.
    assert main(reports) == 0
    assert main(reports + ["--min-runs", "3"]) == 1
    assert main(reports + ["--min-runs", "3", "--no-fail-on-flaky"]) == 0


def test_cli_uses_config_min_score(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_config(tmp_path, "min_score = 0.99\nfail_on_flaky = true\n")
    reports = flaky_reports(tmp_path)
    assert main(reports) == 0
    assert main(reports + ["--min-score", "0.5"]) == 1


def test_cli_invalid_toml_errors_without_traceback(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    write_config(tmp_path, "min_runs = \n")
    with pytest.raises(SystemExit) as excinfo:
        main(flaky_reports(tmp_path))
    assert excinfo.value.code == 2
    assert "invalid TOML" in capsys.readouterr().err
