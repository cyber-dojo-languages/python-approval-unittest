"""Makes approvaltests' MultiReporter.report say whether it reported.

MultiReporter.report runs each of its reporters but returns None, and
FirstWorkingReporter reads None as "not working", so every failing verify()
raises ReporterNotWorkingException after the diff has been reported.
ReportOnCyberDojo, which every test file of this start-point sets as the
default reporter, is a MultiReporter.

The build stops once an approvaltests release answers truthily by itself, so
this script and its lines in Dockerfile.base get deleted rather than left
patching a file that no longer needs it.
"""

import importlib
import inspect
import sys

from approvaltests.core.reporter import Reporter
from approvaltests.reporters import multi_reporter

UNFIXED_BODY = """\
        for reporter in self.reporters:
            reporter.report(received_path, approved_path)
"""

PATCHED_BODY = """\
        results = [
            reporter.report(received_path, approved_path)
            for reporter in self.reporters
        ]
        return any(results)
"""


class WorkingReporter(Reporter):
    """A reporter that always succeeds, to probe MultiReporter with."""

    def report(self, received_path: str, approved_path: str) -> bool:
        """Returns True without reporting anything."""
        return True


def multi_reporter_answer() -> object:
    """Returns what a MultiReporter holding one working reporter answers."""
    reporter = multi_reporter.MultiReporter(WorkingReporter())
    return reporter.report("unused.received.txt", "unused.approved.txt")


def main() -> None:
    """Patches MultiReporter.report, stopping the build if it is not needed."""
    if multi_reporter_answer():
        sys.exit(
            "approvaltests MultiReporter.report now returns a truthy value."
            " Delete docker/patch_multi_reporter.py and its lines in"
            " docker/Dockerfile.base."
        )
    path = inspect.getsourcefile(multi_reporter)
    with open(path, encoding="utf8") as file:
        source = file.read()
    if source.count(UNFIXED_BODY) != 1:
        print(source, file=sys.stderr)
        sys.exit(f"{path} is not the source this patch expects.")
    with open(path, mode="w", encoding="utf8") as file:
        file.write(source.replace(UNFIXED_BODY, PATCHED_BODY))
    importlib.reload(multi_reporter)
    if not multi_reporter_answer():
        sys.exit(f"{path} still answers falsily after patching.")


if __name__ == "__main__":
    main()
