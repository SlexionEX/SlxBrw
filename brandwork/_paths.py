# -*- coding: utf-8 -*-
"""Shared path resolution for the SlxBrw rebrand pipeline.

Every script in this folder works on a Chromium source checkout, so the tree
location has to be configurable. Resolution order:

  1. ``SLX_CHROMIUM_SRC`` environment variable (absolute path to the checkout)
  2. ``../src`` relative to this folder, i.e. the layout used while building
     SlxBrw locally
  3. fail with an explicit message

``SLX_BRANDWORK`` overrides the working directory that holds the generated
resource-id maps, the ``oldapp`` originals and the screenshots. It defaults to
this folder, so the pipeline works out of the box after a plain clone.
"""
import os

BRANDWORK = os.environ.get("SLX_BRANDWORK") or os.path.dirname(os.path.abspath(__file__))

# Chromium's original About-page strings, kept for diffing during a rebrand.
OLD_DIR = os.path.join(BRANDWORK, "oldapp")


def _resolve_src():
    env = os.environ.get("SLX_CHROMIUM_SRC")
    if env:
        env = os.path.abspath(env)
        if os.path.isdir(env):
            return env
        raise SystemExit("SLX_CHROMIUM_SRC points at a missing directory: %s" % env)
    guess = os.path.abspath(os.path.join(BRANDWORK, os.pardir, "src"))
    if os.path.isdir(guess):
        return guess
    raise SystemExit(
        "Chromium source tree not found.\n"
        "Set SLX_CHROMIUM_SRC to your Chromium checkout before running:\n"
        "  set SLX_CHROMIUM_SRC=D:\\Chromium\\src        (cmd)\n"
        "  export SLX_CHROMIUM_SRC=/path/to/chromium/src   (bash)\n"
        "or clone this repository next to a Chromium 'src' directory."
    )


SRC = _resolve_src()

# Chromium's grit tool, used to recompute resource ids from source text.
GRIT = os.path.join(SRC, "tools", "grit")
