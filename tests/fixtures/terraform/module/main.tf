# Clean module for the reusable-terraform.yml self-test; no providers to download.
terraform {
  required_version = ">= 1.9"
}

variable "name" {
  type        = string
  description = "Name to greet"
  default     = "fawkes"
}

output "greeting" {
  description = "Greeting"
  value       = "hello ${var.name}"
}
