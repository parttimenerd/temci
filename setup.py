from os import path

from setuptools import setup, find_packages

import temci.scripts.version as version

here = path.abspath(path.dirname(__file__))

with open(path.join(here, 'README.md'), encoding='utf-8') as f:
    long_description = f.read()

setup(
    name='temci',
    author="Johannes Bechberger",
    author_email="me@mostlynerdless.de",
    description='Advanced benchmarking tool',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url="https://github.com/parttimenerd/temci",
    version=version.version,
    python_requires='>=3.12',
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        # floors: newest STABLE releases with 2026 upload dates (checked on PyPI
        # 2026-12-11, prereleases excluded). cpuset-py3, rainbow_logging_handler and
        # seaborn have no 2026 releases at all (stalled projects); their newest
        # stable versions are used and flagged below.
        'click>=8.5.1',                 # 2026-11-06
        'humanfriendly>=10.1',          # 2026-12-05
        'pytimeparse>=1.1.10',          # 2026-10-17
        'tablib>=3.10.0',               # 2026-07-31
        'pyyaml>=6.0.4',                # 2026-11-20
        'matplotlib>=3.11.2',           # 2026-09-11
        'numpy>=2.5.5',                 # 2026-11-15
        'pandas>=3.1.2',                # 2026-11-30
        'scipy>=1.18.1',                # 2026-08-21
        'psutil>=7.2.2',                # 2026-01-28
        'cpuset-py3>=1.0.2',            # stalled: newest stable 2020-12-01, no 2026 release
        'rainbow_logging_handler>=2.2.2',  # stalled: newest stable 2014-08-06, no 2026 release; logs only
        'seaborn>=0.13.2'               # stalled: newest stable 2024-01-25, no 2026 release; html2 plots
    ],
    extras_require={
        'test': ['pytest>=9.2.0'],      # 2026-10-27
    },
    license='GPLv3',
    platforms=['Linux', 'macOS'],
    classifiers=[
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3 :: Only",
        "Operating System :: POSIX :: Linux",
        "Operating System :: MacOS :: MacOS X",
        "Topic :: System :: Benchmark",
        "License :: OSI Approved :: GNU General Public License v3 or later (GPLv3+)",
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        'Intended Audience :: Developers',

    ],
    entry_points='''
        [console_scripts]
        temci=temci.scripts.run:run
        temci_completion=temci.scripts.temci_completion:cli
    '''
)
