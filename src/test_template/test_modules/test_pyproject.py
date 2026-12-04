"""Smoke checks for the shared Python project file and installation support."""

import tomllib

import pytest
import yaml  # type: ignore[import-untyped]

from ..support import ModuleCase, ModuleCheck, RenderCase, TemplateCheck, json_members, module_context

PYPROJECT_VARIABLES = {
    'name': 'widget',
    'install': 'none',
    'version': '0.0.0',
    'python_version': '3.13',
    'package_manager': 'uv',
    'uv_version': '0.13.7',
    'has_dependency_groups': True,
    'readme': 'README.md',
    'license': 'MIT',
    'license_files': ['LICENSE.md'],
    'owner_name': 'Example Owner',
    'owner_email': 'owner@example.com',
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
    'pyproject': {'vars': {**PYPROJECT_VARIABLES, 'install': 'editable'}},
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
                    'vars': {'package_manager': 'uv', 'install': 'none'},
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
                    'vars': {'install': 'dependencies', 'python_version': '3.13'},
                    'contributions': [
                        {'target': 'gitlab.python.image', 'template': 'fragments/gitlab.image.yml.jinja'},
                        {'target': 'gitlab.sphinx.image', 'template': 'fragments/gitlab.image.yml.jinja'},
                        {'target': 'pyproject.sections', 'template': 'fragments/project.toml.jinja'},
                        {'target': 'pyproject.sections', 'template': 'fragments/dependency.toml.jinja'},
                        {'target': 'codex.setup', 'template': 'fragments/setup-uv.sh.jinja'},
                        {'target': 'codex.maintenance', 'template': 'fragments/setup-uv.sh.jinja'},
                        {'target': 'devcontainer.postCreateCommand', 'template': 'fragments/devcontainer.postCreateCommand.json.jinja'},
                        {'target': 'devcontainer.settings', 'template': 'fragments/devcontainer.settings.json.jinja'},
                        {'target': 'gitlab.python.before_script', 'template': 'fragments/gitlab.before_script.yml.jinja'},
                        {'target': 'gitlab.sphinx.before_script', 'template': 'fragments/gitlab.before_script.yml.jinja'},
                    ],
                },
            ),
            id='dependencies-and-installation',
        ),
        pytest.param(
            ModuleCase(
                inputs={'package_manager': 'uv', 'has_dependency_groups': True, 'install': 'editable'},
                answers={'python_package_manager': 'pip'},
                expected={
                    'vars': {'package_manager': 'pip', 'install': 'editable'},
                    'contributions': [
                        {'target': 'codex.setup', 'template': 'fragments/setup-pip.sh.jinja'},
                        {'target': 'codex.maintenance', 'template': 'fragments/setup-pip.sh.jinja'},
                    ],
                },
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
    ],
)
def test_setup_uv(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/setup-uv.sh.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(
                context=module_context('pyproject', package_manager='pip', install='editable', has_dependency_groups=True),
                contains=('python -m pip install --editable . --group dev',),
            ),
            id='pip-distribution-and-tools',
        ),
    ],
)
def test_setup_pip(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/setup-pip.sh.jinja', case)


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
    [
        pytest.param(
            RenderCase(context=DEVELOPMENT_CONTEXT, parse=yaml.safe_load, expected=["python -m pip install 'uv==0.13.7'", 'uv sync --locked --no-install-project', '. .venv/bin/activate']),
            id='uv-locked-dependencies',
        ),
        pytest.param(
            RenderCase(
                context=module_context('pyproject', package_manager='pip', install='editable', has_dependency_groups=True),
                parse=yaml.safe_load,
                expected=['python -m pip install --upgrade pip', 'python -m pip install --editable . --group dev'],
            ),
            id='pip-editable-project',
        ),
    ],
)
def test_ci_setup(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/gitlab.before_script.yml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=PROJECT_CONTEXT, parse=yaml.safe_load, expected='python:3.13-bookworm'), id='selected-python-version'),
    ],
)
def test_ci_image(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/gitlab.image.yml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=DEVELOPMENT_CONTEXT, contains=('uv sync --no-install-project', 'uv run <command>', 'uv add <package>', 'python -m pip install --group dev', 'commit `uv.lock`')),
            id='uv-with-manual-pip-fallback',
        ),
        pytest.param(
            RenderCase(context=module_context('pyproject', package_manager='pip', install='editable', has_dependency_groups=True), contains=('manual setup with Python/pip', 'python -m pip install --editable . --group dev')),
            id='pip-setup',
        ),
    ],
)
def test_development_readme(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/pyproject/fragments/readme.development.md.jinja', case)
