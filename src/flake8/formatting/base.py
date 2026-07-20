"""The base class and interface for all formatting plugins."""
from __future__ import annotations

import argparse
import os
import sys
from typing import IO

from flake8.formatting import _windows_color
from flake8.statistics import Statistics
from flake8.violation import Violation


class BaseFormatter:
    """Class defining the formatter interface.

    .. attribute:: options

        The options parsed from both configuration files and the command-line.

    .. attribute:: filename

        If specified by the user, the path to store the results of the run.

    .. attribute:: output_fd

        Initialized when the :meth:`start` is called. This will be a file
        object opened for writing.

    .. attribute:: newline

        The string to add to the end of a line. This is only used when the
        output filename has been specified.
    """

    def __init__(self, options: argparse.Namespace) ->None:
        """Initialize with the options parsed from config and cli.

        This also calls a hook, :meth:`after_init`, so subclasses do not need
        to call super to call this method.

        :param options:
            User specified configuration parsed from both configuration files
            and the command-line interface.
        """
        self.options = options
        # Support both `output_file` and `filename` as possible option names.
        self.filename = getattr(options, "output_file", None)
        if self.filename is None:
            self.filename = getattr(options, "filename", None)

        self.output_fd: IO[str] | None = None
        self.newline = ""

        self.after_init()

    def after_init(self) ->None:
        """Initialize the formatter further."""
        return None

    def beginning(self, filename: str) ->None:
        """Notify the formatter that we're starting to process a file.

        :param filename:
            The name of the file that Flake8 is beginning to report results
            from.
        """
        return None

    def finished(self, filename: str) ->None:
        """Notify the formatter that we've finished processing a file.

        :param filename:
            The name of the file that Flake8 has finished reporting results
            from.
        """
        return None

    def start(self) ->None:
        """Prepare the formatter to receive input.

        This defaults to initializing :attr:`output_fd` if :attr:`filename`
        """
        if self.filename:
            # Attempt to create/ensure directory exists if needed; fail-safe.
            parent_dir = os.path.dirname(self.filename)
            if parent_dir and not os.path.exists(parent_dir):
                try:
                    os.makedirs(parent_dir, exist_ok=True)
                except Exception:
                    pass
            self.output_fd = open(self.filename, "w", encoding="utf-8")
            self.newline = os.linesep
        else:
            self.output_fd = None
            self.newline = ""
        return None

    def handle(self, error: Violation) ->None:
        """Handle an error reported by Flake8.

        This defaults to calling :meth:`format`, :meth:`show_source`, and
        then :meth:`write`. To extend how errors are handled, override this
        method.

        :param error:
            This will be an instance of
            :class:`~flake8.violation.Violation`.
        """
        line = self.format(error)
        if line is None:
            return
        source = self.show_source(error)
        self.write(line, source)

    def format(self, error: Violation) ->(str | None):
        """Format an error reported by Flake8.

        This method **must** be implemented by subclasses.

        :param error:
            This will be an instance of
            :class:`~flake8.violation.Violation`.
        :returns:
            The formatted error string.
        """
        raise NotImplementedError

    def show_statistics(self, statistics: Statistics) ->None:
        """Format and print the statistics."""
        return None

    def show_benchmarks(self, benchmarks: list[tuple[str, float]]) ->None:
        """Format and print the benchmarks."""
        return None

    def show_source(self, error: Violation) ->(str | None):
        """Show the physical line generating the error.

        This also adds an indicator for the particular part of the line that
        is reported as generating the problem.

        :param error:
            This will be an instance of
            :class:`~flake8.violation.Violation`.
        :returns:
            The formatted error string if the user wants to show the source.
            If the user does not want to show the source, this will return
            ``None``.
        """
        return None

    def _write(self, output: str) ->None:
        """Handle logic of whether to use an output file or print()."""
        out = _windows_color(output)
        if self.output_fd:
            self.output_fd.write(out)
            self.output_fd.flush()
        else:
            sys.stdout.write(out)
            sys.stdout.flush()

    def write(self, line: (str | None), source: (str | None)) ->None:
        """Write the line either to the output file or stdout.

        This handles deciding whether to write to a file or print to standard
        out for subclasses. Override this if you want behaviour that differs
        from the default.

        :param line:
            The formatted string to print or write.
        :param source:
            The source code that has been formatted and associated with the
            line of output.
        """
        if line is not None:
            self._write(str(line) + (self.newline or ""))
        if source is not None:
            self._write(str(source) + (self.newline or ""))

    def stop(self) ->None:
        """Clean up after reporting is finished."""
        if getattr(self, "output_fd", None):
            try:
                self.output_fd.close()
            finally:
                self.output_fd = None
