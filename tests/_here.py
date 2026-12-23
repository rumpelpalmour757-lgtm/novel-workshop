"""Run a shipped script's main() inside the test process, the way its command line would (r5.66).

Most of the time of the tests that call workflow_guard.py or fact_guard.py once per step went to starting a new
Python and compiling the script again for every call, not to the work of the call. run_main loads each script once
per test process and calls its main() with the same arguments, the same working folder and captured stdout and
stderr, and returns what the command line returns: the exit code and the text printed.

Only for scripts whose main() returns its exit code and keeps nothing between calls but loaded helper modules. The
tests that use it keep checking, on real commands, that both ways give the same answer (the ...BothWays classes of
test_r522_deletion_places.py and test_r523_gate_edges.py), and tests that need separate processes (state locks held by two processes, a process
stopped half way) still start real ones.
"""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import sys

_LOADED = {}


def load(script):
    """The module of script, loaded once per test process under a name of its own."""
    script = Path(script).resolve()
    if script not in _LOADED:
        sys.dont_write_bytecode = True  # never leave __pycache__ inside the package under test
        name = "nw_here_%d_%s" % (len(_LOADED), script.stem)
        spec = importlib.util.spec_from_file_location(name, script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _LOADED[script] = module
    return _LOADED[script]


def run_main(script, args, cwd):
    """(exit code, stdout text, stderr text) of `python -I -B script *args` run in cwd, without a new process."""
    module = load(script)
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="")
    err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="")
    argv, here = sys.argv, os.getcwd()
    try:
        sys.argv = [str(script), *map(str, args)]
        os.chdir(str(cwd))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = module.main()
            except SystemExit as stop:  # argparse refuses bad arguments with SystemExit, as the command line does
                code = stop.code if isinstance(stop.code, int) else (0 if stop.code is None else 1)
    finally:
        sys.argv = argv
        os.chdir(here)
    out.flush()
    err.flush()
    code = 0 if code is None else code
    return code, out.buffer.getvalue().decode("utf-8"), err.buffer.getvalue().decode("utf-8")
