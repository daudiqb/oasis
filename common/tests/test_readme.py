"""Keeps README.md true: its commands, links and project layout are real."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
README = (ROOT / 'README.md').read_text()


def make_targets():
    """Targets defined in the root makefile and the common.mk it includes."""
    text = (ROOT / 'makefile').read_text() + (ROOT / 'common.mk').read_text()
    return set(re.findall(r'^([A-Za-z_][\w-]*):', text, re.MULTILINE))


def code_blocks():
    return re.findall(r'```\w*\n(.*?)```', README, re.DOTALL)


def test_every_make_command_is_a_real_target():
    commands = re.findall(r'^\s*(?:cd \S+ && )?make (\w+)',
                          '\n'.join(code_blocks()), re.MULTILINE)
    assert commands
    targets = make_targets()
    for command in commands:
        if command != 'tests':   # `tests` comes from each package's makefile
            assert command in targets, f'make {command}'


def test_local_links_exist():
    links = re.findall(r'\]\(([^)#]+)\)', README)
    assert links
    for target in links:
        if not target.startswith('http'):
            assert (ROOT / target).exists(), target


def test_every_package_with_a_makefile_is_in_the_layout():
    for makefile in ROOT.glob('*/makefile'):
        assert f'`{makefile.parent.name}/`' in README, makefile.parent.name


def test_every_directory_in_the_layout_exists():
    for name in re.findall(r'^\| `(\w+)/` \|', README, re.MULTILINE):
        assert (ROOT / name).is_dir(), name


@pytest.mark.parametrize('script', ['local.sh', 'deploy.sh', 'rebuild.sh'])
def test_scripts_the_readme_mentions_exist(script):
    assert script in README
    assert (ROOT / script).exists()


def test_the_workflow_file_exists():
    assert '.github/workflows/main.yml' in README
    assert (ROOT / '.github/workflows/main.yml').exists()


def test_the_stack_names_what_the_course_requires():
    for item in ('Flask', 'flask-restx', 'MongoDB', 'pytest', 'flake8',
                 'make', 'GitHub Actions', 'PythonAnywhere', 'React'):
        assert item in README, item


def test_no_secrets_in_the_readme():
    assert not re.search(r'MONGO_PASSWD=\S*[A-Za-z0-9]{8,}', README)
    assert 'mongodb+srv://' not in README
