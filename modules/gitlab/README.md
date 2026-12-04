# GitLab

Generate GitLab issue/MR templates, the root CI/CD configuration, and optional Copier and demonstration jobs. Each module owns and selects its pipeline YAML files.

## Questions and choices

| Answer | Decision |
| --- | --- |
| `gitlab_pipeline` | Select Copier update checks and/or a demonstration job; both are selected by default. Other modules select their own CI files. Clear all choices and deselect those files to omit the root pipeline. |
| `gitlab_pages_url` | Optional documentation URL, asked when the host supplies Pages jobs and a README is present. On `gitlab.com`, the default is derived from the publication repository path; review it for your project's actual Pages configuration. An explicit answer overrides the default. |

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
| `pipeline` | list[str] | `copier`, `demo`; question default for this module's built-in jobs. |
| `has_pipeline_files` | bool | `false`; the host supplies other modules' `.gitlab/ci/*.yml` files, requiring the root pipeline even when no built-in jobs are selected. |
| `pages_url` | str | Derived for `gitlab.com` plus a repository path, otherwise empty; question default override. |
| `has_pages` | bool | `false`; the host supplies Pages jobs, enabling the Pages URL question and README link. |
| `repository_host`, `repository_path` | str | `gitlab.com`, empty; publication metadata for the Pages default. |
| `development_repository_host`, `development_repository_path` | str | Inherit the corresponding publication metadata when omitted; direct development location for authentication and agent guidance. An explicit empty path leaves the project unspecified. |
| `has_readme` | bool | `false`; controls Pages URL question visibility. |
| `copier_version` | str | `9.17` series; version installed by the Copier job. |

### Output variables

Fields in `gitlab.vars`:

| Variable | Type | Meaning |
| --- | --- | --- |
| `enabled` | bool | Effective activation. |
| `pipeline` | list[str] | Answered selection of this module's built-in jobs. |
| `has_pipeline_files` | bool | Host-supplied availability of other pipeline files. |
| `pages_url` | str | Answered documentation URL. |
| `has_pages` | bool | Host-supplied availability of Pages jobs. |
| `repository_host`, `repository_path` | str | Publication location used for the Pages default. |
| `development_repository_host`, `development_repository_path` | str | Effective development location for authentication and project targeting. |
| `has_readme` | bool | Host-supplied README availability. |
| `copier_version` | str | Copier version installed by the update-check job. |

### Generated files

| Path | Condition | Purpose |
| --- | --- | --- |
| `.gitlab/issue_templates/default.md` | Enabled. | Issue description template. |
| `.gitlab/merge_request_templates/default.md` | Enabled. | Merge request description template. |
| `.gitlab-ci.yml` | Enabled and either built-in jobs selected or `has_pipeline_files` true. | CI workflow and wildcard include for `.gitlab/ci/*.yml`. |
| `.gitlab/ci/copier.yml` | Enabled and `copier` selected. | Copier update-check jobs. |
| `.gitlab/ci/demo.yml` | Enabled and `demo` selected. | Demonstration job. |

Other modules declare their own `.gitlab/ci/<name>.yml` files in their file manifests. The host sets `has_pipeline_files` from those manifests. Every generated CI file is included automatically; a module deselects its pipeline by omitting its file. Keep the built-in `copier` and `demo` paths reserved for this module.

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
| `core.readme.documentation` | Enabled, `has_pages` true, and Pages URL nonempty. | Markdown documentation link. |

Contributions render only when the host supplies the matching receiving files/targets.

<!-- module-docs-links -->
[module-guide]: ../../doc/module-guide.md
