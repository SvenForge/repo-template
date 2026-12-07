"""Smoke checks for Sphinx output and each of its templates."""

import sys
from dataclasses import replace
from pathlib import Path
from runpy import run_path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]
from jinja2 import ChoiceLoader, DictLoader, Environment

from ..support import ModuleCase, ModuleCheck, RenderCase, TemplateCheck, module_context, toml_items

SPHINX_VARIABLES = {
    'repository_name': 'Widget',
    'owner_name': 'Example Owner',
    'year': 2026,
    'has_readme': True,
    'has_license': True,
    'api_packages': ['widget', 'test_widget'],
    'needs': True,
}
SPHINX_CONTRIBUTIONS = [
    {'target': 'sphinx.extensions', 'template': 'modules/sphinx/fragments/extensions.py.jinja'},
    {'target': 'sphinx.exclude_patterns', 'template': 'modules/sphinx/fragments/exclude_patterns.py.jinja'},
]
SPHINX_CONTEXT = {**module_context('sphinx', **SPHINX_VARIABLES), 'contributions': SPHINX_CONTRIBUTIONS}
MINIMAL_CONTEXT = {
    **module_context('sphinx', **{**SPHINX_VARIABLES, 'has_readme': False, 'has_license': False, 'api_packages': [], 'needs': False}),
    'contributions': SPHINX_CONTRIBUTIONS,
}
CONTRIBUTED_CONF_CONTEXT = {
    **SPHINX_CONTEXT,
    'contributions': [
        *SPHINX_CONTRIBUTIONS,
        {'target': 'sphinx.extensions', 'template': 'test/extensions.py.jinja'},
        {'target': 'sphinx.extensions', 'template': 'test/more_extensions.py.jinja'},
        {'target': 'sphinx.exclude_patterns', 'template': 'test/exclude_patterns.py.jinja'},
        {'target': 'sphinx.html_extra_path', 'template': 'test/html_extra_path.py.jinja'},
        {'target': 'sphinx.conf', 'template': 'test/conf.py.jinja'},
    ],
}
CONTRIBUTED_PIPELINE_CONTEXT = {
    **SPHINX_CONTEXT,
    'pyproject': {'vars': {'python_version': '3.14', 'package_manager': 'uv', 'uv_version': '0.13.7', 'install': 'dependencies', 'has_dependency_groups': True}},
    'contributions': [
        {'target': 'sphinx.gitlab.image', 'template': 'modules/pyproject/fragments/gitlab.image.yml.jinja'},
        {'target': 'sphinx.gitlab.before_script', 'template': 'modules/pyproject/fragments/gitlab.before_script.yml.jinja'},
    ],
}


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            ModuleCase(
                inputs={'gitlab_pipeline': True},
                expected={
                    'vars': {'repository_name': 'My Repository', 'needs': False},
                    'files': [
                        {'path': 'doc/sphinx/conf.py', 'template': 'files/conf.py.jinja'},
                        {'path': 'doc/sphinx/index.md', 'template': 'files/index.md.jinja'},
                        {'path': 'doc/notes.md', 'template': 'files/notes.md.jinja'},
                        {'path': '.gitlab/ci/sphinx.yml', 'template': 'files/gitlab-ci.yml.jinja'},
                    ],
                    'contributions': [
                        {'target': 'pyproject.dev_dependencies', 'template': 'fragments/dev_dependencies.toml.jinja'},
                        {'target': 'core.gitignore', 'template': 'fragments/gitignore.jinja'},
                        {'target': 'sphinx.extensions', 'template': 'fragments/extensions.py.jinja'},
                        {'target': 'sphinx.exclude_patterns', 'template': 'fragments/exclude_patterns.py.jinja'},
                    ],
                },
            ),
            id='documentation-and-ci',
        ),
        pytest.param(ModuleCase(inputs={'enabled': False, 'gitlab_pipeline': True}, expected={'files': [], 'contributions': []}), id='disabled-with-ci'),
        pytest.param(
            ModuleCase(
                inputs={'python_packages': ['widget', 'test_widget'], 'year': 2026},
                answers={'sphinx_api_packages': ['test_widget'], 'sphinx_needs': True},
                expected={
                    'vars': {'api_packages': ['test_widget'], 'needs': True},
                    'files': [
                        {'path': 'doc/api.md', 'template': 'files/api.md.jinja'},
                        {'path': 'doc/requirements.md', 'template': 'files/requirements.md.jinja'},
                        {'path': 'doc/architecture.md', 'template': 'files/architecture.md.jinja'},
                        {'path': 'doc/implementation.md', 'template': 'files/implementation.md.jinja'},
                        {'path': 'doc/verification.md', 'template': 'files/verification.md.jinja'},
                    ],
                },
            ),
            id='test-api-and-needs',
        ),
    ],
)
def test_output(check_module: ModuleCheck, case: ModuleCase) -> None:
    check_module('sphinx', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(
                context=SPHINX_CONTEXT,
                expected={
                    'project': 'Widget',
                    'author': 'Example Owner',
                    'extensions': ['myst_parser', 'sphinx.ext.apidoc', 'sphinx_needs'],
                    'html_extra_path': [],
                    'apidoc_modules': [
                        {'path': '../../src/widget', 'destination': 'doc/sphinx/_apidoc/widget'},
                        {'path': '../../src/test_widget', 'destination': 'doc/sphinx/_apidoc/test_widget'},
                    ],
                },
            ),
            id='api-and-needs',
        ),
        pytest.param(RenderCase(context=MINIMAL_CONTEXT, expected={'project': 'Widget', 'extensions': ['myst_parser'], 'html_extra_path': []}), id='minimal'),
        pytest.param(
            RenderCase(
                context=CONTRIBUTED_CONF_CONTEXT,
                contains=("    'sphinx.ext.todo',\n    'sphinx.ext.duration',\n    'sphinx.ext.autosectionlabel',",),
                expected={
                    'extensions': ['myst_parser', 'sphinx.ext.apidoc', 'sphinx_needs', 'sphinx.ext.todo', 'sphinx.ext.autosectionlabel'],
                    'exclude_patterns': ['AGENTS.md', 'doc/qa/**', 'doc/sphinx/_apidoc/stale'],
                    'html_extra_path': ['../../build/report.pdf', '../../build/appendix.pdf'],
                    'napoleon_numpy_docstring': True,
                },
            ),
            id='contributed-configuration-and-optional-artifacts',
        ),
    ],
)
def test_conf(check_template: TemplateCheck, case: RenderCase, render_environment: Environment, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert render_environment.loader is not None
    fragments = {
        'test/extensions.py.jinja': "'sphinx.ext.todo',\n'sphinx.ext.duration',\n",
        'test/more_extensions.py.jinja': "'sphinx.ext.autosectionlabel',\n",
        'test/exclude_patterns.py.jinja': "'doc/qa/**',\n",
        'test/html_extra_path.py.jinja': "'../../build/report.pdf',\n'../../build/missing.pdf',\n",
        'test/conf.py.jinja': (
            '# -- Example options ---\n\n'
            'napoleon_numpy_docstring = True\n'
            "html_extra_path.extend(['../../build/appendix.pdf', '../../build/missing-tail.pdf'])\n"
        ),
    }
    monkeypatch.setattr(render_environment, 'loader', ChoiceLoader([DictLoader(fragments), render_environment.loader]))
    monkeypatch.setattr(sys, 'path', sys.path.copy())
    config_dir = tmp_path / 'doc' / 'sphinx'
    (config_dir / '_apidoc' / 'stale').mkdir(parents=True)
    (tmp_path / 'build').mkdir()
    (tmp_path / 'build' / 'report.pdf').touch()
    (tmp_path / 'build' / 'appendix.pdf').touch()

    def load_conf(source: str) -> dict[str, Any]:
        config_file = config_dir / 'conf.py'
        config_file.write_text(source)
        namespace = run_path(str(config_file))
        assert namespace['html_extra_path'] == case.expected['html_extra_path']
        return namespace

    check_template('modules/sphinx/files/conf.py.jinja', replace(case, parse=load_conf))


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=SPHINX_CONTEXT, contains=("'myst_parser',", "'sphinx.ext.apidoc',", "'sphinx_needs',")), id='api-and-needs'),
        pytest.param(RenderCase(context=MINIMAL_CONTEXT, contains=("'myst_parser',", "'sphinx.ext.intersphinx',")), id='minimal'),
    ],
)
def test_extensions(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/fragments/extensions.py.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=("'.*',", "'AGENTS.md',", "'CLAUDE.md',", "'doc/sphinx/_build',")), id='built-in-exclusions'),
    ],
)
def test_exclude_patterns(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/fragments/exclude_patterns.py.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=SPHINX_CONTEXT, contains=('{include} ../../README.md', 'License <../../LICENSE>', '{toctree}')), id='readme-and-license'),
        pytest.param(RenderCase(context=MINIMAL_CONTEXT, contains=('# Widget', 'Documentation for Widget.', '../*')), id='standalone-index'),
    ],
)
def test_index(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/index.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=SPHINX_CONTEXT, contains=('sphinx/_apidoc/widget/modules', 'sphinx/_apidoc/test_widget/modules')), id='package-api-links'),
    ],
)
def test_api(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/api.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('SOURCEDIR     = ../..', '-c "$(CONFDIR)"', '$(SPHINXBUILD) -M')), id='sphinx-command'),
    ],
)
def test_makefile(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/Makefile.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=(r'SOURCEDIR="..\.."', '-c %CONFDIR%', '%SPHINXBUILD% -M')), id='windows-sphinx-command'),
    ],
)
def test_make_bat(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/make.bat.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('# Notes', 'Add notes or other documentation')), id='starter-notes'),
    ],
)
def test_notes(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/notes.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('{req}', ':id: REQ_001')), id='requirement-starter'),
    ],
)
def test_requirements(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/requirements.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('{spec}', ':id: SPEC_001')), id='specification-starter'),
    ],
)
def test_architecture(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/architecture.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('{impl}', ':id: IMPL_001')), id='implementation-starter'),
    ],
)
def test_implementation(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/implementation.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('{test}', ':id: TEST_001')), id='verification-starter'),
    ],
)
def test_verification(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/verification.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=SPHINX_CONTEXT, parse=toml_items, expected=['furo', 'myst-parser', 'sphinx>=8.2', 'sphinx-needs']), id='api-dependencies-and-needs'),
        pytest.param(RenderCase(context=MINIMAL_CONTEXT, parse=toml_items, expected=['furo', 'myst-parser', 'sphinx>=8.2']), id='minimal'),
    ],
)
def test_dev_dependencies(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/fragments/dev_dependencies.toml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('doc/sphinx/_apidoc/', 'doc/sphinx/_build/')), id='generated-documentation'),
    ],
)
def test_gitignore(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/fragments/gitignore.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(
                context=SPHINX_CONTEXT,
                parse=yaml.safe_load,
                expected={
                    '.sphinx:base': {'image': 'python:3.12-bookworm', 'before_script': []},
                    'sphinx:build': {'needs': [], 'script': ["make -C doc/sphinx html SPHINXOPTS='-W --keep-going'"]},
                    'sphinx:pages': {'pages': {'publish': 'doc/sphinx/_build/html'}, 'needs': [{'job': 'sphinx:build', 'artifacts': True}]},
                },
            ),
            id='documentation-build-and-pages',
        ),
        pytest.param(
            RenderCase(context=CONTRIBUTED_PIPELINE_CONTEXT, parse=yaml.safe_load, expected={'.sphinx:base': {'image': 'python:3.14-bookworm', 'before_script': ['uv sync --locked --no-install-project', '. .venv/bin/activate']}}),
            id='contributed-runtime-and-uv-setup',
        ),
    ],
)
def test_gitlab_pipeline(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/sphinx/files/gitlab-ci.yml.jinja', case)
