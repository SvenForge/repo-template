# GitLab

Generate GitLab issue/MR templates and selected CI/CD pipelines. The host registers the available pipelines and supplies repository metadata; modules contribute the jobs of their pipelines.

## Questions and choices

| Answer | Decision |
| --- | --- |
| `gitlab_pipeline` | Select Copier update checks, a demonstration job, and pipelines registered by the host, such as Python checks or Sphinx documentation. All registered pipelines are selected by default. Clear all choices to generate only issue/MR templates. |
| `gitlab_pages_url` | Optional documentation URL, asked when a selected pipeline publishes GitLab Pages and a README is present. On `gitlab.com`, the default is derived from the publication repository path; review it for your project's actual Pages configuration. An explicit answer overrides the default. |

## After generation

Push to the intended GitLab development project and check that runners can execute the selected jobs. Review issue/MR templates and any contributed workflow guidance. Adapt template TODOs when opening issues and merge requests.

The host supplies separate development metadata when publication uses another project. Agent guidance names the development project and requires explicit project targeting in plugin/CLI operations. Match Git remotes by their fetch and push destinations, regardless of names such as `origin`; the only remote in a checkout can still be a publication mirror. If no development project is configured, identify it from the task/environment before making remote changes. These integrations do not rewrite Git remotes.

Copier checks need access to the saved template source and are generated with `allow_failure`; review their results even when the pipeline succeeds. The demonstration job is optional. Pipelines contributed by other modules are described on their module pages.

The pipeline uses GitLab's default stages (`.pre`, `build`, `test`, `deploy`, `.post`), so contributed jobs may use any of them.

If the host renders the environment setup integration, its GitLab fragment expects `GITLAB_TOKEN` in secret configuration and installs/authenticates the pinned `glab` CLI against the development host. Configure credentials through the environment, then verify access; never add their values to repository files. GitLab tooling requires a GitLab development project, including self-hosted instances. A GitHub publication mirror is supported when the development metadata identifies GitLab; setup reports a known incompatible development host before authentication.

## Reuse reference

Supply `gitlab_inputs` after including the module. See the [module guide][module-guide] for precedence, path rules, and manifest conventions.

### Input variables

| Input | Type | Standalone fallback and role |
| --- | --- | --- |
| `enabled` | bool | `true`; direct activation. |
| `registered_pipelines` | dict[str, str] | Empty; pipeline names mapped to choice labels, merged after the built-in `copier` and `demo`. Register a name only when a module contributes its jobs. |
| `pipeline` | list[str] | All registered pipelines; question default override. |
| `pages_url` | str | Derived for `gitlab.com` plus a repository path, otherwise empty; question default override. |
| `pages_pipelines` | list[str] | Empty; pipelines that publish GitLab Pages. Selecting one enables the Pages URL question and README link. A project has one Pages site, so list the pipeline that publishes it. |
| `repository_host`, `repository_path` | str | `gitlab.com`, empty; publication metadata for the Pages default. |
| `development_repository_host`, `development_repository_path` | str | Inherit the corresponding publication metadata when omitted; direct development location for authentication and agent guidance. An explicit empty path leaves the project unspecified. |
| `has_readme` | bool | `false`; controls Pages URL question visibility. |
| `copier_version` | str | `9.17` series; version installed by the Copier job. |

### Output variables

Fields in `gitlab.vars`:

| Variable | Type | Meaning |
| --- | --- | --- |
| `enabled` | bool | Effective activation. |
| `registered_pipelines` | dict[str, str] | Built-in and host-registered pipelines with their choice labels. |
| `pipeline` | list[str] | Answered pipeline selection. |
| `pages_url` | str | Answered documentation URL. |
| `pages_pipelines` | list[str] | Pipelines that publish GitLab Pages. |
| `repository_host`, `repository_path` | str | Publication location used for the Pages default. |
| `development_repository_host`, `development_repository_path` | str | Effective development location for authentication and project targeting. |
| `has_readme` | bool | Host-supplied README availability. |
| `copier_version` | str | Copier version installed by the update-check job. |

### Generated files

| Path | Condition | Purpose |
| --- | --- | --- |
| `.gitlab/issue_templates/default.md` | Enabled. | Issue description template. |
| `.gitlab/merge_request_templates/default.md` | Enabled. | Merge request description template. |
| `.gitlab-ci.yml` | Enabled and pipeline selection is nonempty. | CI workflow and includes. |
| `.gitlab/ci/<pipeline>.yml` | Enabled, for each selected pipeline. | Job definitions contributed to `gitlab.pipeline.<pipeline>`. |

### Receiving targets

| Target | Destination | Fragment contract |
| --- | --- | --- |
| `gitlab.pipeline.<pipeline>` | Content of `.gitlab/ci/<pipeline>.yml` for a selected pipeline. | Top-level GitLab CI YAML, such as job definitions, ending with a newline. Contributions are concatenated in aggregate order. |

Register each contributed pipeline through `registered_pipelines`; an unregistered pipeline is not offered. Prefix job names with the pipeline name, such as `<pipeline>:build`, to avoid collisions between included files. Order jobs through `needs` rather than stages, and use `needs: []` for jobs without dependencies: such jobs start as soon as their dependencies finish instead of waiting for all earlier stages.

A pipeline fragment may itself receive contributions that let other modules extend its jobs. Name these targets `gitlab.<pipeline>.<key>`, such as `gitlab.<pipeline>.before_script` or `gitlab.<pipeline>.needs`, and document them on the providing module page.

### Emitted contributions

| Target | Condition | Content |
| --- | --- | --- |
| `agents.sections` | Enabled. | GitLab development workflow as a Markdown section. |
| `gitlab.pipeline.copier`, `gitlab.pipeline.demo` | Enabled. | Copier update-check and demonstration jobs. |
| `codex.setup` | Enabled. | Bash statements installing/authenticating the GitLab CLI. |
| `codex.maintenance` | Enabled. | Bash statements checking cached GitLab authentication. |
| `core.readme.documentation` | Enabled, a Pages pipeline selected, and Pages URL nonempty. | Markdown documentation link. |

Contributions render only when the host supplies the matching receiving files/targets.

<!-- module-docs-links -->
[module-guide]: ../../doc/module-guide.md
