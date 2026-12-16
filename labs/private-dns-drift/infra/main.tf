resource "azurerm_private_dns_zone" "lab" {
  name                = "svc.internal"
  resource_group_name = azurerm_resource_group.lab.name
  tags                = { run = var.run_id }
}

output "zone_id" {
  value = azurerm_private_dns_zone.lab.id
}
