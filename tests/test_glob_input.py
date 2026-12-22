"""Expand quoted report filename patterns in the CLI."""

import json

import pytest

from flakyguard.cli import main


def write_run(path, name, failed=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    outcome = '<failure message="boom"/>' if failed else ""
    path.write_text(
        f'<testsuite><testcase name="{name}">{outcome}</testcase></testsuite>',
        encoding="utf-8",
    )


@pytest.mark.parametrize("absolute", [False, True])
def test_recursive_glob_matches_explicit_reports(tmp_path, monkeypatch, capsys, absolute):
    monkeypatch.chdir(tmp_path)
    # Create reports out of order so the last CTRF run checks sorting too.
    write_run(tmp_path / "reports/b/TEST-2.xml", "last")
    write_run(tmp_path / "reports/a/TEST-1.xml", "first", failed=True)
    write_run(tmp_path / "extra.xml", "extra")
    (tmp_path / "reports/a/TEST-folder.xml").mkdir()
    (tmp_path / "reports/a/not-a-report.txt").write_text("not XML")
    pattern = "reports/**/TEST-*.xml"
    if absolute:
        pattern = str(tmp_path / pattern)
    assert main(["extra.xml", "reports/a/TEST-1.xml", "reports/b/TEST-2.xml", "--ctrf"]) == 0
    expected = json.loads(capsys.readouterr().out)
    assert main(["extra.xml", pattern, "--ctrf"]) == 0
    assert json.loads(capsys.readouterr().out) == expected


def test_literal_brackets_take_precedence(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_run(tmp_path / "run[1].xml", "literal")
    write_run(tmp_path / "run1.xml", "different")
    assert main(["run[1].xml", "--ctrf"]) == 0
    results = json.loads(capsys.readouterr().out)["results"]
    assert [test["name"] for test in results["tests"]] == ["literal"]
    assert results["extra"]["flakyguard.history"]["reportCount"] == 1


def test_unmatched_pattern_is_not_silently_ignored(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_run(tmp_path / "extra.xml", "extra")
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports/TEST-folder.xml").mkdir()
    assert main(["extra.xml", "reports/TEST-*.xml"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "No report files match pattern" in captured.err
    assert "reports/TEST-*.xml" in captured.err


def test_history_cannot_overwrite_a_glob_input(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_run(tmp_path / "report.xml", "original")
    original = (tmp_path / "report.xml").read_bytes()
    with pytest.raises(SystemExit) as exc:
        main(["*.xml", "--history", "report.xml"])
    assert exc.value.code == 2
    assert "--history must use a different file" in capsys.readouterr().err
    assert (tmp_path / "report.xml").read_bytes() == original
