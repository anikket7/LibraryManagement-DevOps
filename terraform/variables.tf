variable "admin_cidr" {
  description = "Public IP allowed to access SSH and Nagios"
  type        = string
}

variable "nagios_cidr" {
  description = "Public IP allowed to access NRPE from Nagios"
  type        = string
}

variable "ami_id" {
  description = "Ubuntu 24.04 LTS AMI ID for the selected AWS region"
  type        = string
}

variable "subnet_id" {
  description = "Existing AWS public subnet ID"
  type        = string
}

variable "key_name" {
  description = "AWS EC2 SSH key pair name"
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.small"
}
