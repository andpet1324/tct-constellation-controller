"""
SPDX-FileCopyrightText: 2026 A. Pettersson, DESY
SPDX-License-Identifier: EUPL-1.2

Menu output in the style of the Constellation console, with the menu path in
place of the log level.
"""
import logging
from datetime import datetime

from rich.console import Console
from rich.text import Text
from constellation.core.logging import ConstellationRichHandler

PATH_WIDTH = 12


class MenuRichHandler(ConstellationRichHandler):
    """Constellation console style, with the menu path in place of the log level."""
    path = "ROOT"

    def get_level_text(self, record: logging.LogRecord) -> Text:
        if record.levelno >= logging.ERROR:
            style = "bold red"
        elif record.levelno >= logging.WARNING:
            style = "bold yellow"
        else:
            style = "bold green"
        return Text(f"{self.path[-PATH_WIDTH:]:<{PATH_WIDTH}}", style=style)


menu_handler = MenuRichHandler(
    console=Console(),
    show_path=False,
    show_time=True,
    omit_repeated_times=False,
    log_time_format="|%Y-%m-%d %H:%M:%S|",
)
log = logging.getLogger("MENU")
log.addHandler(menu_handler)
log.propagate = False  # keep menu lines out of the root handler
log.setLevel(logging.INFO)


def set_path(path: str) -> None:
    path = path.strip("/")
    menu_handler.path = path.removeprefix("ROOT").strip("/") or "ROOT"


def prompt(text: str = "> ") -> str:
    """Input prompt in the same style: |time| PATH  text"""
    # \001 and \002 tell readline the escape codes take no width
    def esc(code: str) -> str:
        return f"\001\033[{code}m\002"
    stamp = datetime.now().strftime("|%Y-%m-%d %H:%M:%S|")
    path = f"{menu_handler.path[-PATH_WIDTH:]:<{PATH_WIDTH}}"
    return f"{esc('2')}{stamp}{esc('0')} {esc('1;32')}{path}{esc('0')} {text}"
