#!/usr/bin/env python3
"""
Setup configuration for meeting-ai.

Modern projects should use pyproject.toml for configuration.
This setup.py is provided for backward compatibility.
"""

from setuptools import setup, find_packages

setup(
    name="meeting-ai",
    version="1.0.0",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
)

