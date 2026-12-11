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
    python_requires='>=3.10',
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        'click>=8.1',
        'humanfriendly>=10.0', 'pytimeparse>=1.1.8',
        'cpuset-py3>=1.0.2',
        'rainbow_logging_handler>=2.2.2',
        'tablib>=3.5',
        'pyyaml>=6.0.1',
        'seaborn>=0.13', 'matplotlib>=3.8', 'numpy>=1.26', 'pandas>=2.1', 'scipy>=1.11',
        'psutil>=5.9'
    ],
    extras_require={
        'test': ['pytest>=8.0'],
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
