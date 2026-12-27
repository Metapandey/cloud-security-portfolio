terraform {
  required_version = ">= 1.9.0"
}
variable "bind" {
  type    = string
  default = "127.0.0.1"
  validation {
    condition     = var.bind == "127.0.0.1"
    error_message = "Use loopback only."
  }
}
resource "terraform_data" "desk" {
  input = {
    host     = var.bind
    port     = 8765
    snapshot = filesha256("${path.module}/../../sample.json")
  }
}
output "local_url" {
  value = "http://${terraform_data.desk.input.host}:${terraform_data.desk.input.port}/"
}
