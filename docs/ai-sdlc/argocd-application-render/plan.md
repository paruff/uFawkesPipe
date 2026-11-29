# Plan: render Argo CD Application sources in reusable-manifests (#334)

Intent and spec: [issue #334](https://github.com/paruff/uFawkesPipe/issues/334).

A new optional `application-paths` input, empty by default. The existing render step renders each
`source` and `sources` entry into the directory kubeconform and Conftest already read. A setting
that is not reproduced fails the job, so the checked output never silently differs from what Argo CD
deploys. Not covered: ApplicationSets, private chart repositories, `valueFiles`, `parameters`,
kustomize overrides, jsonnet and plugins.

## Verification Strategy

| Criterion | Evidence |
|---|---|
| HTTP and OCI charts with `values` or `valuesObject`, and in-repo paths | `tests/unit/test_reusable_manifests.py` runs the step with stub tools; the self-test renders `tests/fixtures/manifests/applications` with real ones |
| Same schema and policy checks | the self-test job passes `application-paths` with `policy-directory` |
| An Application that cannot be rendered fails the job | `test_an_application_that_cannot_be_rendered_fails` |
