
provider "aws" {
  region = "ap-southeast-2"
}

# Verify the AWS account
data "aws_caller_identity" "current" {}

# Get the selected subnet and its VPC
data "aws_subnet" "selected" {
  id = var.subnet_id
}

# MASTER SECURITY GROUP
resource "aws_security_group" "devops_master" {
  name        = "library-devops-master-sg"
  description = "Security group for DevOps Master"
  vpc_id      = data.aws_subnet.selected.vpc_id

  tags = {
    Name    = "library-devops-master-sg"
    Project = "LibraryManagementDevOps"
  }
}

# WORKER SECURITY GROUP
resource "aws_security_group" "devops_worker" {
  name        = "library-devops-worker-sg"
  description = "Security group for DevOps Worker"
  vpc_id      = data.aws_subnet.selected.vpc_id

  tags = {
    Name    = "library-devops-worker-sg"
    Project = "LibraryManagementDevOps"
  }
}

# MASTER SECURITY RULES

# SSH access to Master from your IP
resource "aws_vpc_security_group_ingress_rule" "master_ssh" {
  security_group_id = aws_security_group.devops_master.id
  cidr_ipv4         = var.admin_cidr
  from_port         = 22
  to_port           = 22
  ip_protocol       = "tcp"
  description       = "SSH from administrator"
}

# Nagios dashboard access from your IP
resource "aws_vpc_security_group_ingress_rule" "master_nagios" {
  security_group_id = aws_security_group.devops_master.id
  cidr_ipv4         = var.admin_cidr
  from_port         = 80
  to_port           = 80
  ip_protocol       = "tcp"
  description       = "Nagios dashboard"
}

# Puppet Agent connection from Worker
resource "aws_vpc_security_group_ingress_rule" "master_puppet" {
  security_group_id            = aws_security_group.devops_master.id
  referenced_security_group_id = aws_security_group.devops_worker.id
  from_port                    = 8140
  to_port                      = 8140
  ip_protocol                  = "tcp"
  description                  = "Puppet Agent connection"
}

# Master outbound access
resource "aws_vpc_security_group_egress_rule" "master_egress" {
  security_group_id = aws_security_group.devops_master.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

# WORKER SECURITY RULES

# SSH access from your IP
resource "aws_vpc_security_group_ingress_rule" "worker_ssh" {
  security_group_id = aws_security_group.devops_worker.id
  cidr_ipv4         = var.admin_cidr
  from_port         = 22
  to_port           = 22
  ip_protocol       = "tcp"
  description       = "SSH from administrator"
}

# SSH access from Ansible Master
resource "aws_vpc_security_group_ingress_rule" "worker_ssh_master" {
  security_group_id            = aws_security_group.devops_worker.id
  referenced_security_group_id = aws_security_group.devops_master.id
  from_port                    = 22
  to_port                      = 22
  ip_protocol                  = "tcp"
  description                  = "Ansible SSH access"
}

# Application HTTP access, restricted to your IP
resource "aws_vpc_security_group_ingress_rule" "worker_http" {
  security_group_id = aws_security_group.devops_worker.id
  cidr_ipv4         = var.admin_cidr
  from_port         = 80
  to_port           = 80
  ip_protocol       = "tcp"
  description       = "Library application HTTP"
}

# NRPE monitoring access from AWS Master
resource "aws_vpc_security_group_ingress_rule" "worker_nrpe" {
  security_group_id            = aws_security_group.devops_worker.id
  referenced_security_group_id = aws_security_group.devops_master.id
  from_port                    = 5666
  to_port                      = 5666
  ip_protocol                  = "tcp"
  description                  = "Nagios NRPE monitoring from AWS Master"
}

# NRPE monitoring access from VMware Nagios Master
resource "aws_vpc_security_group_ingress_rule" "worker_nrpe_from_vmware" {
  security_group_id = aws_security_group.devops_worker.id
  cidr_ipv4         = var.nagios_cidr
  from_port         = 5666
  to_port           = 5666
  ip_protocol       = "tcp"
  description       = "NRPE access from VMware Nagios Master"
}

# Allow AWS Master to ping Worker
resource "aws_vpc_security_group_ingress_rule" "worker_ping_from_master" {
  security_group_id            = aws_security_group.devops_worker.id
  referenced_security_group_id = aws_security_group.devops_master.id
  ip_protocol                  = "icmp"
  from_port                    = -1
  to_port                      = -1
  description                  = "ICMP ping from AWS Master"
}

# Worker outbound access
resource "aws_vpc_security_group_egress_rule" "worker_egress" {
  security_group_id = aws_security_group.devops_worker.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

# DEVOPS MASTER EC2
resource "aws_instance" "devops_master" {
  ami                         = var.ami_id
  instance_type               = var.instance_type
  subnet_id                   = var.subnet_id
  key_name                    = var.key_name
  vpc_security_group_ids      = [aws_security_group.devops_master.id]
  associate_public_ip_address = true
  monitoring                  = false

  credit_specification {
    cpu_credits = "standard"
  }

  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  root_block_device {
    volume_size           = 12
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
  }

  depends_on = [
    aws_vpc_security_group_ingress_rule.master_ssh,
    aws_vpc_security_group_ingress_rule.master_nagios,
    aws_vpc_security_group_ingress_rule.master_puppet,
    aws_vpc_security_group_egress_rule.master_egress
  ]

  tags = {
    Name    = "devops-master"
    Project = "LibraryManagementDevOps"
  }
}

# DEVOPS WORKER EC2
resource "aws_instance" "devops_worker" {
  ami                         = var.ami_id
  instance_type               = var.instance_type
  subnet_id                   = var.subnet_id
  key_name                    = var.key_name
  vpc_security_group_ids      = [aws_security_group.devops_worker.id]
  associate_public_ip_address = true
  monitoring                  = false

  credit_specification {
    cpu_credits = "standard"
  }

  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  root_block_device {
    volume_size           = 16
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
  }

  depends_on = [
    aws_vpc_security_group_ingress_rule.worker_ssh,
    aws_vpc_security_group_ingress_rule.worker_ssh_master,
    aws_vpc_security_group_ingress_rule.worker_http,
    aws_vpc_security_group_ingress_rule.worker_nrpe,
    aws_vpc_security_group_ingress_rule.worker_nrpe_from_vmware,
    aws_vpc_security_group_ingress_rule.worker_ping_from_master,
    aws_vpc_security_group_egress_rule.worker_egress
  ]

  tags = {
    Name    = "devops-worker"
    Project = "LibraryManagementDevOps"
  }
}

# ELASTIC IP FOR DEVOPS MASTER
resource "aws_eip" "devops_master_eip" {
  domain   = "vpc"
  instance = aws_instance.devops_master.id

  tags = {
    Name    = "devops-master-eip"
    Project = "LibraryManagementDevOps"
  }
}

# ELASTIC IP FOR DEVOPS WORKER
resource "aws_eip" "devops_worker_eip" {
  domain   = "vpc"
  instance = aws_instance.devops_worker.id

  tags = {
    Name    = "devops-worker-eip"
    Project = "LibraryManagementDevOps"
  }
}

# OUTPUTS

output "aws_account_id" {
  value = data.aws_caller_identity.current.account_id
}

output "master_public_ip" {
  value = aws_eip.devops_master_eip.public_ip
}

output "worker_public_ip" {
  value = aws_eip.devops_worker_eip.public_ip
}

output "library_application_url" {
  value = "http://${aws_eip.devops_worker_eip.public_ip}"
}

output "nagios_dashboard_url" {
  value = "http://${aws_eip.devops_master_eip.public_ip}"
}
