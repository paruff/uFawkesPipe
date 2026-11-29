# Plan: excludes and policy-only checks in reusable-manifests (#336)

Intent and spec: [issue #336](https://github.com/paruff/uFawkesPipe/issues/336).

Two new optional inputs on `reusable-manifests.yml`, empty by default. `exclude-paths` holds shell
patterns that drop matching files and directories from every source list. `policy-paths` holds files
and directories whose YAML, JSON and Dockerfiles Conftest checks in place, without kubeconform. Not
covered: switching Fawkes to this reusable, advisory (non-blocking) mode, and choosing policy
namespaces.

## Verification Strategy

| Criterion | Evidence |
|---|---|
| A caller can exclude paths | `test_excluded_files_are_not_checked`, `test_excluded_directories_are_not_built`, `test_an_excluded_application_is_not_rendered` |
| Policy checks run without schema validation | `test_policy_only_paths_are_listed_and_not_rendered`; the self-test passes with a values file kubeconform would reject |
| Dockerfiles are checked against caller policies | `test_policy_check_covers_policy_only_files_and_dockerfiles`; the self-test checks `policy-only/Dockerfile` |
| A policy directory with no policies still fails | `test_policy_directory_without_policies_fails` |
