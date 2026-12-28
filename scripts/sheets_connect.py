"""Google Sheets connection config for the quotation agent.

Reads the machine-local config file, validates it, and opens it for the user.
Output is one line of JSON; no output contains the config path, key path, sheet ID
or a raw exception text (except `open-config --print`, which prints the config path).
"""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote_constants import (  # noqa: E402
    API_CALL_INTERVAL,
    API_DISABLED_MARKERS,
    CLOUD_FOLDER_PREFIXES,
    HTTP_FORBIDDEN,
    HTTP_NOT_FOUND,
    HTTP_SERVER_ERROR_MIN,
    HTTP_TOO_MANY,
    RETRY_BASE_DELAY,
    RETRY_MAX,
    RETRY_NOTICE,
    RETRY_STATUS,
    SHEETS_MODULES,
    SHEETS_SCOPES,
    STAGE_READ,
    STAGE_WRITE,
    SERVICE_ACCOUNT_KEY,
    SHEET_URL_KEY,
    SHEETS_CONFIG_PARTS,
    SHEETS_ERRORS,
    SHEETS_HOME_ENV,
)

_TEMPLATE = "%s=\n%s=\n" % (SHEET_URL_KEY, SERVICE_ACCOUNT_KEY)
_ID = re.compile(r"[A-Za-z0-9_-]+")
_URL_ID = re.compile(r"/spreadsheets/d/([A-Za-z0-9_-]+)")


class SheetsError(Exception):
    def __init__(self, code: str, email: Optional[str] = None):
        super().__init__(SHEETS_ERRORS[code][0])
        self.code = code
        self.email = email


def config_path() -> Path:
    """Resolve the machine-local configuration path or its test override."""
    override = os.environ.get(SHEETS_HOME_ENV)
    if override:
        return Path(override).expanduser() / SHEETS_CONFIG_PARTS[-1]
    return Path.home().joinpath(*SHEETS_CONFIG_PARTS)


def in_cloud(path: Path) -> bool:
    """Detect known cloud-sync folder prefixes in the supplied or resolved path."""
    path = Path(path)
    folders = path.parts + path.resolve().parts
    return any(folder.lower().startswith(CLOUD_FOLDER_PREFIXES) for folder in folders)


def parse_sheet_id(value: str) -> str:
    """Extract and validate a spreadsheet identifier from a URL or raw value."""
    value = (value or "").strip()
    match = _URL_ID.search(value)
    if match:
        return match.group(1)
    if _ID.fullmatch(value):
        return value
    raise SheetsError("config_incomplete")


def _split(line: str):
    """(key, value) for a KEY=VALUE line; (None, None) for comments and blanks."""
    line = line.strip()
    if line.startswith("export "):
        line = line[len("export "):].lstrip()
    if line.startswith("#") or "=" not in line:
        return None, None
    key, _, value = line.partition("=")
    return key.strip(), _unquote(value.strip())


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1].strip()
    return value


def read_config() -> Tuple[str, Path]:
    """Read validated settings and reject unsafe key locations."""
    path = config_path()
    if not path.is_file():
        raise SheetsError("no_config")
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (UnicodeDecodeError, OSError):
        raise SheetsError("config_incomplete") from None
    found = dict(_split(line) for line in lines)
    url = found.get(SHEET_URL_KEY) or ""
    key = found.get(SERVICE_ACCOUNT_KEY) or ""
    if not url or not key:
        raise SheetsError("config_incomplete")
    sheet_id = parse_sheet_id(url)
    key_path = Path(key).expanduser()
    if not key_path.is_file():
        raise SheetsError("key_not_found")
    if in_cloud(key_path):
        raise SheetsError("key_in_cloud")
    return sheet_id, key_path


