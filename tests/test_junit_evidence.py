import pytest

from surgiguard.junit_evidence import inspect_junit


@pytest.mark.parametrize("xml,status", [
    (None, "missing"), ("<broken", "invalid"),
    ("<testsuites/>", "empty"),
    ('<testsuite tests="1"><testcase/></testsuite>', "passed"),
    ('<testsuite><testcase><skipped/></testcase></testsuite>', "incomplete"),
    ('<testsuite><testcase><failure/></testcase></testsuite>', "failed"),
    ('<testsuite><testcase><error/></testcase></testsuite>', "failed"),
    ('<testsuite tests="2"><testcase/></testsuite>', "invalid"),
    ('<testsuite><testcase><failure/><skipped/></testcase></testsuite>', "invalid"),
])
def test_junit_status(tmp_path, xml, status):
    path = tmp_path / "report.xml"
    if xml is not None:
        path.write_text(xml, encoding="utf-8")
    assert inspect_junit(path)["status"] == status


def test_counts(tmp_path):
    path = tmp_path / "report.xml"
    path.write_text('<testsuites><testsuite tests="3" failures="1" errors="0" skipped="1">'
                    '<testcase/><testcase><failure/></testcase><testcase><skipped/></testcase>'
                    '</testsuite></testsuites>', encoding="utf-8")
    assert inspect_junit(path) == dict(status="failed", tests=3, passed=1,
                                      failures=1, errors=0, skipped=1)


@pytest.mark.parametrize("attribute", ["tests", "failures", "errors", "skipped"])
def test_aggregate_counts_must_match(tmp_path, attribute):
    path = tmp_path / "report.xml"
    wrong = 2 if attribute == "tests" else 1
    path.write_text(f'<testsuites {attribute}="{wrong}"><testsuite>'
                    '<testcase/></testsuite></testsuites>', encoding="utf-8")
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("xml", [
    "<testsuites><testcase/></testsuites>",
    "<testsuite><wrapper><testcase/></wrapper></testsuite>",
    "<testsuite><testcase><testcase/></testcase></testsuite>",
])
def test_testcase_requires_direct_suite_parent(tmp_path, xml):
    path = tmp_path / "report.xml"
    path.write_text(xml, encoding="utf-8")
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("outcome", ["failure", "error", "skipped"])
@pytest.mark.parametrize("wrapped", [False, True])
def test_outcome_requires_direct_testcase_parent(tmp_path, outcome, wrapped):
    path = tmp_path / "report.xml"
    node = f"<{outcome}/>"
    body = f"<testcase><wrapper>{node}</wrapper></testcase>" if wrapped else f"<testcase/>{node}"
    path.write_text(f"<testsuite>{body}</testsuite>", encoding="utf-8")
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("xml", [
    "<testsuites><wrapper><testsuite><testcase/></testsuite></wrapper></testsuites>",
    "<testsuite><testcase><testsuite><testcase/></testsuite></testcase></testsuite>",
    "<testsuites><testsuites><testsuite><testcase/></testsuite></testsuites></testsuites>",
])
def test_reject_misplaced_suite(tmp_path, xml):
    path = tmp_path / "report.xml"
    path.write_text(xml, encoding="utf-8")
    assert inspect_junit(path)["status"] == "invalid"


def test_nested_suite_is_supported(tmp_path):
    path = tmp_path / "report.xml"
    path.write_text('<testsuites><testsuite><testsuite><testcase/></testsuite></testsuite></testsuites>', encoding="utf-8")
    assert inspect_junit(path)["status"] == "passed"


