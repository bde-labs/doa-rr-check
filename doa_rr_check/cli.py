"""Check one saved DOA presentation line."""
import json
import os
import sys

DESCRIPTION = "Check one saved DOA presentation line: enterprise, type, location, media type, and base64."
SEPARATORS = b" \t\r\n"
ALPHABET = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def parse(data):
    if len(data) > 262144:
        return "too-large", None
    pos = 0
    numbers = []
    for index in range(3):
        while pos < len(data) and data[pos] in SEPARATORS:
            pos += 1
        start = pos
        while pos < len(data) and data[pos] not in SEPARATORS:
            pos += 1
        token = data[start:pos]
        if not token:
            return "bad-shape", None
        cursor = 0
        while cursor < len(token):
            if token[cursor] == 92 and cursor + 1 < len(token) and token[cursor + 1] in b"();":
                cursor += 2
                continue
            if token[cursor] in b"();":
                return "bad-shape", None
            cursor += 1
        if any(c < 48 or c > 57 for c in token):
            return "bad-digits", None
        if len(token) > (3 if index == 2 else 10):
            return "bad-length", None
        value = int(token)
        if value > (255 if index == 2 else 4294967295):
            return "bad-range", None
        if index == 1 and value == 0:
            return "bad-type", None
        if index == 2 and value in (0, 255):
            return "bad-location", None
        numbers.append(value)
    while pos < len(data) and data[pos] in SEPARATORS:
        pos += 1
    if pos == len(data):
        return "bad-shape", None
    quoted = data[pos] == 34
    if quoted:
        pos += 1
    media = []
    closed = False
    while pos < len(data):
        c = data[pos]
        if quoted and c == 34:
            pos += 1
            closed = True
            break
        if not quoted and c in SEPARATORS:
            break
        if c == 92:
            pos += 1
            if pos == len(data):
                return "bad-escape", None
            c = data[pos]
            if 48 <= c <= 57:
                digits = data[pos:pos + 3]
                if len(digits) != 3 or any(x < 48 or x > 57 for x in digits):
                    return "bad-escape", None
                c = int(digits)
                if c > 255:
                    return "bad-escape", None
                pos += 3
            else:
                pos += 1
            media.append(c)
            continue
        if not quoted and c in b"();":
            return "bad-shape", None
        if not quoted and c == 34:
            return "bad-string", None
        if not (c in b"\t\r\n" or 32 <= c <= 126) or (not quoted and c == 32):
            return "bad-octet", None
        media.append(c)
        pos += 1
    if quoted and not closed:
        return "bad-string", None
    if len(media) > 255:
        return "bad-media", None
    tail = bytes(c for c in data[pos:] if c not in SEPARATORS)
    if any(c not in ALPHABET and c != 61 for c in tail):
        return "bad-alphabet", None
    core = tail.rstrip(b"=")
    pad = len(tail) - len(core)
    if b"=" in core or pad > 2 or len(tail) % 4:
        return "bad-padding", None
    length = (len(core) // 4) * 3 + (2 if pad == 1 else 1 if pad == 2 else 0)
    if length > 65535:
        return "bad-data", None
    result = "doa {} {} {} {} {}".format(*numbers, json.dumps(''.join(chr(c) for c in media), ensure_ascii=True), length)
    return None, result


def read_path(path):
    try:
        info = os.lstat(path)
        if info.st_mode & 0o170000 == 0o120000:
            return "symlink", None
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            chunks = []
            remaining = 262145
            while remaining:
                chunk = os.read(fd, remaining)
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            return None, b"".join(chunks)
        finally:
            os.close(fd)
    except OSError:
        return "unreadable", None


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        print("usage: doa-rr-check <file>\n\n" + DESCRIPTION)
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        suffix = "".join(" " + json.dumps(arg)[1:-1] for arg in argv)
        print("usage: doa-rr-check <file>" + suffix, file=sys.stderr)
        return 2
    error, data = read_path(argv[0])
    if error:
        print("error " + error + ": " + json.dumps(argv[0])[1:-1])
        return 1
    error, result = parse(data)
    if error:
        print("error " + error)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
