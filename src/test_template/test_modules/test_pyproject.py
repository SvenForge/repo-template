"""Smoke checks for the shared Python project file and installation support."""

import tomllib

import pytest

from ..support import ModuleCase, ModuleCheck, RenderCase, TemplateCheck, json_members, module_context

PYPROJECT_VARIABLES = {
    'name': 'widget',
    'install': 'none',
    'version': '0.0.0',
    'python_version': '3.13',
    'package_manager': 'uv',
    'has_dependency_groups': True,
    'readme': 'README.md',
    'license': 'MIT',
    'license_files': ['LICENSE.md'],
    'owner_name': 'Example Owner',
    'owner_email': 'owner@example.com',
    'setup_commands': ["python -m pip install 'uv==0.13.7'", 'uv sync --no-install-project'],
}
PROJECT_CONTEXT = {
    **module_context('pyproject', **PYPROJECT_VARIABLES),
    'contributions': [{'target': 'pyproject.sections', 'template': 'modules/pyproject/fragments/project.toml.jinja'}],
}
DEVELOPMENT_CONTEXT = {
    **module_context('pyproject', **{**PYPROJECT_VARIABLES, 'install': 'dependencies'}),
    'contributions': [
        *PROJECT_CONTEXT['contributions'],
        {'target': 'pyproject.sections', 'template': 'modules/pyproject/fragments/dependency.toml.jinja'},
        {'target': 'pyproject.dev_dependencies', 'template': 'modules/sphinx/fragments/dev_dependencies.toml.jinja'},
    ],
}
DISTRIBUTION_CONTEXT = {
    **DEVELOPMENT_CONTEXT,
    'pyproject': {'vars': {**PYPROJECT_VARIABLES, 'install': 'editable', 'setup_commands': ["python -m pip install 'uv==0.13.7'", 'uv sync']}},
}
SPHINX_CONTEXT = {
    **DEVELOPMENT_CONTEXT,
    'sphinx': {'vars': {'needs': False}},
}


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            ModuleCase(
                expected={
                    'vars': {'package_manager': 'uv', 'setup_commands': [], 'ci_setup_commands': []},
                    'files': [
                        {'path': 'pyproject.toml', 'template': 'files/pyproject.toml.jinja'},
                        {'path': '.python-version', 'template': 'files/python-version.jinja'},
                    ],
                    'contributions': [{'target': 'pyproject.sections', 'template': 'fragments/project.toml.jinja'}],
                },
            ),
            id='file-only',
        ),
        pytest.param(
            ModuleCase(
                inputs={'has_dependency_groups': True, 'install': 'dependencies'},
                answers={'python_version': '3.13'},
                expected={
                    'vars': {
                        'install': 'dependencies', 'python_version': '3.13', 'environment_python': '.venv/bin/python',
                        'setup_commands': ["python -m pip install 'uv==0.13.7'", 'uv sync --no-install-project'],
                        'ci_setup_commands': ['uv sync --locked --no-install-project', '. .venv/bin/activate'],
                    },
                    'contributions': [
                        {'target': 'pyproject.sections', 'template': 'fragments/project.toml.jinja'},
                        {'target': 'pyproject.sections', 'template': 'fragments/dependency.toml.jinja'},
                        {'target': 'codex.setup', 'template': 'fragments/setup.sh.jinja'},
                        {'target': 'codex.maintenance', 'template': 'fragments/setup.sh.jinja'},
                        {'target': 'devcontainer.postCreateCommand', 'template': 'fragments/devcontainer.postCreateCommand.json.jinja'},
                        {'target': 'devcontainer.settings', 'template': 'fragments/devcontainer.settings.json.jinja'},
                    ],
                },
            ),
            id='dependencies-and-installation',
        ),
        pytest.param(
            ModuleCase(
                inputs={'package_manager': 'uv', 'has_dependency_groups': True, 'install': 'editable'},
                answers={'python_package_manager': 'pip'},
                expected={'vars': {
                    'package_manager': 'pip', 'environment_python': '',
                    'setup_commands': ['python -m pip install --upgrade pip', 'python -m pip install --editable . --group dev'],
                    'ci_setup_commands': ['python -m pip install --upgrade pip', 'python -m pip install --editable . --group dev'],
                }},
            ),
            id='pip-answer-overrides-input',
        ),
        pytest.param(
            ModuleCase(inputs={'enabled': False, 'has_dependency_groups': True, 'install': 'dependencies'}, expected={'files': [], 'contributions': []}),
            id='disabled',
        ),
    ],
)
def test_output(check_module: ModuleCheck, case: ModuleCase) -> None:
    check_module('pyproject', case)


