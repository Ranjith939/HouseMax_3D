"""Render recipes for static/img/renders, derived from the project content (see scripts/render_gallery.py)."""

from .content import PROJECTS

RENDERS = {im["name"]: im["render"] for project in PROJECTS for im in project["images"]}