@pytest.mark.parametrize("encoding", ["unknown-encoding", "UTF-32"])
def test_unsupported_xml_encoding_is_invalid(tmp_path, encoding):
    path = tmp_path / "report.xml"
    path.write_bytes(f'<?xml version="1.0" encoding="{encoding}"?><testsuite><testcase/></testsuite>'.encode("ascii"))
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("tag", ["failure", "error", "skipped"])
def test_namespaced_outcome_is_invalid(tmp_path, tag):
    path = tmp_path / "report.xml"
    path.write_text(f'<testsuite xmlns:x="urn:unexpected"><testcase>'
                    f'<x:{tag}/></testcase></testsuite>', encoding="utf-8")
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("attribute", ["tests", "failures", "errors", "skipped"])
@pytest.mark.parametrize("aggregate", [False, True])
def test_namespaced_count_is_invalid(tmp_path, attribute, aggregate):
    path = tmp_path / "report.xml"
    suite = "<testsuite><testcase/></testsuite>"
    if aggregate:
        xml = f'<testsuites xmlns:x="urn:unexpected" x:{attribute}="99">{suite}</testsuites>'
    else:
        xml = f'<testsuite xmlns:x="urn:unexpected" x:{attribute}="99"><testcase/></testsuite>'
    path.write_text(xml, encoding="utf-8")
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("count,attribute", [("+1", "tests"), (" 1 ", "tests"),
                                            ("0_1", "tests"), ("١", "tests"),
                                            ("-0", "failures")])
def test_noncanonical_count_is_invalid(tmp_path, count, attribute):
    path = tmp_path / "report.xml"
    path.write_text(f'<testsuite {attribute}="{count}"><testcase/></testsuite>', encoding="utf-8")
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("count,status", [("0" * 5000 + "1", "passed"),
                                          ("9" * 5000, "invalid")])
def test_long_decimal_count(tmp_path, count, status):
    path = tmp_path / "report.xml"
    path.write_text(f'<testsuite tests="{count}"><testcase/></testsuite>', encoding="utf-8")
    assert inspect_junit(path)["status"] == status


@pytest.mark.parametrize("body,status", [
    ('<testcase classname="tests.other" name="native"/>', "incomplete"),
    ('<testcase classname="tests.mount" name="native_extra"/>', "incomplete"),
    ('<testcase classname="tests.mount" name="native"/>', "passed"),
    ('<testcase classname="tests.mount" name="native"/>' * 2, "incomplete"),
    ('<testcase classname="tests.mount" name="native"><skipped/></testcase>', "incomplete"),
    ('<testcase classname="tests.mount" name="native"><failure/></testcase>', "failed"),
])
def test_required_case_identity(tmp_path, body, status):
    path = tmp_path / "report.xml"
    path.write_text(f"<testsuite>{body}</testsuite>", encoding="utf-8")
    assert inspect_junit(path, required_cases=[("tests.mount", "native")])["status"] == status


@pytest.mark.parametrize("attribute", ["classname", "name"])
def test_namespaced_case_identity_is_invalid(tmp_path, attribute):
    path = tmp_path / "report.xml"
    path.write_text(f'<testsuite xmlns:x="urn:unexpected"><testcase classname="tests.mount" '
                    f'name="native" x:{attribute}="other"/></testsuite>', encoding="utf-8")
    assert inspect_junit(path, required_cases=[("tests.mount", "native")])["status"] == "invalid"


@pytest.mark.parametrize("identity", [(None, None), ("", "native"), ("tests.mount", " "), ("native",)])
def test_invalid_required_identity(tmp_path, identity):
    path = tmp_path / "report.xml"
    path.write_text("<testsuite><testcase/></testsuite>", encoding="utf-8")
    assert inspect_junit(path, required_cases=[identity])["status"] == "invalid"


@pytest.mark.parametrize("required_cases", [None, 42, False])
def test_noniterable_required_cases_is_invalid(tmp_path, required_cases):
    path = tmp_path / "report.xml"
    path.write_text('<testsuite><testcase classname="tests.mount" name="native"/></testsuite>',
                    encoding="utf-8")
    assert inspect_junit(path, required_cases=required_cases)["status"] == "invalid"


@pytest.mark.parametrize("required_cases", ["", b"", bytearray(), memoryview(b""), memoryview(b"x"), {}, "native", {("tests.mount", "native"): True}])
def test_invalid_requirement_container(tmp_path, required_cases):
    path = tmp_path / "report.xml"
    path.write_text('<testsuite><testcase classname="tests.mount" name="native"/></testsuite>',
                    encoding="utf-8")
    assert inspect_junit(path, required_cases=required_cases)["status"] == "invalid"


