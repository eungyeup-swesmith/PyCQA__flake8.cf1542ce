"""Command-line implementation of flake8."""
from __future__ import annotations

import sys
from typing import Sequence

from flake8.main import application


def main(argv: (Sequence[str] | None)=None) ->int:
    """Execute the main bit of the application.

    This handles the creation of an instance of :class:`Application`, runs it,
    and then exits the application.

    :param argv:
        The arguments to be passed to the application for parsing.
    """
    app = application.Application(argv)
    try:
        return app.run()
    except SystemExit as exc:
        code = exc.code
        if isinstance(code, int):
            return code
        if code is None:
            return 0
        try:
            return int(code)
        except Exception:
            return 0
