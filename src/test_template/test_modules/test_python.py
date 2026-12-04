"""Smoke checks for Python output and each of its templates."""

import ast
import tomllib

import pytest
import yaml  # type: ignore[import-untyped]

from ..support import ModuleCase, ModuleCheck, RenderCase, TemplateCheck, module_context, toml_items

PYTHON_VARIABLES = {
    'repository_name': 'Widget',
    'package_name': 'acme_widget',
    'testpackage_name': 'test_acme_widget',
    'tools': ['pytest', 'ruff', 'mypy'],
    'has_distribution': True,
}
PYTHON_CONTEXT = module_context('python', **PYTHON_VARIABLES)
DEVELOPMENT_CONTEXT = module_context('python', **{**PYTHON_VARIABLES, 'has_distribution': False, 'package_name': ''})
CONTRIBUTED_PIPELINE_CONTEXT = {
    **PYTHON_CONTEXT,
    'pyproject': {'vars': {'python_version': '3.14', 'package_manager': 'uv', 'uv_version': '0.13.7', 'install': 'dependencies', 'has_dependency_groups': True}},
    'contributions': [
        {'target': 'python.gitlab.image', 'template': 'modules/pyproject/fragments/gitlab.image.yml.jinja'},
        {'target': 'python.gitlab.before_script', 'template': 'modules/pyproject/fragments/gitlab.before_script.yml.jinja'},
    ],
}


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            ModuleCase(
                inputs={'gitlab_pipeline': True},
                expected={
                    'vars': {'testpackage_name': 'test_my_repository'},
                    'files': [
                        {'path': 'src/test_my_repository/test_self.py', 'template': 'files/testpackage/test_self.py.jinja'},
                        {'path': '.gitlab/ci/python.yml', 'template': 'files/gitlab-ci.yml.jinja'},
                    ],
                    'contributions': [
                        {'target': 'core.gitignore', 'template': 'fragments/gitignore.jinja'},
                        {'target': 'pyproject.dev_dependencies', 'template': 'fragments/dev_dependencies.toml.jinja'},
                    ],
                },
            ),
            id='development-tools',
        ),
        pytest.param(
            ModuleCase(
                inputs={'gitlab_pipeline': True},
                answers={'python_tools': []},
                expected={
                    'vars': {'gitlab_pipeline': True, 'tools': []},
                    'files': [{'path': '.gitlab/ci/python.yml', 'template': 'files/gitlab-ci.yml.jinja'}],
                },
            ),
            id='ci-without-tools',
        ),
        pytest.param(ModuleCase(inputs={'enabled': False, 'gitlab_pipeline': True}, expected={'files': [], 'contributions': []}), id='disabled-with-ci'),
        pytest.param(
            ModuleCase(
                inputs={'repository_name': 'Widget'},
                answers={'python_package_name': 'acme_widget'},
                expected={
                    'vars': {'distribution_name': 'acme-widget', 'has_distribution': True, 'testpackage_name': 'test_acme_widget'},
                    'files': [
                        {'path': 'src/acme_widget/__init__.py', 'template': 'files/package/__init__.py.jinja'},
                        {'path': 'src/test_acme_widget/test_import.py', 'template': 'files/testpackage/test_import.py.jinja'},
                    ],
                    'contributions': [{'target': 'pyproject.sections', 'template': 'fragments/setuptools.toml.jinja'}],
                },
            ),
            id='distribution',
        ),
        pytest.param(
            ModuleCase(
                inputs={'testpackage_name': 'qa_default'},
                answers={'python_testpackage_name': 'qa_widget', 'python_tools': ['pytest']},
                expected={
                    'vars': {'testpackage_name': 'qa_widget', 'tools': ['pytest']},
                    'files': [{'path': 'src/qa_widget/test_self.py', 'template': 'files/testpackage/test_self.py.jinja'}],
                },
            ),
            id='custom-test-package',
        ),
    ],
)
def test_output(check_module: ModuleCheck, case: ModuleCase) -> None:
    check_module('python', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=PYTHON_CONTEXT, parse=tomllib.loads, expected={'build-system': {'build-backend': 'setuptools.build_meta'}, 'tool': {'setuptools': {'package-dir': {'': 'src'}}}}),
            id='distribution',
        ),
    ],
)
def test_setuptools(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/fragments/setuptools.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=DEVELOPMENT_CONTEXT, parse=tomllib.loads, expected={'tool': {'pytest': {'ini_options': {'testpaths': ['src/test_*']}}}}), id='development-only'),
    ],
)
def test_pytest(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/fragments/pytest.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(parse=tomllib.loads, expected={'tool': {'ruff': {'src': ['src'], 'exclude': ['.venv'], 'line-length': 200}}}), id='ruff-settings'),
    ],
)
def test_ruff(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/fragments/ruff.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(parse=tomllib.loads, expected={'tool': {'mypy': {'files': ['src'], 'strict': True}}}), id='mypy-settings'),
    ],
)
def test_mypy(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/fragments/mypy.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=PYTHON_CONTEXT, parse=ast.parse, contains=('Widget package.',)), id='package-description'),
    ],
)
def test_package_init(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/files/package/__init__.py.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(parse=ast.parse, contains=('Test package.',)), id='test-package'),
    ],
)
def test_testpackage_init(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/files/testpackage/__init__.py.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=PYTHON_CONTEXT, parse=ast.parse, contains=('import acme_widget', "assert acme_widget.__name__ == 'acme_widget'")), id='package-import'),
    ],
)
def test_import_test(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/files/testpackage/test_import.py.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(parse=ast.parse, contains=('def test_pass()', 'assert True')), id='pytest-starter'),
    ],
)
def test_self_test(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/files/testpackage/test_self.py.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=PYTHON_CONTEXT, parse=toml_items, expected=['pytest', 'pytest-cov', 'mypy', 'mypy-gitlab-code-quality', 'ruff']),
            id='development-tools',
        ),
    ],
)
def test_dev_dependencies(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/fragments/dev_dependencies.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('__pycache__/', '.venv', '.pytest_cache/')), id='python-artifacts'),
    ],
)
def test_gitignore(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/fragments/gitignore.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(
                context=PYTHON_CONTEXT,
                parse=yaml.safe_load,
                expected={
                    '.python:base': {'image': 'python:3.12-bookworm', 'before_script': []},
                    'python:pytest': {'script': ['pytest']},
                    'python:ruff': {'script': ['ruff check --output-format=gitlab --output-file=ruff-code-quality.json']},
                    'python:mypy': {
                        'script': [
                            'python -m mypy --output=json > mypy.json || mypy_status=$?',
                            'mypy-gitlab-code-quality < mypy.json > mypy-code-quality.json || exit $?',
                            'exit "${mypy_status:-0}"',
                        ],
                    },
                },
            ),
            id='python-tools',
        ),
        pytest.param(
            RenderCase(context=CONTRIBUTED_PIPELINE_CONTEXT, parse=yaml.safe_load, expected={'.python:base': {'image': 'python:3.14-bookworm', 'before_script': ['uv sync --locked --no-install-project', '. .venv/bin/activate']}}),
            id='contributed-runtime-and-uv-setup',
        ),
    ],
)
def test_gitlab_pipeline(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/python/files/gitlab-ci.yml.jinja', case)
