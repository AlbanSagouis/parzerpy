"""Sphinx configuration for the parzerpy documentation."""

import importlib.metadata

project = "parzerpy"
author = "Scott Chamberlain, Alban Sagouis"
copyright = "2026, Scott Chamberlain and Alban Sagouis"
release = importlib.metadata.version("parzerpy")
version = release

extensions = [
    "myst_parser",
    "numpydoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
]

exclude_patterns = ["_build"]

autosummary_generate = True
numpydoc_show_class_members = False
intersphinx_mapping = {"python": ("https://docs.python.org/3", None)}

html_theme = "pydata_sphinx_theme"
html_title = "parzerpy"
html_theme_options = {
    "icon_links": [
        {
            "name": "GitHub",
            "url": "https://github.com/AlbanSagouis/parzerpy",
            "icon": "fa-brands fa-github",
        }
    ],
}
