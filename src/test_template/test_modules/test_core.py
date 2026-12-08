"""Smoke checks for Core output and each of its templates."""

from typing import Any

import pytest

from ..support import ModuleCase, ModuleCheck, RenderCase, TemplateCheck, module_context

README_CONTEXT = module_context(
    'core',
    repository_name='Widget',
    repository_url='https://example.com/widget',
    repository_host='example.com',
    repository_path='widget',
    development_repository_url='https://example.com/widget',
    development_repository_host='example.com',
    development_repository_path='widget',
    owner_name='Example Owner',
    owner_email='owner@example.com',
    owner_user='example-owner',
)
README_CONTEXT['core']['files'] = [{'path': 'LICENSE.md'}]
LICENSE_CONTEXT = module_context('core', year=2026, owner_name='Example Owner')
LICENSE_CONTRIBUTIONS = [
    {'target': 'core.license.MIT', 'template': 'modules/core/fragments/license.MIT.md.jinja'},
    {'target': 'core.license.NONE', 'template': 'modules/core/fragments/license.NONE.md.jinja'},
    {'target': 'core.license.LicenseRef-ORG', 'template': 'modules/core/fragments/license.MIT.md.jinja'},
]


def license_context(license_id: str, contributions: list[dict[str, str]]) -> dict[str, Any]:
    """Supply the selected license and the license contributions for the receiving file."""
    context = module_context('core', year=2026, owner_name='Example Owner', license=license_id)
    context['contributions'] = contributions
    return context


