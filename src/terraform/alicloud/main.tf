terraform {
  required_version = ">= 1.3.5"
  backend "local" {}
  # capped at the last releases before 2026-12-05 (HashiCorp security bulletin HCSEC-2026-64)
  required_providers {
    tls = {
      source  = "hashicorp/tls"
      version = "<= 4.4.2"
    }
    alicloud = {
      source  = "hashicorp/alicloud"
      version = "<= 2.4.0"
    }
  }
}

provider "alicloud" {
  access_key = var.aliyun_access_key
  secret_key = var.aliyun_secret_key
  region     = var.region
}

module "common" {
  source = "./common"
  prefix = "${var.prefix}-${var.deployment_name}-common"
  region = var.region
}

module "isaac_workstation" {
  source         = "./ovkit"
  count          = var.isaac_workstation_enabled ? 1 : 0
  prefix         = "${var.prefix}-${var.deployment_name}-isaac-workstation"
  vswitch_netnum = 1
  ssh_port       = var.ssh_port
  vpc            = module.common.vpc
  key_pair       = module.common.key_pair
  instance_type  = var.isaac_workstation_instance_type
  resource_group = module.common.resource_group
  os_username    = var.os_username
}
