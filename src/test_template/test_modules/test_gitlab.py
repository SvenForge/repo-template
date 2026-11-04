"""Smoke checks for GitLab output and each of its templates."""

import pytest
import yaml  # type: ignore[import-untyped]

from ..support import ModuleCase, ModuleCheck, RenderCase, TemplateCheck, module_context

GITLAB_CONTEXT = module_context(
    'gitlab',
    repository_host='gitlab.com',
    development_repository_host='gitlab.example.com',
    development_repository_path='team/widget',
    copier_version='9.17.2',
    python_version='3.13',
    python_tools=['pytest', 'ruff', 'mypy'],
    has_python_distribution=True,
    pages_url='https://group.gitlab.io/widget/',
)
CONTRIBUTED_CONTEXT = {
    **GITLAB_CONTEXT,
    'pyproject': {'vars': {'package_manager': 'uv', 'uv_version': '0.13.7', 'install': 'dependencies', 'has_dependency_groups': True}},
    'contributions': [
        {'target': 'gitlab.python.before_script', 'template': 'modules/pyproject/fragments/gitlab.before_script.yml.jinja'},
        {'target': 'gitlab.sphinx.before_script', 'template': 'modules/pyproject/fragments/gitlab.before_script.yml.jinja'},
    ],
}


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            ModuleCase(
                expected={
                    'vars': {'pipeline': ['copier', 'demo'], 'development_repository_host': 'gitlab.com', 'development_repository_path': ''},
                    'files': [
                        {'path': '.gitlab/issue_templates/default.md', 'template': 'files/issue.md.jinja'},
                        {'path': '.gitlab/merge_request_templates/default.md', 'template': 'files/merge_request.md.jinja'},
                        {'path': '.gitlab-ci.yml', 'template': 'files/gitlab-ci.yml.jinja'},
                        {'path': '.gitlab/ci/copier.yml', 'template': 'files/ci/copier.yml.jinja'},
                    ],
                    'contributions': [{'target': 'agents.sections', 'template': 'fragments/AGENTS.md.jinja'}],
                },
            ),
            id='defaults',
        ),
        pytest.param(
            ModuleCase(
                inputs={'python_enabled': True, 'python_tools': ['pytest'], 'sphinx_enabled': True, 'has_readme': True, 'repository_path': 'group/widget'},
                answers={'gitlab_pipeline': ['python', 'sphinx']},
                expected={
                    'vars': {'pipeline': ['python', 'sphinx'], 'pages_url': 'https://group.gitlab.io/widget/', 'development_repository_host': 'gitlab.com', 'development_repository_path': 'group/widget'},
                    'files': [
                        {'path': '.gitlab/ci/python.yml', 'template': 'files/ci/python.yml.jinja'},
                        {'path': '.gitlab/ci/sphinx.yml', 'template': 'files/ci/sphinx.yml.jinja'},
                    ],
                    'contributions': [{'target': 'core.readme.documentation', 'template': 'fragments/readme.documentation.md.jinja'}],
                },
            ),
            id='python-and-documentation',
        ),
    ],
)
def test_output(check_module: ModuleCheck, case: ModuleCase) -> None:
    check_module('gitlab', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(parse=yaml.safe_load, expected={'include': [{'local': '.gitlab/ci/*.yml'}], 'stages': ['test']}), id='included-jobs'),
    ],
)
def test_root_pipeline(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/files/gitlab-ci.yml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(
                context=GITLAB_CONTEXT,
                parse=yaml.safe_load,
                expected={
                    '.copier:base': {'variables': {'COPIER_VERSION': '9.17.2'}},
                    'copier:check': {'script': ['copier check-update']},
                },
            ),
            id='template-update-check',
        ),
    ],
)
def test_copier_pipeline(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/files/ci/copier.yml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(parse=yaml.safe_load, expected={'demo:fortune': {'script': ['fortune | cowsay']}}), id='demo-job'),
    ],
)
def test_demo_pipeline(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/files/ci/demo.yml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(
                context=GITLAB_CONTEXT,
                parse=yaml.safe_load,
                expected={
                    '.python:base': {'image': 'python:3.13-bookworm', 'before_script': ['python -m pip install --upgrade pip', 'python -m pip install --editable . --group dev']},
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
            RenderCase(context=CONTRIBUTED_CONTEXT, parse=yaml.safe_load, expected={'.python:base': {'before_script': ['uv sync --locked --no-install-project', '. .venv/bin/activate']}}),
            id='contributed-uv-setup',
        ),
    ],
)
def test_python_pipeline(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/files/ci/python.yml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(
                context=GITLAB_CONTEXT,
                parse=yaml.safe_load,
                expected={
                    '.sphinx:base': {'before_script': ['python -m pip install --upgrade pip', 'python -m pip install --editable . --group dev']},
                    'sphinx:build': {'script': ["make -C doc/sphinx html SPHINXOPTS='-W --keep-going'"]},
                    'sphinx:pages': {'pages': {'publish': 'doc/sphinx/_build/html'}, 'needs': [{'job': 'sphinx:build', 'artifacts': True}]},
                },
            ),
            id='documentation-build-and-pages',
        ),
        pytest.param(
            RenderCase(context=CONTRIBUTED_CONTEXT, parse=yaml.safe_load, expected={'.sphinx:base': {'before_script': ['uv sync --locked --no-install-project', '. .venv/bin/activate']}}),
            id='contributed-uv-setup',
        ),
    ],
)
def test_sphinx_pipeline(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/files/ci/sphinx.yml.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('## Problem', '## Solution', '## Acceptance')), id='issue-sections'),
    ],
)
def test_issue_template(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/files/issue.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('## What is changed?', '## How are the changes verified?', '## Issue references')), id='merge-request-sections'),
    ],
)
def test_merge_request_template(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/files/merge_request.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=GITLAB_CONTEXT, contains=('## GitLab development workflow', '[gitlab.example.com/team/widget](https://gitlab.example.com/team/widget)', 'Inspect both fetch and push URLs', '--repo')),
            id='development-project',
        ),
        pytest.param(
            RenderCase(context=module_context('gitlab', development_repository_path=''), contains=('If the target is unknown, ask before making remote changes.',)),
            id='unspecified-development-project',
        ),
    ],
)
def test_agents_fragment(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/fragments/AGENTS.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=GITLAB_CONTEXT, contains=('GITLAB_TOKEN must be provided', "readonly GITLAB_HOST='gitlab.example.com'", 'glab auth login', 'sha256sum --check')),
            id='persisted-authentication',
        ),
    ],
)
def test_setup_fragment(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/fragments/setup.sh.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=GITLAB_CONTEXT, contains=("readonly GITLAB_HOST='gitlab.example.com'", 'glab auth status')), id='authentication-check'),
    ],
)
def test_maintenance_fragment(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/fragments/maintenance.sh.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=GITLAB_CONTEXT, contains=('[GitLab Pages](https://group.gitlab.io/widget/)',)), id='published-documentation'),
    ],
)
def test_documentation_fragment(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/gitlab/fragments/readme.documentation.md.jinja', case)
