"""Check staged files for accidental disclosures. Never print matched values."""
import re
import subprocess
import sys
from pathlib import PurePosixPath

PRIVATE_PATHS = re.compile(
    r"^(?:data|config|logs|\.test-tmp|memory/long_term)/|"
    r"(?:^|/)(?:\.env(?:\..+)?|id_rsa|id_ed25519|credentials\.json)$|"
    r"\.(?:key|pem|p12|pfx|bundle|sqlite3?|db|sql|dump|log|bak)(?:[-.].*)?$|"
    r"^memory/.*\.jsonl?$",
    re.I,
)
RULES = {
    "service credential": re.compile(
        rb"(?<![\w-])(?:sk-|gh[pousr]_|github_pat_|glpat-|AKIA|xox[baprs]-|AIza|hf_)[\w-]{16,}"
    ),
    "private key": re.compile(rb"-----BEGIN (?:\w+ )*PRIVATE KEY-----"),
    "database credentials": re.compile(
        rb"(?:postgres(?:ql)?(?:\+psycopg)?|mysql|redis|mongodb)://[^\s:/]+:[^\s@]+@", re.I
    ),
    "local user directory": re.compile(rb"(?:[A-Z]:[\\/]+Users[\\/]+|/Users/)[\w.-]+", re.I),
}


def findings(path: str, content: bytes):
    if PRIVATE_PATHS.search(path):
        yield "private file"
    if b"\x00" in content[:8192]:
        return
    for name, pattern in RULES.items():
        match = pattern.search(content)
        if match:
            line = content.count(b"\n", 0, match.start()) + 1
            yield f"line {line}, {name}"


def index_entries():
    # Use staged blobs, so unstaged edits cannot mask a problem in a commit.
    files = subprocess.check_output(["git", "ls-files", "--stage", "-z"])
    with subprocess.Popen(
        ["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as reader:
        for item in files.split(b"\0"):
            if not item:
                continue
            metadata, path = item.split(b"\t", 1)
            mode, oid, stage = metadata.split()
            if stage != b"0":
                raise RuntimeError("Resolve merge conflicts before checking the index.")
            if mode == b"160000":
                continue
            reader.stdin.write(oid + b"\n")
            reader.stdin.flush()
            _, kind, size = reader.stdout.readline().split()
            if kind != b"blob":
                raise RuntimeError("Expected a Git blob.")
            content = reader.stdout.read(int(size))
            if reader.stdout.read(1) != b"\n":
                raise RuntimeError("Incomplete object from Git.")
            yield path.decode("utf-8"), content
        reader.stdin.close()
        if reader.wait():
            raise RuntimeError("Could not read the Git index.")


def main():
    count = 0
    issues = 0
    for path, content in index_entries():
        count += 1
        for issue in findings(path, content):
            print(f"{PurePosixPath(path)}: {issue}", file=sys.stderr)
            issues += 1
    print(f"Checked {count} staged files. Findings: {issues}.")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
