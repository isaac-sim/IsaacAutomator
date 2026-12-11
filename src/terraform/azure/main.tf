# Configure the Azure provider
terraform {
  required_version = ">= 1.3.5"
  backend "local" {}

  # capped at the last releases before 2026-12-05 (HashiCorp security bulletin HCSEC-2026-64)
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 2.99, <= 2.99.0"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "<= 4.4.2"
    }
  }
}

provider "azurerm" {
  features {
    resource_group {
      prevent_deletion_if_contains_resources = true
    }

    virtual_machine {
      delete_os_disk_on_deletion     = true
      graceful_shutdown              = false
      skip_shutdown_and_force_delete = false
    }
  }
}

module "common" {
  source              = "./common"
  prefix              = "${var.prefix}.${var.deployment_name}"
  region              = var.region
  resource_group_name = var.resource_group_name
}

module "isaac_workstation" {
  source      = "./isaac-workstation"
  count       = var.isaac_workstation_enabled ? 1 : 0
  prefix      = "${var.prefix}.${var.deployment_name}.isaac-workstation"
  rg          = module.common.rg
  subnet      = module.common.subnet
  ssh_key     = module.common.ssh_key
  vm_type     = var.isaac_workstation_instance_type
  from_image  = var.from_image
  ssh_port    = var.ssh_port
  os_username = var.os_username
}
