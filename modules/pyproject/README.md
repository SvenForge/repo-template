# Pyproject

Generate `pyproject.toml`, choose the Python version and package manager, and provide development setup. Supports installable packages and projects that need only dependencies.

## Questions and choices

| Answer | Decision |
| --- | --- |
| `python_package_manager` | `uv` (default) manages a project environment and lockfile; `pip` installs into the selected Python environment, including an activated Conda/mamba environment. |
| `python_version` | Minimum Python major/minor version, such as `3.12` (the default). The host can also use this output for runtime/tool configuration. |

## After generation

Review project metadata and dependencies in `pyproject.toml`, then follow the generated README's development instructions.

With uv selected, [install uv](https://docs.astral.sh/uv/getting-started/installation/) and run `uv sync`, adding `--no-install-project` for dependency-only setup. Run checks with `uv run <command>`. Review and commit the generated `uv.lock` before the first pipeline and after dependency changes; CI uses `uv sync --locked`. See [working on projects](https://docs.astral.sh/uv/guides/projects/) for dependency management.

With pip selected, activate a virtual environment or an existing Conda/mamba environment. Upgrade pip, then install with `python -m pip install --group dev` when the group exists, adding `--editable .` for an installable package. Run checks from that environment. [Dependency groups](https://pip.pypa.io/en/stable/user_guide/#dependency-groups) require pip 25.1 or newer.

The generated README always includes manual pip setup as a fallback. Copier does not install dependencies or create a lockfile during generation.

## Reuse reference

Supply `pyproject_inputs` after including the module. See the [module guide][module-guide] for precedence, path rules, and manifest conventions.

### Input variables

| Input | Type | Standalone fallback and role |
| --- | --- | --- |
| `enabled` | bool | `true`; direct activation. |
| `python_version` | str | `3.12`; default for the persisted `python_version` question. |
| `package_manager` | str | `uv`; default for the persisted `python_package_manager` question. Supported values are `uv` and `pip`; unsupported values are rejected. |
| `uv_version` | str | `0.13.7`; uv release pin used by automated bootstrap commands. Ignored by the pip implementation. |
| `has_dependency_groups` | bool | `false`; directly enables the dependency-group section. |
| `install` | str | `none`; `none`, `dependencies`, or `editable` controls installation contributions. |
| `name`, `version` | str | `my-project`, `0.0.0`; direct project metadata. Empty version requests dynamic versioning. |
| `readme`, `license` | str | Empty; optional metadata. `NONE` is rendered as `LicenseRef-Proprietary`. |
| `license_files` | list[str] | Empty; optional license-file paths. |
| `owner_name`, `owner_email` | str | Empty; optional author metadata. |

### Output variables

Fields in `pyproject.vars`:

| Variable | Type | Meaning |
| --- | --- | --- |
| `enabled` | bool | Effective activation. |
| `python_version` | str | Answered minimum Python version. |
| `package_manager` | str | Answered manager name. |
| `uv_version` | str | Effective uv bootstrap release pin. |
| `has_dependency_groups` | bool | Whether the dependency-group section is emitted. |
| `install` | str | Effective installation mode. |
| `name`, `version` | str | Effective project name and version; empty version requires a version provider. |
| `readme`, `license` | str | Effective optional metadata settings. |
| `license_files` | list[str] | Effective license-file paths. |
| `owner_name`, `owner_email` | str | Effective author metadata. |

### Generated files

| Path | Condition | Purpose |
| --- | --- | --- |
| `pyproject.toml` | Enabled. | Project configuration assembled from contributed sections. |
| `.python-version` | Enabled, uv selected. | Development interpreter major/minor version. |

The generated project's `uv.lock` is owned by uv and committed after setup, not rendered by Copier.

### Receiving targets

| Target | Destination | Fragment contract |
| --- | --- | --- |
| `pyproject.sections` | `pyproject.toml`. | Complete TOML sections, separated by blank lines. Providers must avoid duplicate tables/keys. |
| `pyproject.dependency_groups` | Inside `[dependency-groups]`, before `dev`. | Complete named group assignments without another table header. Separate groups with newlines; do not redefine `dev`. |
| `pyproject.dev_dependencies` | Inside the `dev` array. | Quoted dependency entries with trailing commas. The receiver adds indentation/newlines, not commas. |

All preserve aggregate contribution order. The last two targets exist only when the dependency section is enabled. Keep `has_dependency_groups` aligned with emitted dependency contributions.

### Emitted contributions

| Target | Condition | Content |
| --- | --- | --- |
| `pyproject.sections` | Enabled. | Project metadata TOML section. |
| `pyproject.sections` | Enabled and `has_dependency_groups` is true. | Dependency-group TOML section containing its own receiving targets. |
| `core.readme.development` | Enabled and install mode is `dependencies` or `editable`. | Setup instructions for the selected manager, plus manual pip setup. |
| `codex.setup` | Enabled and install mode is `dependencies` or `editable`. | Bash package/dependency installation statements. |
| `codex.maintenance` | Enabled and install mode is `dependencies` or `editable`. | The same installation statements for refresh. |
| `devcontainer.postCreateCommand` | Enabled and install mode is `dependencies` or `editable`. | Named JSON installation command member, without an enclosing object or trailing comma. |
| `gitlab.python.image`, `gitlab.sphinx.image` | Enabled. | YAML image name using the selected Python version. |
| `gitlab.python.before_script` | Enabled and install mode is `dependencies` or `editable`. | YAML command sequence items for CI bootstrap, installation, and interpreter activation. |
| `gitlab.sphinx.before_script` | The same installation condition. | The same CI fragment, reused for documentation jobs. |
| `devcontainer.settings` | Installation enabled and uv selected. | JSON interpreter-setting member without an enclosing object or trailing comma. |

Keep `has_dependency_groups` aligned with dependency contributions. Setup behavior is supplied through contributions rather than command output variables or consumer inputs. The CI fragment is registered for both Python and Sphinx receivers; external contributions require matching receivers in the host.

<!-- module-docs-links -->
[module-guide]: ../../doc/module-guide.md
