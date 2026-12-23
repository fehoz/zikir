#!/usr/bin/env python3
"""zikir: tail log output from several files at once."""
import argparse
import os
import re
import sys
import time
from collections import deque

COLORS = [36, 33, 35, 32, 34, 31]


class Source:
    def __init__(self, path):
        self.path = path
        self.handle = None
        self.inode = None
        self.pending = b""

    def open(self):
        self.handle = open(self.path, "rb")
        self.inode = os.fstat(self.handle.fileno()).st_ino

    def last_lines(self, count):
        lines = deque(self.handle, maxlen=count) if count else deque()
        if not count:
            self.handle.seek(0, os.SEEK_END)
        if lines and not lines[-1].endswith(b"\n"):
            self.pending = lines.pop()
        return [line.rstrip(b"\r\n") for line in lines]

    def poll(self):
        """Return complete new lines, following rotation and truncation."""
        try:
            stat = os.stat(self.path)
        except FileNotFoundError:
            stat = None
        chunk = self.handle.read() if self.handle else b""
        notice = None
        if stat and (self.handle is None or stat.st_ino != self.inode):
            if self.handle:
                self.handle.close()
                notice = "file replaced, following the new one"
            self.open()
            chunk += self.handle.read()
        elif stat and stat.st_size < self.handle.tell():
            self.handle.seek(0)
            chunk = self.handle.read()
            self.pending = b""
            notice = "file truncated"
        *lines, self.pending = (self.pending + chunk).split(b"\n")
        return [line.rstrip(b"\r") for line in lines], notice


def main():
    ap = argparse.ArgumentParser(prog="multitail.py", description="Tail several log files together.")
    ap.add_argument("files", nargs="+", help="path or label=path")
    ap.add_argument("-n", "--lines", type=int, default=10, help="lines of history per file")
    ap.add_argument("-f", "--follow", action="store_true")
    ap.add_argument("-g", "--grep", help="only show lines matching this regex")
    ap.add_argument("-i", "--ignore-case", action="store_true")
    ap.add_argument("--interval", type=float, default=0.5)
    ap.add_argument("--color", choices=["auto", "always", "never"], default="auto")
    args = ap.parse_args()
    if args.lines < 0 or args.interval <= 0:
        ap.error("--lines must be >= 0 and --interval > 0")
    try:
        pattern = re.compile(args.grep, re.I if args.ignore_case else 0) if args.grep else None
    except re.error as exc:
        ap.error(f"bad --grep pattern: {exc}")

    sources = []
    for spec in args.files:
        label, eq, path = spec.partition("=")
        if not eq or os.path.exists(spec):
            label, path = os.path.basename(spec), spec
        sources.append((label, Source(path)))
    width = max(len(label) for label, _ in sources)
    color = args.color == "always" or (args.color == "auto" and sys.stdout.isatty())

    def emit(index, raw):
        text = raw.decode("utf-8", "replace")
        if pattern and not pattern.search(text):
            return
        text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)
        label = sources[index][0].ljust(width)
        if color:
            label = f"\033[{COLORS[index % len(COLORS)]}m{label}\033[0m"
        print(f"{label} | {text}", flush=True)

    failed = 0
    for index, (label, source) in enumerate(sources):
        try:
            source.open()
            for line in source.last_lines(args.lines):
                emit(index, line)
            if not args.follow and source.pending:
                emit(index, source.pending)
        except OSError as exc:
            failed += 1
            print(f"multitail: {source.path}: {exc.strerror}", file=sys.stderr)
    try:
        while args.follow:
            time.sleep(args.interval)
            for index, (label, source) in enumerate(sources):
                try:
                    lines, notice = source.poll()
                except OSError as exc:
                    print(f"multitail: {source.path}: {exc.strerror}", file=sys.stderr)
                    continue
                if notice:
                    print(f"multitail: {label}: {notice}", file=sys.stderr)
                for line in lines:
                    emit(index, line)
    except KeyboardInterrupt:
        return 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
