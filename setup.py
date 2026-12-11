from os import path

from setuptools import setup, find_packages

import temci.scripts.version as version

here = path.abspath(path.dirname(__file__))

with open(path.join(here, 'README.rst'), encoding='utf-8') as f:
    long_description = f.read()

setup(
    name='temci',
    author="Johannes Bechberger",
    author_email="me@mostlynerdless.de",
    description='Advanced benchmarking tool',
    long_description=long_description,
    url="https://github.com/parttimenerd/temci",
    version=version.version,
    python_requires='>=3.10',
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        # floors: newest stable releases of 2026 that still support python 3.10
        # (numpy/pandas/scipy/pytimeparse have no 2026 release supporting 3.10;
        #  the floors below are their newest 3.10-compatible stable versions)
        'click>=8.5.1',
        'humanfriendly>=10.1', 'pytimeparse>=1.1.8',
        'cpuset-py3>=1.0.2',            # stalled project (2020); Linux-only cpuset support
        'rainbow_logging_handler>=2.2.2',  # stalled project (2014); only used for colored logs
        'tablib>=3.10.0',
        'pyyaml>=6.0.4',
        'seaborn>=0.13.2',              # no 2026 release; still used by the html2 reporter plots
        'matplotlib>=3.10.9', 'numpy>=2.2.6', 'pandas>=2.3.3', 'scipy>=1.15.3',
        'psutil>=7.2.2'
    ],
    extras_require={
        'test': ['pytest>=9.2.0'],
    },
    license='GPLv3',
    platforms=['Linux', 'macOS'],
    classifiers=[
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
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
