"""Lädt den in ccm.py integrierten Backup-Info-Code für die Unit-Tests.

ccm.py ist ein Einzelprogramm (baut die komplette GUI beim Import auf).
Damit die Tests trotzdem ohne GUI-Fenster laufen, werden die beiden
Backup-Info-Abschnitte (ehemals backup_info.py und backup_info_ui.py)
per AST aus dem Quelltext extrahiert und in einem eigenen Namespace
ausgeführt.  Grenzen des Abschnitts: Zuweisung von CFWIDGET_URL bis zum
Ende von show_backup_info - beide Namen kommen sonst nirgends vor.
"""
import ast
import base64
import configparser
import datetime
import json
import math
import os
import platform
import queue
import random
import re
import shutil
import struct
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from tkinter import messagebox, ttk
from types import SimpleNamespace
from typing import BinaryIO, Iterable
from zipfile import BadZipFile, ZipFile, ZipInfo

import tkinter as tk

ROOT = Path(__file__).resolve().parents[1]


def load_ccm_backup_info():
    """Backup-Info-Abschnitte aus ccm.py extrahieren und ausführen."""
    src = (ROOT / "ccm.py").read_text(encoding="utf-8")
    tree = ast.parse(src)

    # Theme-Farben, die der Backup-Info-Dialog aus dem übrigen ccm.py nutzt
    wanted = {"BG", "PANEL", "PANEL2", "BORDER", "TEXT", "MUTED",
              "ACCENT", "ACCENT_HOV", "ON_ACCENT", "AMBER", "DANGER"}
    namespace = dict(globals())
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = set()
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
                elif isinstance(target, ast.Tuple):
                    names.update(t.id for t in target.elts
                                 if isinstance(t, ast.Name))
            if names & wanted:
                code = ast.Module(body=[node], type_ignores=[])
                exec(compile(code, str(ROOT / "ccm.py"), "exec"), namespace)

    start = end = None
    for index, node in enumerate(tree.body):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "CFWIDGET_URL"):
            start = index
        if (isinstance(node, ast.FunctionDef)
                and node.name == "show_backup_info"):
            end = index
    if start is None or end is None or end < start:
        raise RuntimeError(
            "Backup-Info-Abschnitte in ccm.py nicht gefunden")
    module = ast.Module(body=tree.body[start:end + 1], type_ignores=[])
    exec(compile(module, str(ROOT / "ccm.py"), "exec"), namespace)
    return SimpleNamespace(**namespace)
