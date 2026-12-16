resource "azurerm_resource_group" "lab" {
  name     = "rg-${local.name}"
  location = "eastus"
}

output "group_id" {
  value = azurerm_resource_group.lab.id
}
