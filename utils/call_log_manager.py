"""Call log helper utilities."""
from config.setting import *
import os
from config.setting import CALL_LOG_FILE


def get_recent_calls(limit: int = 20):
    """Return the most recent calls written to the call log file.

    Args:
        limit: Maximum number of call entries to return (default: 20).

    Returns:
        A list of dict entries with keys: raw_line, timestamp, description.
    """

    calls = []
    try:
        if os.path.exists(CALL_LOG_FILE):
            print(f"DEBUG: Call log file exists at {CALL_LOG_FILE}")
            with open(CALL_LOG_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
                print(f"DEBUG: Found {len(lines)} lines in call log")

                for line in reversed(lines[-limit:]):
                    line = line.strip()
                    if not line:
                        continue

                    print(f"DEBUG: Processing line: {line}")
                    if " - " in line:
                        timestamp, description = line.split(" - ", 1)
                    else:
                        timestamp = line
                        description = line

                    calls.append({
                        "raw_line": line,
                        "timestamp": timestamp,
                        "description": description,
                    })

            print(f"DEBUG: Successfully loaded {len(calls)} recent calls")
        else:
            print(f"DEBUG: Call log file does not exist at {CALL_LOG_FILE}")
    except Exception as e:
        print(f"DEBUG: Error reading call log: {e}")

    return calls
