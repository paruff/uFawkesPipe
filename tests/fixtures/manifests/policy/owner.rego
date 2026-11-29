# Fixture policy for the reusable-manifests.yml self-test.
package main

deny contains msg if {
	input.kind == "ConfigMap"
	not input.metadata.labels.owner
	msg := sprintf("%s/%s has no owner label", [input.kind, input.metadata.name])
}

# Dockerfiles arrive as a list of instructions.
deny contains msg if {
	some instruction in input
	instruction.Cmd == "from"
	endswith(instruction.Value[0], ":latest")
	msg := sprintf("base image %s is not pinned", [instruction.Value[0]])
}
