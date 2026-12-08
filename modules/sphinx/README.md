# Sphinx

Generate project documentation with Sphinx and MyST Markdown, with optional API and requirements tracking. The host supplies metadata, available Python packages, and dependency/install integrations.

## Questions and choices

| Answer | Decision |
| --- | --- |
| `sphinx_api_packages` | Which available Python packages need generated API documentation. Asked only when the host supplies packages; all available packages are selected by default. |
| `sphinx_needs` | Whether to enable Sphinx-Needs for requirements tracking; defaults to false. |
| `sphinx_needs_pages` | When Needs is enabled, select requirements, architecture, implementation, and verification pages; all four are selected by default. |

## After generation

Replace the TODO in `doc/notes.md` and write content for any selected Needs pages. Review API package selection and documentation metadata. Keep README toctree markers when using the README as the landing page; the index also works without a README.

The generated index includes pages directly under `doc/` through its globbed toctree. Pages elsewhere need an explicit toctree entry or an orphan marker, or must be excluded through `sphinx.exclude_patterns`.

Install the host's documentation dependencies using its selected package manager. With uv, run `uv sync`, then build with:

```shell
uv run make -C doc/sphinx html SPHINXOPTS='-W --keep-going'
```

With pip, activate the environment and run `python -m pip install --group dev` when that group is supplied, adding `--editable .` for an installable distribution. Build with:

```shell
make -C doc/sphinx html SPHINXOPTS='-W --keep-going'
```

Open `doc/sphinx/_build/html/index.html`. See [Sphinx's documentation](https://www.sphinx-doc.org/en/master/) for authoring/build details.

When the host renders a GitLab pipeline, `sphinx:build` builds the documentation and `sphinx:pages` publishes it from the default branch; confirm the actual Pages URL and access settings. The build job receives setup commands through `sphinx.gitlab.before_script`; review them before the first pipeline.

## Reuse reference

Supply `sphinx_inputs` after including the module. See the [module guide][module-guide] for precedence, path rules, and manifest conventions.

### Input variables

| Input | Type | Standalone fallback and role |
| --- | --- | --- |
| `enabled` | bool | `true`; direct activation. |
| `gitlab_pipeline` | bool | `false`; direct CI activation, supplied from the host's central pipeline selection. |
| `repository_name`, `owner_name` | str | `My Repository`, empty; direct documentation metadata. |
| `year` | int | Current year; direct metadata override. |
| `has_readme`, `has_license` | bool | `false`; direct switches for index links. |
| `python_packages` | list[str] | Empty; available API choices. |
| `api_packages` | list[str] | All available `python_packages`; question default override. |
| `needs` | bool | `false`; question default. |
| `needs_pages` | list[str] | `requirements`, `architecture`, `implementation`, `verification`; question default. |

### Output variables

Fields in `sphinx.vars`:

| Variable | Type | Meaning |
| --- | --- | --- |
| `enabled` | bool | Effective activation. |
| `gitlab_pipeline` | bool | Effective CI activation: enabled and requested by the host. |
| `repository_name`, `owner_name` | str | Effective documentation metadata. |
| `year` | int | Effective supplied or current year. |
| `has_readme`, `has_license` | bool | Host-supplied availability of index-link destinations. |
| `python_packages` | list[str] | Host-supplied available API packages. |
| `api_packages` | list[str] | Answered API-package selection. |
| `needs` | bool | Answered Sphinx-Needs activation. |
| `needs_pages` | list[str] | Answered selection of Needs pages. |

### Generated files

| Path | Condition | Purpose |
| --- | --- | --- |
| `doc/sphinx/conf.py` | Enabled. | Sphinx build configuration and metadata. |
| `doc/sphinx/index.md` | Enabled. | Landing page and toctree, optionally reusing the README. |
| `doc/notes.md` | Enabled. | Initial documentation page with a customization TODO. |
| `doc/sphinx/Makefile`, `doc/sphinx/make.bat` | Enabled. | Build entry points. |
| `doc/api.md` | Enabled and API-package selection is nonempty. | Entry point for generated API reference. |
| `doc/<page>.md` | Enabled and Needs active, for each selected page. | Requirements/architecture/implementation/verification starter content. |
| `.gitlab/ci/sphinx.yml` | Enabled and `gitlab_pipeline` true. | Documentation build and GitLab Pages jobs. |

### Receiving targets

| Target | Destination | Fragment contract |
| --- | --- | --- |
| `sphinx.extensions` | `extensions` in `conf.py`. | Quoted Python extension names with trailing commas, such as `'sphinx.ext.todo',`. Add packages through `pyproject.dev_dependencies`. |
| `sphinx.exclude_patterns` | `exclude_patterns` in `conf.py`. | Quoted patterns with trailing commas, such as `'doc/qa/**',`, relative to the source directory (the generated repository root). |
| `sphinx.html_extra_path` | `html_extra_path` in `conf.py`. | Quoted file/directory paths with trailing commas, relative to `doc/sphinx/`. |
| `sphinx.conf` | After all base settings in `conf.py`. | Python statements starting with a `# -- <section> ---` header comment. Extend shared lists instead of reassigning them; tolerate missing optional artifacts. |
| `sphinx.gitlab.image` | `image` value of the Sphinx CI base job. | At most one contribution containing a YAML image name or image mapping. Defaults to `python:3.12-bookworm` when absent. |
| `sphinx.gitlab.before_script` | `before_script` sequence of the Sphinx CI base job. | Nonempty YAML command sequence items, without a surrounding key. |
| `sphinx.gitlab.needs` | `needs` sequence of `sphinx:build`. | YAML `needs` items, without a surrounding key, such as `- job: <name>`. Add `optional: true`; the job may be deselected or be excluded by its rules. |

Configuration fragments render in contribution order, including Sphinx's own extension and exclusion fragments. List fragments contain entries without a surrounding assignment or brackets; the receiver supplies indentation and spacing. The configuration also excludes API directories for packages that are no longer selected.

For example, contribute this fragment to `sphinx.html_extra_path` to publish a repository-root `build/reports/report.pdf`:

```python
'../../build/reports/report.pdf',
```

Use `sphinx.gitlab.needs` to receive the producing job's artifacts before the documentation build. Sphinx copies the PDF to `report.pdf` in the HTML output; choose output names that do not collide. After all configuration contributions, nonexistent extra paths are skipped at build time without warnings, so local builds also work before optional artifacts are produced. See [Sphinx's configuration reference](https://www.sphinx-doc.org/en/master/usage/configuration.html#confval-html_extra_path) for file and directory copying rules.

An extension's options can be contributed through `sphinx.conf`, for example:

```python
# -- Options for todo extension ---------------------------------------------

todo_include_todos = True
```

### Emitted contributions

| Target | Condition | Content |
| --- | --- | --- |
| `core.gitignore` | Enabled. | Documentation build ignore-pattern/comment lines. |
| `pyproject.dev_dependencies` | Enabled. | Quoted documentation dependency entries with trailing commas. |
| `sphinx.extensions` | Enabled. | MyST and intersphinx entries, plus API and Sphinx-Needs extensions when selected. |
| `sphinx.exclude_patterns` | Enabled. | Built-in exclusions for hidden paths, agent instructions, the included README, build output, and template sources. |

The host must supply matching receiving files/targets and suitable dependency/runtime installation wiring for these integrations.

<!-- module-docs-links -->
[module-guide]: ../../doc/module-guide.md
