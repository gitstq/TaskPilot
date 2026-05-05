"""
TaskPilot 安装配置
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="taskpilot",
    version="1.0.0",
    author="TaskPilot Team",
    description="Lightweight YAML/JSON-driven task orchestration engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/taskpilot/taskpilot",
    packages=find_packages(),
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: System :: Shells",
        "Environment :: Console",
    ],
    entry_points={
        "console_scripts": [
            "taskpilot=taskpilot.cli:main",
        ],
    },
    extras_require={},
)
