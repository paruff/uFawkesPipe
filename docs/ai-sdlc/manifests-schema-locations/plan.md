# Plan: validate custom resources against caller-supplied schemas (#335)

Intent and spec: [issue #335](https://github.com/paruff/uFawkesPipe/issues/335).

A new optional `schema-locations` input on `reusable-manifests.yml`, empty by default, one
kubeconform schema location per line. They are passed after `-schema-location default`, so core
resources keep the built-in schemas. Not covered: converting CRD YAML to JSON Schema, and detecting
a mistyped location when `ignore-missing-schemas` is on.

## Verification Strategy

| Criterion | Evidence |
|---|---|
| A caller can supply extra schema locations | `test_caller_schema_locations_are_searched_after_the_built_in_ones`; the self-test validates a `Widget` against a schema in the repository with `ignore-missing-schemas` off |
| A custom resource that breaks its schema fails the job | local run of the step with kubeconform 0.8.0 (see the pull request); no automated test, since the unit tests stub the tools |
| Built-in schemas are still used for core resources | the same test asserts `default` comes first; the self-test validates ConfigMaps in the same call |