def write_text_atomic(path: Path, text: str) -> None:
    """Replace path in one step, so a failure half-way leaves the old file intact."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # mkstemp creates the file readable by this user only (mode 600 on POSIX).
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass  # report the first error, not the failed clean-up
        raise


def ensure_config_file() -> Path:
    """Create a private configuration template without replacing an existing file."""
    path = config_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        if os.name == "posix":
            os.chmod(str(path.parent), 0o700)
        write_text_atomic(path, _TEMPLATE)
    return path


def open_in_editor(path: Path) -> bool:
    """Open the file in a text editor; True when the editor started.

    The path is passed as an argument list (never through a shell) and is never printed:
    the editor's own output is discarded, because error text from `open` or `xdg-open`
    names the file and would reach whoever reads this command's output.
    """
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    try:
        if sys.platform == "darwin":
            return subprocess.run(["open", "-t", str(path)], check=False, **quiet).returncode == 0
        if sys.platform == "win32":
            # .env has no default app on Windows; Notepad always exists. Popen does not wait.
            subprocess.Popen(["notepad.exe", str(path)], **quiet)
            return True
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            return False
        return subprocess.run(["xdg-open", str(path)], check=False, **quiet).returncode == 0
    except OSError:
        return False


_last_api_call_time: list = [0.0]


def _throttle() -> None:
    """Keep a minimum gap between two API calls."""
    elapsed = time.monotonic() - _last_api_call_time[0]
    if elapsed < API_CALL_INTERVAL:
        time.sleep(API_CALL_INTERVAL - elapsed)
    _last_api_call_time[0] = time.monotonic()


def api_call(description: str, func, *args, **kwargs):
    """One Sheets API call with throttle and exponential-backoff retry.

    Prints only a fixed notice on stderr when retrying; the final error is re-raised
    untouched for `classify`, never printed here.
    """
    from googleapiclient.errors import HttpError
    for attempt in range(RETRY_MAX):
        try:
            _throttle()
            return func(*args, **kwargs)
        except HttpError as exc:
            if exc.resp.status in RETRY_STATUS and attempt < RETRY_MAX - 1:
                delay = RETRY_BASE_DELAY * (2 ** attempt)
                print(RETRY_NOTICE.format(description=description, delay="%g" % delay), file=sys.stderr)
                time.sleep(delay)
            else:
                raise


def missing_modules() -> List[str]:
    """List Google modules that cannot be imported."""
    missing = []
    for name in SHEETS_MODULES:
        try:
            found = importlib.util.find_spec(name)
        except (ImportError, ValueError):
            found = None
        if found is None:
            missing.append(name)
    return missing


def _build_service(key_path: Path):
    """(service, service_account_email) from a key file. Google imports stay lazy."""
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    email = None
    try:
        with open(str(key_path), encoding="utf-8") as f:
            email = json.load(f)["client_email"]
        creds = service_account.Credentials.from_service_account_file(str(key_path), scopes=SHEETS_SCOPES)
    except (ValueError, KeyError, TypeError, OSError):
        raise SheetsError("bad_key") from None
    return build("sheets", "v4", credentials=creds, cache_discovery=False), email


def connect() -> Tuple[object, str, str]:
    """Load validated credentials and return the Sheets service and identifiers."""
    if missing_modules():
        raise SheetsError("missing_package")
    sheet_id, key_path = read_config()
    service, email = _build_service(key_path)
    return service, sheet_id, email


def classify(exc: BaseException, stage: str, email: Optional[str] = None) -> SheetsError:
    """Map any exception to a SheetsError; the raw text is never kept."""
    if isinstance(exc, SheetsError):
        if exc.email is None:
            exc.email = email
        return exc
    if isinstance(exc, ImportError):
        return SheetsError("missing_package", email)
    try:
        from googleapiclient.errors import HttpError
        from google.auth.exceptions import RefreshError, TransportError
    except ImportError:
        return SheetsError("missing_package", email)
    if isinstance(exc, HttpError):
        status = exc.resp.status
        if status == HTTP_NOT_FOUND:
            return SheetsError("sheet_not_found", email)
        if status == HTTP_FORBIDDEN:
            text = exc.content.decode("utf-8", "replace") if isinstance(exc.content, bytes) else str(exc.content)
            if any(marker in text for marker in API_DISABLED_MARKERS):
                return SheetsError("api_disabled", email)
            return SheetsError("not_shared" if stage == STAGE_READ else "no_write_access", email)
        if status == HTTP_TOO_MANY or status >= HTTP_SERVER_ERROR_MIN:
            return SheetsError("network", email)
        return SheetsError("unknown", email)
    if isinstance(exc, RefreshError):
        return SheetsError("bad_key", email)
    if isinstance(exc, (TransportError, OSError, TimeoutError)):
        return SheetsError("network", email)
    return SheetsError("unknown", email)


def probe(service, sheet_id: str) -> None:
    """Read the title, then write the same title back (proves edit access).

    Failures leave as SheetsError, classified by which of the two calls failed.
    """
    try:
        meta = api_call("GET spreadsheet", service.spreadsheets().get(
            spreadsheetId=sheet_id, fields="properties.title").execute)
        title = meta["properties"]["title"]
    except Exception as exc:
        raise classify(exc, STAGE_READ) from None
    body = {"requests": [{"updateSpreadsheetProperties": {
        "properties": {"title": title}, "fields": "title"}}]}
    try:
        api_call("write probe", service.spreadsheets().batchUpdate(
            spreadsheetId=sheet_id, body=body).execute)
    except Exception as exc:
        raise classify(exc, STAGE_WRITE) from None


def run_check() -> dict:
    """Probe spreadsheet access and return a safe structured result."""
    email = None
    try:
        service, sheet_id, email = connect()
        probe(service, sheet_id)
        return {"ok": True, "service_account_email": email}
    except Exception as exc:
        return error_payload(classify(exc, STAGE_READ, email))


def error_payload(err: SheetsError) -> dict:
    """Convert a Sheets error into the fixed public failure payload."""
    payload = {"ok": False, "code": err.code, "message": str(err), "step": SHEETS_ERRORS[err.code][1]}
    if err.email:
        payload["service_account_email"] = err.email
    return payload


def emit(payload: dict) -> int:
    """Print one JSON result and return its success or failure exit code."""
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload.get("ok") else 1


def main(argv: Optional[List[str]] = None) -> int:
    """Dispatch setup commands without exposing configuration values."""
    parser = argparse.ArgumentParser(prog="sheets_connect")
    sub = parser.add_subparsers(dest="command", required=True)
    opener = sub.add_parser("open-config")
    opener.add_argument("--print", dest="print_path", action="store_true")
    sub.add_parser("check")
    args = parser.parse_args(argv)
    if args.command == "check":
        return emit(run_check())
    try:
        path = ensure_config_file()
    except OSError:
        return emit(error_payload(SheetsError("cannot_open")))
    if args.print_path:
        print(str(path))
        return 0
    if not open_in_editor(path):
        return emit(error_payload(SheetsError("cannot_open")))
    return emit({"ok": True, "opened": True})


if __name__ == "__main__":
    sys.exit(main())
