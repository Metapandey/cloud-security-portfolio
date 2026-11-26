resource "azurerm_management_group" "root" {
  count        = var.deploy_management_groups ? 1 : 0
  name         = var.prefix
  display_name = var.root_display_name
}

locals {
  # child name => [display name, parent key]
  mg_tree = {
    platform       = ["Platform", "root"]
    landingzones   = ["Landing Zones", "root"]
    sandbox        = ["Sandbox", "root"]
    decommissioned = ["Decommissioned", "root"]
  }
  mg_leaves = {
    identity     = ["Identity", "platform"]
    management   = ["Management", "platform"]
    connectivity = ["Connectivity", "platform"]
    corp         = ["Corp", "landingzones"]
    online       = ["Online", "landingzones"]
  }
}

resource "azurerm_management_group" "level1" {
  for_each                   = var.deploy_management_groups ? local.mg_tree : {}
  name                       = "${var.prefix}-${each.key}"
  display_name               = each.value[0]
  parent_management_group_id = azurerm_management_group.root[0].id
}

resource "azurerm_management_group" "level2" {
  for_each                   = var.deploy_management_groups ? local.mg_leaves : {}
  name                       = "${var.prefix}-${each.key}"
  display_name               = each.value[0]
  parent_management_group_id = azurerm_management_group.level1[each.value[1]].id
}
