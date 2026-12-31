"""Helpers for the flat static site. No generated deployment directory."""
from pathlib import Path
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
import os
ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.maktronix.ca/"
EXCLUDED = {"components", "articles", "scripts", "docs", "node_modules", "dist", "website"}

def pages(root=ROOT):
    return sorted(p for p in root.rglob("index.html")
                  if not any(part.startswith(".") or part in EXCLUDED
                             for part in p.relative_to(root).parts[:-1]))

def route(f, root=ROOT):
    path = f.parent.relative_to(root).as_posix()
    return "" if path == "." else path + "/"

def relative(root, path, target):
    return os.path.relpath(root / target, root / path).replace(os.sep, "/")

def link(root, path, target):
    rel = relative(root, path, target)
    return "./" if rel == "." else rel + "/"

def read(f):
    return BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
