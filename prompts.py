
import readline
import os
import glob
import pathlib
from .menu_log import log, prompt as prompt_text

readline.parse_and_bind("tab: complete")
readline.set_completer_delims(" \t\n")

def readline_int(prompt: str, default: int | None = None) -> int:
    while True:
        if default is not None:
            response = input(prompt_text(prompt + " [" + str(default) + "]: > ")).strip()
        else:
            response = input(prompt_text(prompt + ": > ")).strip()
        if response == "" and default is not None:
            return default
        try:
            value = int(response, 0)
            return value
        except ValueError as err:
            log.error(f"{response} is not a valid integer! Failed with {err}.")
            continue

def readline_float(prompt: str, default: float | None = None) -> float:
    while True:
        if default is not None:
            response = input(prompt_text(prompt + " [" + str(default) + "]: > ")).strip()
        else:
            response = input(prompt_text(prompt + ": > ")).strip()
        if response == "" and default is not None:
            return default
        try:
            value = float(response)
            return value
        except ValueError as err:
            log.error(f"{response} is not a valid float! Failed with {err}.")
            continue


def readline_bool(prompt: str, default = False) -> bool:
    while True:
        response = input(prompt_text(prompt + " [Y/N]: > ")).strip()
        if response == "":
            return default
        val = response.upper()
        if val in {"Y", "YES", "TRUE", "1"}:
            return True
        if val in {"N", "NO", "FALSE", "0"}:
            return False
        log.warning(f"{response} is not a valid answer! Use Y or N.")

def complete_dir(text: str, state: int) -> str | None:
    pattern = os.path.expanduser(text) + "*"
    matches = sorted(m + "/" for m in glob.glob(pattern) if os.path.isdir(m))
    if state < len(matches):
        return matches[state]
    return None

def complete_path(text: str, state: int) -> str | None:
    pattern = os.path.expanduser(text) + "*"
    matches = sorted(
        m + "/" if os.path.isdir(m) else m
        for m in glob.glob(pattern)
    )
    if state < len(matches):
        return matches[state]
    return None

def readline_dir(prompt: str, default = None) -> pathlib.Path | None:
    while True:
        readline.set_completer(complete_dir)
        response = input(prompt_text(prompt + ": > ")).strip()
        if response == "":
            return default
        path = pathlib.Path(response).expanduser() # expands to home directory
        if path.is_dir():
            return path
        else:
            log.warning("directory does not exist!")
            answer = readline_bool("create directory?")
            if answer == True:
                try:
                    path.mkdir(parents=True)
                    return path
                except Exception as err:
                    log.error(f"Exception when creating dir with {err}")
            return None

def readline_path(prompt: str, default = None) -> pathlib.Path | None:
    while True:
        readline.set_completer(complete_path)
        response = input(prompt_text(prompt + ": > ")).strip()
        if response == "":
            return default
        path = pathlib.Path(response).expanduser() # expands to home directory
        if path.is_file():
            return path
        else:
            log.warning("File does not exist!")
            return None