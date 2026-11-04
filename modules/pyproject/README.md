# Pyproject

Generate `pyproject.toml`, select the Python version and package manager, and contribute installation commands. Host inputs supply project metadata, dependency-group availability, and installation policy. A dependency-only setup works without application scaffolding.

## Questions and choices

| Answer | Decision |
| --- | --- |
| `python_package_manager` | `uv` (default) manages a project environment and lockfile; `pip` installs into the selected Python environment, including an activated Conda/mamba environment. |
| `python_version` | Minimum Python major/minor version, such as `3.12` (the default). The host can also use this output for runtime/tool configuration. |

## After generation

Review project metadata and dependencies in `pyproject.toml`. Both managers use its standard dependency declarations and the existing build backend.

| Task | uv | Plain Python/pip |
| --- | --- | --- |
| Install dependencies | Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run `uv sync`. For dependency-only installation, add `--no-install-project`. | Activate a virtual environment, or your existing Conda/mamba environment. Run `python -m pip install --group dev` when the group exists, adding `--editable .` for an installable distribution. |
| Run checks | Use `uv run <command>`, or activate `.venv` and run the command. | Run the command with the activated environment's tools. |
| Change dependencies | Edit `pyproject.toml` or use `uv add` / `uv add --dev`, then sync and review the lockfile. Use `uv lock --upgrade` for deliberate upgrades. | Edit `pyproject.toml` and repeat the applicable installation command. |
| CI | Commit a current `uv.lock`; CI contributions run `uv sync --locked` and activate `.venv`. | CI contributions install with pip; no uv installation or lockfile is needed. |

Pip dependency groups require pip 25.1 or newer; use `python -m pip install --upgrade pip` in the selected environment if needed. Pip does not read `uv.lock`, so it can resolve different versions from the same declarations. See [pip dependency groups](https://pip.pypa.io/en/stable/user_guide/#dependency-groups).

In uv mode, `.python-version` selects the development interpreter's major/minor version; `requires-python` remains the minimum supported version. The project environment is `.venv/`. Editable installation applies when the host requests an installable distribution; dependency-only projects need no build system. Keep Conda/system environments separate from uv's project environment.

Run the first sync after customization, review and commit the resulting `uv.lock`, and keep it current when dependencies change. Copier does not generate a lockfile or install dependencies during rendering. CI fails for a missing or stale lock instead of updating it. Local setup/refresh can create or update the lock; unchanged declarations retain locked versions. See [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/).

Generated integrations install uv at the configured `uv_version` outside the project environment before syncing. Dev Container tooling selects the project interpreter in uv mode. Activation inside a setup subprocess does not persist into later shells or agent commands; use `uv run` or activate the environment in each shell.

### Optional environment definitions

Most projects need only the root `pyproject.toml`, `uv.lock`, `.venv/`, and `dev` group. Additional compatible tool sets can use named dependency groups in the same project; these groups share one resolution.

Use `env/<name>/` for optional environment definitions:

| Environment | Definition and setup |
| --- | --- |
| Independent Python dependencies/interpreter | A standalone `pyproject.toml` and `uv.lock`; run `uv sync --project env/<name>`. Add a path dependency on the root project if needed. |
| Legacy pip or Conda/mamba | Existing `requirements.txt` or `environment.yml` and the environment's native setup commands. |
| Container | A `Dockerfile` or `compose.yaml`, with the chosen Python setup inside the container. |

The standard Python ignore patterns include `env/`. If you keep definitions there, adjust your project's `.gitignore` to track the intended files while keeping disposable environments ignored. uv also creates an internal `.gitignore` in its `.venv`. The template does not create or discover an environment hierarchy. Independent variants need separate projects rather than a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/#when-not-to-use-workspaces), whose packages share a lockfile. Native Conda/mamba integration and automatic named-environment selection are separate work.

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
| `core.readme.development` | Enabled and install mode is `dependencies` or `editable`. | Setup instructions for both uv and pip, naming the selected automation policy. |
| `codex.setup` | Enabled and install mode is `dependencies` or `editable`. | Bash package/dependency installation statements. |
| `codex.maintenance` | Enabled and install mode is `dependencies` or `editable`. | The same installation statements for refresh. |
| `devcontainer.postCreateCommand` | Enabled and install mode is `dependencies` or `editable`. | Named JSON installation command member, without an enclosing object or trailing comma. |
| `gitlab.python.before_script` | Enabled and install mode is `dependencies` or `editable`. | YAML command sequence items for CI bootstrap, installation, and interpreter activation. |
| `gitlab.sphinx.before_script` | The same installation condition. | The same CI fragment, reused for documentation jobs. |
| `devcontainer.settings` | Installation enabled and the manager supplies `environment_python`. | JSON interpreter-setting member without an enclosing object or trailing comma. |

Keep `has_dependency_groups` aligned with dependency contributions. Setup behavior is supplied through contributions rather than command output variables or consumer inputs. The CI fragment is registered for both Python and Sphinx receivers; external contributions require matching receivers in the host.

Manager-specific behavior lives in `fragments/managers/<name>.jinja`. Each helper exports `files`, `environment_python`, and `setup(settings, locked=false)`, which returns a JSON array of shell commands for this module's fragments to render in the receiving format. Add a named choice and helper to support another manager; keep manager-specific settings there. Consumers receive contributions and do not branch on uv versus pip. The standalone module resolves helpers locally; hosts use the registered `module_paths['pyproject']` path.

<!-- module-docs-links -->
[module-guide]: ../../doc/module-guide.md
