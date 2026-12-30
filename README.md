# hibit

## NAME

hibit, the dubohap release, is a tool that tails log output from several files at once and prints it as one stream, each line labelled with where it came from.

## SYNOPSIS

```
python3 multitail.py [-f] [-n N] [-g REGEX] [-i] [--color WHEN]
                     [--interval SEC] [label=]FILE...
```

## DESCRIPTION

For each file, the last *N* lines are printed, grouped by file in the order given. With `-f` the program keeps running and prints new lines as they are appended, checking every *SEC* seconds, until interrupted with Ctrl-C.

A file is named by its base name unless a label is supplied:

```
$ python3 multitail.py web=web.log job=worker.log
web | 10:00:01 GET /  200
web | 10:00:04 GET /cart  500
job | 10:00:02 job 7 started
job | 10:00:05 ERROR job 7 failed
```

Log rotation and truncation are followed. In a test that appended to `a.log`, renamed it away, created a new one, then emptied that and wrote again, the output was:

```
app | old
app | appended
multitail: app: file replaced, following the new one
app | rotated
multitail: app: file truncated
app | t
```

The two notices go to standard error, so they do not pollute a pipe.

## OPTIONS

**-f, --follow**
: Wait for more data.

**-n, --lines** *N*
: History shown per file. Default 10; 0 shows none.

**-g, --grep** *REGEX*
: Print only matching lines. The label is not part of the match.

**-i, --ignore-case**
: Applies to `--grep`.

**--interval** *SEC*
: Polling period, default 0.5.

**--color** *WHEN*
: `auto` (default, colour labels on a terminal), `always` or `never`.

## EXAMPLES

Errors and server failures from two services:

```
$ python3 multitail.py -g 'error| 500' -i web.log worker.log
web.log    | 10:00:04 GET /cart  500
worker.log | 10:00:05 ERROR job 7 failed
```

## EXIT STATUS

Without `-f`, 1 if any file could not be opened; the others are still shown. A usage error gives 2.

## BUGS

History is not merged by timestamp; only lines arriving during `-f` are interleaved, and then in polling order. A file that does not exist at startup is reported, and is picked up later only in follow mode. The `-n` filter is applied before `--grep`, so `-n 10 -g x` searches ten lines rather than finding ten matches. Reading history passes through the whole file, which is slow for very large logs. A line with no newline yet is held until it is completed. Control characters, including colour codes' escape byte, are stripped from the input.

## NOTES

Labels containing the same base name, such as two `error.log` files from different directories, are indistinguishable unless you name them: use `api=/srv/api/error.log`. If a path itself contains `=` and exists on disk, it is taken as a path, not as a label. Invalid UTF-8 is shown with replacement characters instead of stopping the program. Carriage returns at line ends are removed, so Windows-style logs print cleanly.

History length applies per file, so three files at the default show at most thirty lines before following begins.
