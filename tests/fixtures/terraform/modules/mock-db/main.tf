variable "vpc_id" {
  type = string
}

resource "terraform_data" "db_instance" {
  input = "db-${var.vpc_id}"
}

resource "terraform_data" "db_replica" {
  input = "replica-${terraform_data.db_instance.output}"
}

output "endpoint" {
  value = terraform_data.db_instance.output
}