GITIGNORE_CONTEXT = module_context('core')
GITIGNORE_CONTEXT['contributions'] = [{'target': 'core.gitignore', 'template': 'modules/core/fragments/gitignore.jinja'}]


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            ModuleCase(
                expected={
                    'vars': {'repository_name': 'My Repository', 'license': 'NONE', 'development_repository_url': '', 'development_repository_path': ''},
                    'files': [
                        {'path': 'README.md', 'template': 'files/README.md.jinja'},
                        {'path': 'LICENSE.md', 'template': 'files/LICENSE.md.jinja'},
                        {'path': '.gitignore', 'template': 'files/gitignore.jinja'},
                    ],
                    'contributions': [
                        {'target': 'core.gitignore', 'template': 'fragments/gitignore.jinja'},
                        {'target': 'core.license.MIT', 'template': 'fragments/license.MIT.md.jinja'},
                        {'target': 'core.license.NONE', 'template': 'fragments/license.NONE.md.jinja'},
                    ],
                },
            ),
            id='defaults',
        ),
        pytest.param(
            ModuleCase(
                inputs={'repository_name': 'Input Name', 'repository_url': 'git@gitlab.example.com:group/widget.git', 'year': 2026},
                answers={'core_repository_name': 'Widget', 'core_owner_name': 'Example Owner', 'core_license': 'MIT'},
                expected={
                    'vars': {
                        'repository_name': 'Widget', 'repository_host': 'gitlab.example.com', 'repository_path': 'group/widget', 'owner_name': 'Example Owner', 'year': 2026,
                        'development_repository_url': 'git@gitlab.example.com:group/widget.git', 'development_repository_host': 'gitlab.example.com', 'development_repository_path': 'group/widget',
                    },
                    'files': [{'path': 'LICENSE.md', 'template': 'files/LICENSE.md.jinja'}],
                    'contributions': [{'target': 'core.gitignore', 'template': 'fragments/gitignore.jinja'}],
                },
            ),
            id='hosted-repository',
        ),
        pytest.param(
            ModuleCase(
                inputs={'registered_licenses': {'LicenseRef-ORG': 'ORG internal use only'}},
                answers={'core_license': 'LicenseRef-ORG'},
                expected={'vars': {'license': 'LicenseRef-ORG', 'registered_licenses': {'NONE': 'All rights reserved', 'LicenseRef-ORG': 'ORG internal use only'}}, 'files': [{'path': 'LICENSE.md', 'template': 'files/LICENSE.md.jinja'}]},
            ),
            id='registered-license',
        ),
        pytest.param(
            ModuleCase(
                answers={'core_repository_url': 'https://github.com/example/widget.git', 'core_development_repository_url': 'ssh://git@gitlab.example.com/team/widget.git/'},
                expected={'vars': {
                    'repository_host': 'github.com', 'repository_path': 'example/widget',
                    'development_repository_host': 'gitlab.example.com', 'development_repository_path': 'team/widget',
                }},
            ),
            id='separate-development-repository',
        ),
        pytest.param(
            ModuleCase(
                inputs={'development_repository_url': 'https://gitlab.com/old/widget'},
                answers={'core_repository_url': 'https://gitlab.com/current/widget.git', 'core_development_repository_url': ''},
                expected={'vars': {'development_repository_url': 'https://gitlab.com/current/widget.git', 'development_repository_host': 'gitlab.com', 'development_repository_path': 'current/widget'}},
            ),
            id='empty-answer-inherits-current-publication',
        ),
    ],
)
def test_output(check_module: ModuleCheck, case: ModuleCase) -> None:
    check_module('core', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(
            RenderCase(context=README_CONTEXT, contains=('# [Widget](https://example.com/widget)', 'mailto:owner@example.com', '[LICENSE.md](./LICENSE.md)', '### Development\n\n_TODO:')),
            id='one-repository',
        ),
        pytest.param(
            RenderCase(
                context={**README_CONTEXT, 'core': {**README_CONTEXT['core'], 'vars': {
                    **README_CONTEXT['core']['vars'],
                    'development_repository_url': 'git@gitlab.example.com:team/widget.git',
                    'development_repository_host': 'gitlab.example.com', 'development_repository_path': 'team/widget',
                }}},
                contains=('# [Widget](https://example.com/widget)', '[development repository](https://gitlab.example.com/team/widget)'),
            ),
            id='separate-development-link',
        ),
    ],
)
def test_readme(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/core/files/README.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=license_context('MIT', LICENSE_CONTRIBUTIONS), contains=('MIT License', 'Permission is hereby granted')), id='built-in'),
        pytest.param(RenderCase(context=license_context('LicenseRef-ORG', LICENSE_CONTRIBUTIONS), contains=('MIT License',)), id='registered'),
        # Rendering several license texts into one file would grant conflicting terms.
        pytest.param(RenderCase(context=license_context('NONE', LICENSE_CONTRIBUTIONS), parse=lambda text: 'Permission is hereby granted' in text, expected=False), id='only-selected'),
        pytest.param(RenderCase(context=license_context('LicenseRef-ORG', []), contains=('_TODO: Add the license text._',)), id='missing-contribution'),
    ],
)
def test_license(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/core/files/LICENSE.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=LICENSE_CONTEXT, contains=('MIT License', '2026 Example Owner', 'Permission is hereby granted')), id='mit'),
    ],
)
def test_license_mit(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/core/fragments/license.MIT.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=LICENSE_CONTEXT, contains=('2026 Example Owner', 'All rights reserved.', 'from the\ncopyright holder.\n')), id='proprietary'),
    ],
)
def test_license_none(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/core/fragments/license.NONE.md.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(context=GITIGNORE_CONTEXT, contains=('### Linux ###', '### Project Customization ###')), id='core-contribution'),
    ],
)
def test_gitignore_file(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/core/files/gitignore.jinja', case)


@pytest.mark.parametrize(
    'case',
    [
        pytest.param(RenderCase(contains=('### Linux ###', '### macOS ###', '### Windows ###', '### VisualStudioCode ###')), id='desktop-environments'),
    ],
)
def test_gitignore_fragment(check_template: TemplateCheck, case: RenderCase) -> None:
    check_template('modules/core/fragments/gitignore.jinja', case)
