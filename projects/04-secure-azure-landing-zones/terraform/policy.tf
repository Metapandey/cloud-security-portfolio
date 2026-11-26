locals {
  builtin = {
    allowed_locations = "e56962a6-4747-49cd-b67b-bf8b01975c4c"
    require_tag       = "871b6d14-10aa-478d-b590-94f262ecfa99"
    secure_transfer   = "404c3081-a854-4457-ae30-26a93ef643f9"
    storage_network   = "34c877ad-507e-4c82-993e-3452a6e0ad3c"
    nic_public_ip     = "83a86a26-fd1f-447c-b59d-e51f44264114"
    subnet_nsg        = "e71308d3-144b-4262-b144-efdc3cc90517"
  }
  builtin_prefix = "/providers/Microsoft.Authorization/policyDefinitions/"
}

resource "azurerm_management_group_policy_set_definition" "baseline" {
  count               = var.deploy_management_groups ? 1 : 0
  name                = "lz-security-baseline"
  policy_type         = "Custom"
  display_name        = "Landing zone security baseline"
  description         = "Location, tagging, encryption in transit and network exposure checks applied to every landing zone."
  management_group_id = azurerm_management_group.root[0].id
  metadata            = jsonencode({ category = "Security", version = "1.0.0" })

  parameters = jsonencode({
    allowedLocations = { type = "Array", metadata = { displayName = "Allowed locations" } }
    requiredTagName  = { type = "String", metadata = { displayName = "Required tag name" } }
  })

  policy_definition_reference {
    reference_id         = "allowed-locations"
    policy_definition_id = "${local.builtin_prefix}${local.builtin.allowed_locations}"
    parameter_values     = jsonencode({ listOfAllowedLocations = { value = "[parameters('allowedLocations')]" } })
  }

  policy_definition_reference {
    reference_id         = "require-tag"
    policy_definition_id = "${local.builtin_prefix}${local.builtin.require_tag}"
    parameter_values     = jsonencode({ tagName = { value = "[parameters('requiredTagName')]" } })
  }

  policy_definition_reference {
    reference_id         = "storage-secure-transfer"
    policy_definition_id = "${local.builtin_prefix}${local.builtin.secure_transfer}"
  }

  policy_definition_reference {
    reference_id         = "storage-restrict-network"
    policy_definition_id = "${local.builtin_prefix}${local.builtin.storage_network}"
  }

  policy_definition_reference {
    reference_id         = "nic-no-public-ip"
    policy_definition_id = "${local.builtin_prefix}${local.builtin.nic_public_ip}"
  }

  policy_definition_reference {
    reference_id         = "subnet-requires-nsg"
    policy_definition_id = "${local.builtin_prefix}${local.builtin.subnet_nsg}"
  }
}

resource "azurerm_management_group_policy_assignment" "baseline" {
  count                = var.deploy_management_groups ? 1 : 0
  name                 = "lz-baseline"
  display_name         = "Landing zone security baseline"
  management_group_id  = azurerm_management_group.root[0].id
  policy_definition_id = azurerm_management_group_policy_set_definition.baseline[0].id
  enforce              = var.policy_enforce

  parameters = jsonencode({
    allowedLocations = { value = var.allowed_locations }
    requiredTagName  = { value = var.required_tag_name }
  })
}

# Regulatory initiatives are for compliance reporting only, so they never enforce.
resource "azurerm_management_group_policy_assignment" "regulatory" {
  for_each             = var.deploy_management_groups ? toset(var.regulatory_initiative_ids) : toset([])
  name                 = "reg-${substr(md5(each.value), 0, 8)}"
  display_name         = "Regulatory initiative ${basename(each.value)}"
  management_group_id  = azurerm_management_group.root[0].id
  policy_definition_id = each.value
  enforce              = false
}
