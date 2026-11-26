output "host_pool_id" {
  value = azurerm_virtual_desktop_host_pool.this.id
}

output "profile_share_path" {
  value = "\\\\${azurerm_storage_account.profiles.name}.file.core.windows.net\\profiles"
}
