"""Small reports from synthetic suites run with Gradle 8.14.3 (JUnit 4),
Jest (jest-junit 16.0.0) and gotestsum (Go 1.24.4).
Timestamps and hostnames are anonymized, and the Jest stack is trimmed.
"""

from pathlib import Path

from flakyguard.core import TestResult, parse_junit_xml

HERE = Path(__file__).parent


def test_gradle_report():
    assert parse_junit_xml(str(HERE / "gradle.xml")) == [
        TestResult("sample.ExampleTest::pending", "skipped", 0.001),
        TestResult("sample.ExampleTest::ready", "passed", 0.021),
    ]


def test_jest_junit_report():
    assert parse_junit_xml(str(HERE / "jest-junit.xml")) == [
        TestResult("sample ready::sample ready", "passed", 0.021),
        TestResult("sample pending::sample pending", "skipped", 0.0),
        TestResult("sample value::sample value", "failed", 0.001),
    ]


def test_gotestsum_report():
    assert parse_junit_xml(str(HERE / "gotestsum.xml")) == [
        TestResult("example.org/sample::TestValue", "failed", 0.0),
        TestResult("example.org/sample::TestPending", "skipped", 0.0),
        TestResult("example.org/sample::TestReady", "passed", 0.02),
    ]
