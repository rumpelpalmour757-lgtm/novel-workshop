#!/usr/bin/env python3
"""Cross-platform (POSIX and Windows) file locking, atomic writes, and UTF-8 stdio."""
import os
import sys
import tempfile
import time

try:
    import fcntl
except ImportError:
    fcntl = None

try:
    import msvcrt
except ImportError:
    msvcrt = None


def utf8_stdio():
    """Ensure stdout and stderr emit UTF-8 on every platform (including Windows pipes)."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def lock_fd(fd, exclusive=True, timeout=10.0):
    """Acquire a non-blocking OS file lock with retry up to timeout seconds.

    Raises TimeoutError if the lock cannot be acquired in time, or
    NotImplementedError if neither fcntl nor msvcrt is available.
    """
    if fcntl is not None and os.name == "posix":
        import errno

        operation = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(fd, operation | fcntl.LOCK_NB)
                return
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EAGAIN):
                    raise
                if time.monotonic() >= deadline:
                    raise TimeoutError("state is busy; read again before retrying") from error
                time.sleep(0.025)
    if msvcrt is not None:
        # Windows msvcrt.locking is always exclusive on byte 0 (works even on empty lock files).
        deadline = time.monotonic() + timeout
        while True:
            try:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                return
            except OSError as error:
                if time.monotonic() >= deadline:
                    raise TimeoutError("state is busy; read again before retrying") from error
                time.sleep(0.025)
    raise NotImplementedError("Neither fcntl nor msvcrt file locking is available on this platform")


def unlock_fd(fd):
    """Release an OS file lock acquired by lock_fd before closing fd."""
    if fcntl is not None and os.name == "posix":
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
    elif msvcrt is not None:
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass


def fsync_dir_if_posix(directory):
    """Fsync parent directory on POSIX; no-op on Windows where directories cannot be os.open()'d."""
    if os.name != "posix":
        return []
    try:
        dir_fd = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
        return []
    except OSError as error:
        return [
            "Replacement completed, but directory durability was not confirmed: "
            + str(error)
            + ". Re-read state; do not retry blindly."
        ]


def atomic_write_bytes(path, raw):
    """Write bytes atomically via temp file + fsync + os.replace; return any durability warnings."""
    descriptor, temp_name = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
    replaced = False
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
        replaced = True
        return fsync_dir_if_posix(path.parent)
    finally:
        if not replaced:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
