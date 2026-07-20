"""Plugin built-in to Flake8 to treat pyflakes as a plugin."""
from __future__ import annotations

import argparse
import ast
import logging
from typing import Any
from typing import Generator

import pyflakes.checker

from flake8.options.manager import OptionManager

LOG = logging.getLogger(__name__)

FLAKE8_PYFLAKES_CODES = {
    "UnusedImport": "F401",
    "ImportShadowedByLoopVar": "F402",
    "ImportStarUsed": "F403",
    "LateFutureImport": "F404",
    "ImportStarUsage": "F405",
    "ImportStarNotPermitted": "F406",
    "FutureFeatureNotDefined": "F407",
    "PercentFormatInvalidFormat": "F501",
    "PercentFormatExpectedMapping": "F502",
    "PercentFormatExpectedSequence": "F503",
    "PercentFormatExtraNamedArguments": "F504",
    "PercentFormatMissingArgument": "F505",
    "PercentFormatMixedPositionalAndNamed": "F506",
    "PercentFormatPositionalCountMismatch": "F507",
    "PercentFormatStarRequiresSequence": "F508",
    "PercentFormatUnsupportedFormatCharacter": "F509",
    "StringDotFormatInvalidFormat": "F521",
    "StringDotFormatExtraNamedArguments": "F522",
    "StringDotFormatExtraPositionalArguments": "F523",
    "StringDotFormatMissingArgument": "F524",
    "StringDotFormatMixingAutomatic": "F525",
    "FStringMissingPlaceholders": "F541",
    "MultiValueRepeatedKeyLiteral": "F601",
    "MultiValueRepeatedKeyVariable": "F602",
    "TooManyExpressionsInStarredAssignment": "F621",
    "TwoStarredExpressions": "F622",
    "AssertTuple": "F631",
    "IsLiteral": "F632",
    "InvalidPrintSyntax": "F633",
    "IfTuple": "F634",
    "BreakOutsideLoop": "F701",
    "ContinueOutsideLoop": "F702",
    "YieldOutsideFunction": "F704",
    "ReturnOutsideFunction": "F706",
    "DefaultExceptNotLast": "F707",
    "DoctestSyntaxError": "F721",
    "ForwardAnnotationSyntaxError": "F722",
    "RedefinedWhileUnused": "F811",
    "UndefinedName": "F821",
    "UndefinedExport": "F822",
    "UndefinedLocal": "F823",
    "DuplicateArgument": "F831",
    "UnusedVariable": "F841",
    "UnusedAnnotation": "F842",
    "RaiseNotImplemented": "F901",
}


class FlakesChecker(pyflakes.checker.Checker):
    """Subclass the Pyflakes checker to conform with the flake8 API."""
    with_doctest = False

    def __init__(self, tree: ast.AST, filename: str) ->None:
        """Initialize the PyFlakes plugin with an AST tree and filename."""
        """TODO: Implement this function"""
        # Initialize the base PyFlakes checker
        super().__init__(tree, filename)

        # Normalize builtins attribute to a list for PyFlakes
        builtins = getattr(self, "builtins", None)
        if builtins is None:
            builtins = []
        elif isinstance(builtins, str):
            builtins = [name.strip() for name in builtins.split(",") if name.strip()]
        self.builtins = builtins

    @classmethod
    def add_options(cls, parser: OptionManager) ->None:
        """Register options for PyFlakes on the Flake8 OptionManager."""
        """TODO: Implement this function"""
        parser.add_option(
            "--builtins",
            parse_from_config=True,
            default="",
            help="Comma-separated list of builtins to treat as defined by PyFlakes",
        )

    @classmethod
    def parse_options(cls, options: argparse.Namespace) ->None:
        """Parse option values from Flake8's OptionManager."""
        """TODO: Implement this function"""
        value = getattr(options, "builtins", "")
        if isinstance(value, str):
            cls.builtins = [name.strip() for name in value.split(",") if name.strip()]
        else:
            try:
                cls.builtins = list(value) if value is not None else []
            except TypeError:
                cls.builtins = []

    def run(self) ->Generator[tuple[int, int, str, type[Any]], None, None]:
        """Run the plugin."""
        """TODO: Implement this function"""
        # Call the base PyFlakes run method directly to obtain errors,
        # then adapt them to Flake8's expected (line, col, message, type) tuple.
        for error in pyflakes.checker.Checker.run(self):
            line = col = None
            message_text = ""
            code_name = ""

            # If PyFlakes yielded a tuple, unpack common shape
            if isinstance(error, tuple):
                if len(error) >= 3:
                    line, col, message_text = error[0], error[1], error[2]
                else:
                    line = getattr(error, "line", 0) or 0
                    col = getattr(error, "column", 0) or 0
                    message_text = str(error)
            else:
                # Try to extract common attributes from a message object
                line = getattr(error, "lineno", None)
                if line is None:
                    line = getattr(error, "line", 0)
                col = getattr(error, "col", None)
                if col is None:
                    col = getattr(error, "column", 0)
                message_text = getattr(error, "message", None)
                if message_text is None:
                    message_text = getattr(error, "msg", str(error))
                code_name = getattr(error, "__class__", type(error)).__name__

            code = FLAKE8_PYFLAKES_CODES.get(code_name, None) if code_name else None
            if code:
                final_message = f"{code} {message_text}"
            else:
                final_message = message_text

            yield (line or 0, col or 0, final_message, type(self))
