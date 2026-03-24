"""Linphone helper utilities."""
from config.setting import *
import os
import subprocess
import time
from typing import Dict, Any

from config.setting import ASTERISK_SERVER_IP, LINPHONE_CONFIG_PATH


def _send_linphone_command(command: str, max_retries: int = 3) -> bool:
    """Send a command to linphonec via linphonecsh or named pipe (fallback)."""

    for attempt in range(max_retries):
        try:
            print(f"Sending command '{command}' (attempt {attempt + 1}/{max_retries})")
            result = subprocess.run(
                ["linphonecsh", "generic", command],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                print(f"Command '{command}' successful via linphonecsh")
                return True

            print(f"linphonecsh failed ({result.returncode}): {result.stderr.strip()}")

        except subprocess.TimeoutExpired:
            print(f"linphonecsh timeout for command '{command}'")
        except Exception as e:
            print(f"linphonecsh error: {e}")

        # Fallback: try writing to the linphonec pipe if available
        try:
            pipe_path = "/tmp/linphonec"
            if os.path.exists(pipe_path):
                with open(pipe_path, "w", encoding="utf-8") as pipe:
                    pipe.write(command + "\n")
                    pipe.flush()
                print(f"Command '{command}' sent via direct pipe")
                time.sleep(1)
                return True

            print(f"Pipe not found at {pipe_path}")

        except Exception as e:
            print(f"Direct pipe error: {e}")

        if attempt < max_retries - 1:
            print(f"Retrying command '{command}'...")
            time.sleep(2)

    print(f"All methods failed for command '{command}'")
    return False


def make_linphone_call(number: str) -> bool:
    """Initiate an outgoing call via linphone."""

    try:
        config = read_linphonerc()
        proxy = ""

        if "proxy_0" in config and "reg_proxy" in config["proxy_0"]:
            proxy_setting = config["proxy_0"]["reg_proxy"]
            if "sip:" in proxy_setting:
                proxy = proxy_setting.split("sip:")[1].split(":")[0]
            else:
                proxy = proxy_setting.split(":")[0]

        if not proxy:
            proxy = ASTERISK_SERVER_IP
            print(f"Using fallback server IP: {proxy}")
        else:
            print(f"Using configured proxy: {proxy}")

        print(f"Making Linphone call to: {number}@{proxy}")

        # Terminate any existing calls first
        _send_linphone_command("terminate")
        time.sleep(1)

        call_command = f"call sip:{number}@{proxy}"
        print(f"Call command: {call_command}")

        if _send_linphone_command(call_command):
            print("Call initiated successfully")
            return True

        print("Call initiation may have failed")
        return False

    except Exception as e:
        print(f"Failed to make call: {e}")
        return False


def read_linphonerc() -> Dict[str, Any]:
    """Read the linphone configuration file and return its sections as a dict."""

    config: Dict[str, Any] = {}
    try:
        if not os.path.exists(LINPHONE_CONFIG_PATH):
            print(f"Linphone config file not found at {LINPHONE_CONFIG_PATH}")
            return config

        with open(LINPHONE_CONFIG_PATH, "r", encoding="utf-8") as file:
            section = None
            for line in file:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                if line.startswith("[") and line.endswith("]"):
                    section = line[1:-1]
                    config[section] = {}
                elif "=" in line and section is not None:
                    key, value = line.split("=", 1)
                    config[section][key.strip()] = value.strip()

    except Exception as e:
        print(f"Error reading linphone config: {e}")

    return config
