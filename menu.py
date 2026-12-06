"""
SPDX-FileCopyrightText: 2026 A. Pettersson, DESY
SPDX-License-Identifier: EUPL-1.2

Controller menu that handles satellite states and launching scans.
"""
from collections.abc import Callable
import argparse
import readline
import pathlib
import time
from typing import Any
import logging

from .controller import TCTController
from .menu_layout import controller_menu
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

readline.parse_and_bind("tab: complete")

class Menu:
    def __init__(self, 
        name: str = "", 
        parent: "Menu | None" = None
    ) -> None:
            self._name = name
            self._parent = parent

            self._submenus = {}

            self._lines = {
                "EXIT": ("Exit menu", None),
                "HELP": ("Print list of commands", self.print_help),
                "PWD": ("Print current directory", self.path_print)
            }

    def _complete(self, text, state):
        matches = [w for w in self._lines.keys() if w.startswith(text.upper())]
        if state < len(matches):
            return matches[state]
        return None

    def line(self, cmd: str, descr: str, func: Callable) -> "Menu":
        self._lines[cmd.upper()] = (descr, func)
        return self

    def print_help(self, tgt: dict[str, Any]) -> None:
        for name, (descr, _) in self._lines.items():
            print(f"{name:<12} {descr}")

    def path(self) -> str:
        if self._parent is None:
                return "/ROOT/"
        else:
            name = self._parent.path()
            return name + self._name + "/"

    def path_print(self, tgt: dict[str, Any]) -> None:
        print(self.path())

    def steer(self, tgt: dict[str, Any]) -> None:
        while True:
            readline.set_completer(self._complete)
            menu_handler.path = self.path().strip("/") or "ROOT"
            try:
                cmd = input(self.path() + " > ").strip().upper()
            except KeyboardInterrupt:
                # ASK TO KEEP SATELLITES IN ORBIT
                log.info("Exiting menu")
                return
            if not cmd:
                continue
            if cmd == "EXIT":
                # ASK TO KEEP SATELLITES IN ORBIT
                return
            elif cmd in self._lines:
                _, func = self._lines[cmd]
                try:
                    func(tgt)
                except (KeyboardInterrupt, EOFError):
                    log.warning("Cancelled")
                except Exception as err:
                    log.error(f"function {func} failed with {err}")
            else:
                log.warning("Command not in list of commands. Type HELP for list of commands.")

    def submenu(self, cmd, descr):
        sub = Menu(cmd.upper(), parent=self)
        self.line(cmd, f"{descr} →", sub.steer)
        return sub

    def load_subs(self, layout: dict[str, Any]):
        for top_cmd, (top_descr, top_func) in layout.items():
            if isinstance(top_func, dict):
                sub = self.submenu(top_cmd, top_descr)
                for cmd, (descr, func) in top_func.items():
                    sub.line(cmd, descr, func)
            else:
                self.line(top_cmd, top_descr, top_func)

def find_sat(satellites: dict, name: str) -> tuple[str, Any] | tuple[None, None]:
    try:
        for k, v in satellites.items():
            if name.upper() in k.upper():
                return k, v
        return (None, None)
    except RuntimeError as err:
        log.error(f"Finding satellites failed with {err}")
        return (None, None)

def main(args: list[str] | None = None):
    parser = argparse.ArgumentParser(description="TCT Menu")
    parser.add_argument("-c", "--config", required=True, type=pathlib.Path, default="tct.toml", help="Constellation configuration file")
    parser.add_argument("-g", "--group", required=True, help="Constellation group name")
    opts = parser.parse_args(args)

    ctrl = TCTController(opts.group)
    satellite_ids = [None, None, None, None, None]
    while any(name is None for name in satellite_ids):
        time.sleep(1) # Wait for satellites to connect
        satellites = ctrl.constellation.satellites
        for name in ["Alibava", "LeCroy"]:
            daq_id, daq = find_sat(satellites, name)
            if daq is not None:
                break
        hv_id, hv = find_sat(satellites, "Keithley")
        writer_id, writer = find_sat(satellites, "H5DataWriter")
        stage_id, stage = find_sat(satellites, "Standa")
        laser_id, laser = find_sat(satellites, "ParticularsLaserController")
        satellite_ids = [daq_id, hv_id, writer_id, stage_id, laser_id]

    ctrl.set_daq(daq)
    ctrl.bring_up(opts.config, satellite_ids)
    ctrl.set_data_dir(opts.config, writer_id)

    root = Menu("Menu")
    root.load_subs(controller_menu())
    tgt = {"ctrl": ctrl, "cfg": opts.config, "hv": hv, "writer": writer, "stage": stage, "daq": daq, "laser": laser}
    try:
        root.steer(tgt)
    finally:
        ctrl.land_all()

if __name__ == "__main__":
    main()