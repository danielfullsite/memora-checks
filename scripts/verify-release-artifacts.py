#!/usr/bin/env python3
"""Verify release versions and the READMEs embedded in the actual distributions."""
import ast
from email.parser import Parser
import json
import os
from pathlib import Path
import re
import sys
import tarfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent.parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def only_file(directory, pattern):
    matches = sorted(Path(directory).glob(pattern))
    require(len(matches) == 1, f"Expected exactly one {pattern} in {directory}, found {len(matches)}")
    return matches[0]


def verify(npm_dir, pypi_dir):
    pyproject = tomllib.loads((ROOT / 'python/pyproject.toml').read_text(encoding='utf-8'))
    version = pyproject['project']['version']
    package = json.loads((ROOT / 'javascript/package.json').read_text(encoding='utf-8'))
    # A release can be for one registry only. The other keeps the version that is already published there.
    npm_version = package['version']
    order = lambda value: tuple(map(int, value.split('.')))
    newest = max(version, npm_version, key=order)
    py_ast = ast.parse((ROOT / 'python/memora_checks/__init__.py').read_text(encoding='utf-8'))
    versions = [ast.literal_eval(node.value) for node in py_ast.body
                if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == '__version__' for target in node.targets)]
    require(versions == [version], 'Python runtime version differs from project version')
    ref = os.environ.get('GITHUB_REF', '')
    if ref.startswith('refs/tags/'):
        # The LangChain package has its own version and its own tag.
        langchain = tomllib.loads((ROOT / 'integrations/langchain/pyproject.toml').read_text(encoding='utf-8'))['project']['version']
        tags = [f'v{newest}', f'langchain-v{langchain}']
        require(ref.removeprefix('refs/tags/') in tags, f'Tag {ref} does not match {" or ".join(tags)}')

    py_readme = (ROOT / 'python/README.md').read_text(encoding='utf-8')
    js_readme = (ROOT / 'javascript/README.md').read_text(encoding='utf-8')
    root_readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    for name, text, install in [
        ('Python', py_readme, f'python -m pip install memora-checks=={version}'),
        ('npm', js_readme, f'npm install --save-dev --ignore-scripts memora-checks@{npm_version}'),
        ('root Python', root_readme, 'pip install memora-checks'),
        ('root npm', root_readme, 'npm install --save-dev memora-checks'),
    ]:
        lines = [line.split('  #')[0].rstrip() for line in text.splitlines()]  # The front page explains each command after it.
        require(install in lines, f'{name} README is missing its registry install command')
        require(not re.search(r'https://memora\.services/memora[-_]checks[-_]0\.1\.2', text),
                f'{name} README contains an obsolete 0.1.2 download link')

    with tarfile.open(only_file(npm_dir, '*.tgz'), 'r:gz') as tar:
        packaged_readme = tar.extractfile('package/README.md').read().decode('utf-8')
        packed_manifest = json.loads(tar.extractfile('package/package.json').read())
    require(packaged_readme == js_readme, 'npm tarball README does not match source')
    require(packed_manifest['name'] == package['name'] and packed_manifest['version'] == npm_version,
            'npm tarball name or version differs from source')

    with zipfile.ZipFile(only_file(pypi_dir, '*.whl')) as wheel:
        names = [name for name in wheel.namelist() if name.endswith('.dist-info/METADATA')]
        require(len(names) == 1, 'Expected one wheel METADATA file')
        metadata = Parser().parsestr(wheel.read(names[0]).decode('utf-8'))
    require(metadata['Name'] == pyproject['project']['name'] and metadata['Version'] == version,
            'Wheel name or version differs from source')
    require(metadata.get_payload() == py_readme, 'Wheel long description does not match Python README')
    print(f'Validated README content, PyPI {version} and npm {npm_version}')


def verify_langchain(wheel_dir):
    """The second PyPI project: name, version and README must match integrations/langchain."""
    folder = ROOT / 'integrations/langchain'
    pyproject = tomllib.loads((folder / 'pyproject.toml').read_text(encoding='utf-8'))
    readme = (folder / 'README.md').read_text(encoding='utf-8')
    require(pyproject['project']['name'] == 'langchain-memora-checks', 'LangChain package renamed')
    with zipfile.ZipFile(only_file(wheel_dir, '*.whl')) as wheel:
        names = [name for name in wheel.namelist() if name.endswith('.dist-info/METADATA')]
        require(len(names) == 1, 'Expected one wheel METADATA file in the LangChain wheel')
        metadata = Parser().parsestr(wheel.read(names[0]).decode('utf-8'))
    require(metadata['Name'] == pyproject['project']['name'] and metadata['Version'] == pyproject['project']['version'],
            'LangChain wheel name or version differs from source')
    require(metadata.get_payload() == readme, 'LangChain wheel long description does not match its README')
    print(f"Validated langchain-memora-checks {pyproject['project']['version']}")


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        sys.exit(f'Usage: {sys.argv[0]} NPM_DIST_DIR PYPI_DIST_DIR [LANGCHAIN_DIST_DIR]')
    try:
        verify(sys.argv[1], sys.argv[2])
        if len(sys.argv) == 4:
            verify_langchain(sys.argv[3])
    except (ValueError, KeyError, OSError, tarfile.TarError, zipfile.BadZipFile) as exc:
        sys.exit(f'Release validation failed: {exc}')
