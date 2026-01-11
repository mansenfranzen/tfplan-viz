terraform {
  required_version = ">= 1.5.0"
}

# Base "network" resource
resource "terraform_data" "network" {
  input = "vpc-main"
}

# Dependent subnets
resource "terraform_data" "subnet_a" {
  input = "subnet-a"
  depends_on = [terraform_data.network]
}

resource "terraform_data" "subnet_b" {
  input = "subnet-b"
  depends_on = [terraform_data.network]
}

# Instance with implicit dependency
resource "terraform_data" "instance" {
  input = jsonencode({
    subnet = terraform_data.subnet_a.output
    name   = "web-server"
  })
}

# Module call
module "database" {
  source = "./modules/mock-db"
  vpc_id = terraform_data.network.output
}

# Null resource for replace scenarios
resource "null_resource" "provisioner" {
  triggers = {
    instance_id = terraform_data.instance.id
  }
}

# Local file for visibility
resource "local_file" "config" {
  content  = terraform_data.instance.output
  filename = "${path.module}/output/config.json"
}
