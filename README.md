
# Library Management System – AWS DevOps Project

A Library Management System deployed on AWS using Terraform and Ansible.

## Project Overview

This project demonstrates cloud infrastructure provisioning and application deployment automation.

The application is built using Python Flask and MongoDB. It runs on AWS EC2 using Gunicorn and Apache.

## Technologies Used

- AWS EC2
- Terraform
- Ansible
- Python and Flask
- MongoDB
- Gunicorn
- Apache
- Ubuntu Linux
- Git and GitHub

## Architecture

1. Terraform provisions two AWS EC2 instances.
2. Terraform configures security groups and Elastic IP addresses.
3. Ansible connects to the worker instance using SSH.
4. Ansible installs MongoDB, Python and Apache.
5. Gunicorn runs the Flask application.
6. Apache acts as a reverse proxy.

## Project Structure

- application/ – Flask application, templates and static files.
- terraform/ – AWS infrastructure configuration.
- ansible/ – Server configuration and deployment playbook.
- README.md – Project documentation.

## Prerequisites

- AWS account
- AWS CLI
- Terraform
- Ansible
- Ubuntu EC2-compatible AMI
- SSH key pair

## Deployment Steps

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd LibraryManagement-DevOps
```

### 2. Configure AWS

Authenticate with AWS and verify:

```bash
aws sts get-caller-identity
```

### 3. Configure Terraform

```bash
cd terraform
terraform init
cp terraform.tfvars.example terraform.tfvars
```

Update terraform.tfvars with your own AWS subnet, AMI, key pair and IP addresses.

Run:

```bash
terraform fmt
terraform validate
terraform plan
```

Review the plan before applying it.

### 4. Configure Ansible

```bash
cd ../ansible
cp inventory.example.ini inventory.ini
```

Update the inventory with your EC2 public IP and SSH private-key path.

Install the required collection:

```bash
ansible-galaxy collection install community.general
```

Test connectivity:

```bash
ansible library_worker -i inventory.ini -m ping
```

### 5. Deploy the application

Check the playbook:

```bash
ansible-playbook --syntax-check -i inventory.ini deploy-library.yml
```

Deploy:

```bash
ansible-playbook -i inventory.ini deploy-library.yml
```

Enter the librarian email and password when prompted.

### 6. Access the application

Retrieve the application URL:

```bash
cd ../terraform
terraform output library_application_url
```

Open the URL in a browser.

## Security

- Never upload AWS credentials or SSH private keys.
- Never upload Terraform state or plan files.
- Keep terraform.tfvars and environment files private.
- Use strong passwords and secure password hashing.
- Keep the Flask SECRET_KEY private.
- Use HTTPS for production deployments.

## Testing

The existing AWS deployment was tested for:

- Terraform validation and planning.
- Ansible SSH connectivity.
- Apache and MongoDB services.
- Gunicorn application service.
- MongoDB connectivity.
- Public HTTP response.
- Login and application functionality.

The cleaned repository version still requires an independent fresh-deployment test.

## Cleanup

Review the Terraform destruction plan before removing resources:

```bash
cd terraform
terraform destroy
```

Be aware that AWS resources can incur charges while running.

## Author

Aniket Kumar Singh
