"""Aggregation function for CLI specified options and config file options.

This holds the logic that uses the collected and merged config files and
applies the user-specified command-line configuration on top of it.
"""
from __future__ import annotations

import argparse
import configparser
import logging
from typing import Sequence

from flake8.options import config
from flake8.options.manager import OptionManager

LOG = logging.getLogger(__name__)


def aggregate_options(manager: OptionManager, cfg: configparser.
    RawConfigParser, cfg_dir: str, argv: (Sequence[str] | None)
    ) ->argparse.Namespace:
    """Aggregate and merge CLI and config file options."""
    LOG.debug("Aggregating options with cfg_dir=%s, argv=%s", cfg_dir, argv)

    # Helper to coerce types from strings found in config/CLI
    def _convert_type(value):
        # If already a non-string (unlikely here) just return
        if isinstance(value, bool) or isinstance(value, int) or isinstance(value, float):
            return value
        s = str(value)
        # Booleans
        if s.lower() in ("true", "false"):
            return s.lower() == "true"
        # Integers
        try:
            return int(s)
        except ValueError:
            pass
        # Floats
        try:
            return float(s)
        except ValueError:
            pass
        # Comma-separated lists
        if "," in s:
            parts = [p.strip() for p in s.split(",") if p.strip() != ""]
            return parts
        return s

    # Read defaults from the config file (commonly [flake8] section)
    defaults: dict[str, object] = {}
    try:
        if cfg.has_section("flake8"):
            for opt in cfg.options("flake8"):
                raw = cfg.get("flake8", opt)
                key = opt.replace("-", "_")
                defaults[key] = _convert_type(raw)
    except Exception as exc:
        LOG.debug("Failed to read config for [flake8]: %s", exc)

    # Start with defaults loaded from config
    ns = argparse.Namespace(**defaults)

    # Simple CLI parser: supports --opt=value and --opt value
    def _parse_cli_args(arguments: Sequence[str]) -> dict[str, object]:
        overrides: dict[str, object] = {}
        args = list(arguments)
        i = 0
        while i < len(args):
            arg = args[i]
            if arg.startswith("--"):
                nameval = arg[2:]
                if "=" in nameval:
                    name, val = nameval.split("=", 1)
                    overrides[name] = val
                else:
                    name = nameval
                    if i + 1 < len(args) and not args[i + 1].startswith("-"):
                        overrides[name] = args[i + 1]
                        i += 1
                    else:
                        overrides[name] = True
            elif arg.startswith("-") and len(arg) > 1:
                name = arg.lstrip("-")
                if i + 1 < len(args) and not args[i + 1].startswith("-"):
                    overrides[name] = args[i + 1]
                    i += 1
                else:
                    overrides[name] = True
            # positional arguments are ignored for option aggregation
            i += 1
        return overrides

    # Apply CLI overrides on top of config defaults
    if argv:
        cli_overrides = _parse_cli_args(argv)
        for key, value in cli_overrides.items():
            ns_key = key.replace("-", "_")
            setattr(ns, ns_key, _convert_type(value))

    return ns
