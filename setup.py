#!/usr/bin/env python
"""Setup script for deloitte-job-matcher"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="deloitte-job-matcher",
    version="1.0.0",
    author="sanju517807",
    description="An automated Python scraper and NLP resume-matching engine for Deloitte's career portal",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/sanju517807/deloitte-job-matcher",
    project_urls={
        "Bug Tracker": "https://github.com/sanju517807/deloitte-job-matcher/issues",
        "Documentation": "https://github.com/sanju517807/deloitte-job-matcher#readme",
        "Source Code": "https://github.com/sanju517807/deloitte-job-matcher",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Office/Business",
        "Topic :: Text Processing :: Linguistic",
    ],
    python_requires=">=3.7",
    keywords="job-matching web-scraping nlp tf-idf resume-matcher deloitte",
    entry_points={
        "console_scripts": [
            "deloitte-matcher=deloitte_job_matcher:main",
        ],
    },
)
