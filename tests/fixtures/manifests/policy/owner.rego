# Fixture policy for the reusable-manifests.yml self-test.
package main

deny contains msg if {
	input.kind == "ConfigMap"
	not input.metadata.labels.owner
	msg := sprintf("%s/%s has no owner label", [input.kind, input.metadata.name])
}