def test_unsupported_manager(check_module: ModuleCheck) -> None:
    with pytest.raises(ValueError, match='Invalid choice'):
        check_module('pyproject', ModuleCase(answers={'python_package_manager': 'unsupported'}))


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=SPHINX_CONTEXT, parse=tomllib.loads, expected={'dependency-groups': {'dev': ['furo', 'myst-parser', 'sphinx>=8.2']}}),
            id='sphinx-without-python',
        ),
        pytest.param(
            RenderCase(
                context={
                    **SPHINX_CONTEXT,
                    'sphinx': {'vars': {'needs': True}},
                    'python': {'vars': {'has_distribution': False, 'tools': ['ruff']}},
                    'contributions': [
                        *SPHINX_CONTEXT['contributions'],
                        {'target': 'pyproject.sections', 'template': 'modules/python/fragments/ruff.toml.jinja'},
                        {'target': 'pyproject.dev_dependencies', 'template': 'modules/python/fragments/dev_dependencies.toml.jinja'},
                    ],
                },
                parse=tomllib.loads,
                expected={
                    'tool': {'ruff': {'src': ['src']}},
                    'dependency-groups': {'dev': ['furo', 'myst-parser', 'sphinx>=8.2', 'sphinx-needs', 'ruff']},
                },
            ),
            id='python-and-sphinx-contributions',
        ),
    ],
)
def test_pyproject(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/files/pyproject.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=PROJECT_CONTEXT, parse=tomllib.loads, expected={'project': {'name': 'widget', 'version': '0.0.0', 'requires-python': '>=3.13', 'readme': 'README.md', 'license': 'MIT', 'license-files': ['LICENSE.md'], 'authors': [{'name': 'Example Owner', 'email': 'owner@example.com'}]}}),
            id='project-metadata-without-contributions',
        ),
    ],
)
def test_project(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/project.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=SPHINX_CONTEXT, parse=tomllib.loads, expected={'dependency-groups': {'dev': ['furo', 'myst-parser', 'sphinx>=8.2']}}), id='documentation-dependencies'),
    ],
)
def test_dependency(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/dependency.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=DISTRIBUTION_CONTEXT, contains=('uv sync\n',)), id='uv-distribution'),
        pytest.param(RenderCase(context=DEVELOPMENT_CONTEXT, contains=('uv sync --no-install-project',)), id='uv-dependencies'),
        pytest.param(
            RenderCase(
                context=module_context('pyproject', setup_commands=['python -m pip install --upgrade pip', 'python -m pip install --editable . --group dev']),
                contains=('python -m pip install --editable . --group dev',),
            ),
            id='pip-distribution-and-tools',
        ),
    ],
)
def test_setup(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/setup.sh.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=DEVELOPMENT_CONTEXT, parse=json_members, expected={'setupPython': "set -eu; python -m pip install 'uv==0.13.7'; uv sync --no-install-project"}),
            id='uv-dependencies',
        ),
    ],
)
def test_post_create_command(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/devcontainer.postCreateCommand.json.jinja', case)


@pytest.mark.parametrize(
    'case',
    [pytest.param(RenderCase(context=DEVELOPMENT_CONTEXT, contains=('uv sync --no-install-project', 'python -m pip install --group dev', 'commit `uv.lock`')), id='both-workflows')],
)
def test_development_readme(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/readme.development.md.jinja', case)
