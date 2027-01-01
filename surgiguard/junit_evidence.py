"""Inspect pytest JUnit evidence without inferring clinical validation."""
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from stat import S_ISREG


def inspect_junit(path, *, required_cases=()):
    """Require nonempty, unskipped, failure-free testcase evidence.

    Optional required cases are exact (classname, name) pairs, each unique.
    """
    result = dict(status="invalid", tests=0, passed=0, failures=0, errors=0, skipped=0)
    # Required identities must name real, nonempty testcase attributes.
    if isinstance(required_cases, (str, bytes, bytearray, memoryview, Mapping)):
        return result
    try:
        required_cases = tuple(required_cases)
    except (TypeError, ValueError, RuntimeError, OSError):
        return result
    if any(not isinstance(identity, tuple) or len(identity) != 2 or
           any(not isinstance(part, str) or not part.strip() for part in identity)
           for identity in required_cases):
        return result
    if len(set(required_cases)) != len(required_cases):
        return result
    try:
        report_path = Path(path)
        if not S_ISREG(report_path.stat().st_mode):
            return result
        root = ET.parse(report_path).getroot()
    except (FileNotFoundError, NotADirectoryError):
        return dict(result, status="missing")
    except (OSError, ET.ParseError, LookupError, ValueError, TypeError):
        return result
    if root.tag not in ("testsuite", "testsuites"):
        return result
    # Pytest emits unqualified JUnit tags. Reject ambiguous namespaced
    # structural/outcome tags rather than silently ignoring them.
    structural = {"testsuite", "testsuites", "testcase", "failure", "error", "skipped"}
    for node in root.iter():
        if node.tag.startswith("{") and node.tag.rsplit("}", 1)[-1] in structural:
            return result
    # A testcase must belong directly to a suite; arbitrary wrappers can
    # otherwise turn malformed evidence into a passing report.
    parents = {child: parent for parent in root.iter() for child in parent}
    # Suites must not be hidden inside testcase or arbitrary metadata nodes.
    for suite in root.iter():
        if suite is root:
            continue
        if suite.tag == "testsuite" and parents[suite].tag not in ("testsuite", "testsuites"):
            return result
        if suite.tag == "testsuites":
            return result
    for case in root.iter("testcase"):
        if parents[case].tag != "testsuite":
            return result
    # Outcome elements outside a direct testcase are malformed evidence.
    for node in root.iter():
        if node.tag in ("failure", "error", "skipped"):
            if node not in parents or parents[node].tag != "testcase":
                return result
    cases = list(root.iter("testcase"))


    # Reject ambiguous namespaced identity attributes before qualification.
    for case in cases:
        if any(key.startswith("{") and key.rsplit("}", 1)[-1] in ("classname", "name")
               for key in case.attrib):
            return result
    result["tests"] = len(cases)
    for case in cases:
        outcomes = [child.tag for child in case if child.tag in ("failure", "error", "skipped")]
        if len(outcomes) > 1:
            return dict(result, status="invalid")
        key = {"failure": "failures", "error": "errors", "skipped": "skipped"}.get(
            outcomes[0] if outcomes else None, "passed")
        result[key] += 1
    # Aggregate each suite once, children before parents, avoiding repeated
    # descendant scans for deeply nested reports.
    totals = {}
    for suite in reversed(list(root.iter())):
        if suite.tag not in ("testsuite", "testsuites"):
            continue
        expected = dict(tests=0, failures=0, errors=0, skipped=0)
        for child in suite:
            if child.tag == "testcase":
                expected["tests"] += 1
                for outcome, key in (("failure", "failures"), ("error", "errors"),
                                     ("skipped", "skipped")):
                    expected[key] += child.find(outcome) is not None
            elif child.tag == "testsuite":
                for key in expected:
                    expected[key] += totals[child][key]
        totals[suite] = expected
        # Namespaced count declarations are ambiguous, not absent counts.
        if any(key.startswith("{") and key.rsplit("}", 1)[-1] in expected
               for key in suite.attrib):
            return result
        for key, value in expected.items():
            if key in suite.attrib:
                declared = suite.attrib[key]
                # Compare decimal text without interpreter integer digit limits.
                if (not declared.isascii() or not declared.isdecimal() or
                        (declared.lstrip("0") or "0") != str(value)):
                    return result
    identities = Counter((case.get("classname"), case.get("name")) for case in cases)
    if not cases:
        result["status"] = "empty"
    elif result["failures"] or result["errors"]:
        result["status"] = "failed"
    elif result["skipped"]:
        result["status"] = "incomplete"
    elif any(identities[identity] != 1 for identity in required_cases):
        result["status"] = "incomplete"
    else:
        result["status"] = "passed"
    return result