@pytest.mark.parametrize("duplicate", [False, True])
def test_required_identity_collection_uniqueness(tmp_path, duplicate):
    path = tmp_path / "report.xml"
    path.write_text('<testsuite><testcase classname="tests.mount" name="native"/>'
                    '<testcase classname="tests.mount" name="recovery"/></testsuite>',
                    encoding="utf-8")
    identities = [("tests.mount", "native"), ("tests.mount", "recovery")]
    if duplicate:
        identities.append(identities[0])
    assert inspect_junit(path, required_cases=identities)["status"] == (
        "invalid" if duplicate else "passed")


@pytest.mark.parametrize("duplicate", [False, True])
def test_required_identity_across_nested_suites(tmp_path, duplicate):
    path = tmp_path / "report.xml"
    case = '<testcase classname="tests.mount" name="native"/>'
    other = case if duplicate else '<testcase classname="tests.mount" name="recovery"/>'
    path.write_text(f'<testsuites><testsuite>{case}<testsuite>{other}</testsuite>'
                    '</testsuite></testsuites>', encoding="utf-8")
    assert inspect_junit(path, required_cases=[("tests.mount", "native")])["status"] == (
        "incomplete" if duplicate else "passed")


@pytest.mark.parametrize("path", [None, 42, b"report.xml"])
def test_invalid_report_path_is_invalid(path):
    assert inspect_junit(path)["status"] == "invalid"


def test_directory_report_path_is_invalid(tmp_path):
    assert inspect_junit(tmp_path)["status"] == "invalid"


def test_fifo_report_path_is_invalid(tmp_path):
    import os
    if not hasattr(os, "mkfifo"):
        pytest.skip("POSIX FIFO unavailable")
    path = tmp_path / "report.xml"
    os.mkfifo(path)
    assert inspect_junit(path)["status"] == "invalid"


@pytest.mark.parametrize("inner_count,status", [(1, "failed"), (2, "invalid")])
def test_nested_suite_aggregate_outcomes(tmp_path, inner_count, status):
    path = tmp_path / "report.xml"
    path.write_text(
        '<testsuites tests="4" failures="1" errors="1" skipped="1">'
        '<testsuite tests="4" failures="1" errors="1" skipped="1">'
        '<testcase/><testcase><error/></testcase><testcase><skipped/></testcase>'
        f'<testsuite tests="{inner_count}" failures="1" errors="0" skipped="0">'
        '<testcase><failure/></testcase></testsuite></testsuite></testsuites>',
        encoding="utf-8")
    assert inspect_junit(path) == dict(status=status, tests=4, passed=1,
                                      failures=1, errors=1, skipped=1)


def test_deep_nested_suite_counts(tmp_path):
    path = tmp_path / "report.xml"
    depth = 1200
    path.write_text('<testsuite tests="1">' * depth + '<testcase/>' +
                    '</testsuite>' * depth, encoding="utf-8")
    assert inspect_junit(path)["status"] == "passed"


@pytest.mark.parametrize("name", ["bad\x00report.xml", "missing/report.xml"])
def test_report_path_stat_classification(tmp_path, name):
    expected = "invalid" if "\x00" in name else "missing"
    assert inspect_junit(tmp_path / name)["status"] == expected


def test_report_below_regular_file_is_missing(tmp_path):
    parent = tmp_path / "not_a_directory"
    parent.write_text("placeholder", encoding="utf-8")
    assert inspect_junit(parent / "report.xml")["status"] == "missing"


@pytest.mark.parametrize("error", [ValueError, RuntimeError, OSError])
def test_broken_requirement_iterator_is_invalid(tmp_path, error):
    path = tmp_path / "report.xml"
    path.write_text("<testsuite><testcase/></testsuite>", encoding="utf-8")

    def requirements():
        yield ("tests.mount", "native")
        raise error("broken requirement source")

    assert inspect_junit(path, required_cases=requirements())["status"] == "invalid"
