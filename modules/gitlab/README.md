# GitLab

Generate GitLab issue/MR templates and select pipelines in one checklist. The host supplies options for other modules; each module owns its pipeline YAML files.

## Questions and choices

| Answer | Decision |
| --- | --- |
| `gitlab_pipeline` | Select Copier update checks, a demonstration job, and pipelines registered by the host. All available pipelines are selected by default. Clear all choices to omit the root pipeline and pipeline files. |
| `gitlab_pages_url` | Optional documentation URL, asked when the Sphinx pipeline is selected and a README is present. On `gitlab.com`, the default is derived from the publication repository path; review it for your project's actual Pages configuration. An explicit answer overrides the default. |

## After generation

Push to the intended GitLab development project and check that runners can execute the selected jobs. Review issue/MR templates and any contributed workflow guidance. Adapt template TODOs when opening issues and merge requests.

The host supplies separate development metadata when publication uses another project. Agent guidance names the development project and requires explicit project targeting in plugin/CLI operations. Match Git remotes by their fetch and push destinations, regardless of names such as `origin`; the only remote in a checkout can still be a publication mirror. If no development project is configured, identify it from the task/environment before making remote changes. These integrations do not rewrite Git remotes.

Copier checks need access to the saved template source and are generated with `allow_failure`; review their results even when the pipeline succeeds. The demonstration job is optional. Pipelines owned by other modules are described on their module pages.

The pipeline uses GitLab's default stages (`.pre`, `build`, `test`, `deploy`, `.post`), so contributed jobs may use any of them.

If the host renders the environment setup integration, its GitLab fragment expects `GITLAB_TOKEN` in secret configuration and installs/authenticates the pinned `glab` CLI against the development host. Configure credentials through the environment, then verify access; never add their values to repository files. GitLab tooling requires a GitLab development project, including self-hosted instances. A GitHub publication mirror is supported when the development metadata identifies GitLab; setup reports a known incompatible development host before authentication.

## Reuse reference

Supply `gitlab_inputs` after including the module. See the [module guide][module-guide] for precedence, path rules, and manifest conventions.

### Input variables

| Input | Type | Standalone fallback and role |
| --- | --- | --- |
| `enabled` | bool | `true`; direct activation. |
| `registered_pipelines` | dict[str, str] | Empty; external pipeline names mapped to choice labels, merged after the built-in `copier` and `demo` options. |
| `pipeline` | list[str] | All available pipeline names; question default override. An empty list selects none. |
| `pages_url` | str | Derived for `gitlab.com` plus a repository path, otherwise empty; question default override. |
| `repository_host`, `repository_path` | str | `gitlab.com`, empty; publication metadata for the Pages default. |
| `development_repository_host`, `development_repository_path` | str | Inherit the corresponding publication metadata when omitted; direct development location for authentication and agent guidance. An explicit empty path leaves the project unspecified. |
| `has_readme` | bool | `false`; controls Pages URL question visibility. |
| `copier_version` | str | `9.17` series; version installed by the Copier job. |

### Output variables

Fields in `gitlab.vars`:

| Variable | Type | Meaning |
| --- | --- | --- |
| `enabled` | bool | Effective activation. |
| `registered_pipelines` | dict[str, str] | Built-in and host-supplied pipeline options with their labels. |
| `pipeline` | list[str] | Answered selection of pipelines. |
| `pages_url` | str | Answered documentation URL. |
| `repository_host`, `repository_path` | str | Publication location used for the Pages default. |
| `development_repository_host`, `development_repository_path` | str | Effective development location for authentication and project targeting. |
| `has_readme` | bool | Host-supplied README availability. |
| `copier_version` | str | Copier version installed by the update-check job. |

### Generated files

| Path | Condition | Purpose |
| --- | --- | --- |
| `.gitlab/issue_templates/default.md` | Enabled. | Issue description template. |
| `.gitlab/merge_request_templates/default.md` | Enabled. | Merge request description template. |
| `.gitlab-ci.yml` | Enabled and pipeline selection is nonempty. | CI workflow and wildcard include for `.gitlab/ci/*.yml`. |
| `.gitlab/ci/copier.yml` | Enabled and `copier` selected. | Copier update-check jobs. |
| `.gitlab/ci/demo.yml` | Enabled and `demo` selected. | Demonstration job. |

The host registers external options through `registered_pipelines`, evaluates GitLab before their providers, and passes `gitlab.vars.pipeline` selections into those modules' inputs. Each selected provider must generate its own `.gitlab/ci/<name>.yml` containing runnable jobs; deselected providers omit their files. The wildcard includes every generated CI file. Keep the built-in `copier` and `demo` paths reserved for this module.

Prefix job names with the pipeline name, such as `<pipeline>:build`, to avoid collisions between included files. Use `needs` to start jobs as soon as their dependencies finish, and `needs: []` for jobs that can start immediately.

A pipeline file may receive contributions that let other modules extend its jobs. Prefix targets with the owning module, such as `sphinx.gitlab.needs`, and document them on that module's page.

### Receiving targets

No receiving targets.

### Emitted contributions

| Target | Condition | Content |
| --- | --- | --- |
| `agents.sections` | Enabled. | GitLab development workflow as a Markdown section. |
| `codex.setup` | Enabled. | Bash statements installing/authenticating the GitLab CLI. |
| `codex.maintenance` | Enabled. | Bash statements checking cached GitLab authentication. |
| `core.readme.documentation` | Enabled, Sphinx pipeline selected, and Pages URL nonempty. | Markdown documentation link. |

Contributions render only when the host supplies the matching receiving files/targets.

<!-- module-docs-links -->
[module-guide]: ../../doc/module-guide.md
