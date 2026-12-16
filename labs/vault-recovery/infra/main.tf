resource "azurerm_resource_group" "lab" {
  name     = "rg-${local.name}"
  location = "eastus"
}

output "group_id" {
  value = azurerm_resource_group.lab.id
}

resource "azurerm_resource_group_template_deployment" "foundation" {
  name                = local.name
  resource_group_name = azurerm_resource_group.lab.name
  deployment_mode     = "Incremental"
  template_content = jsonencode({
    "$schema"      = "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#"
    contentVersion = "1.0.0.0"
    resources = [{
      type       = "Microsoft.KeyVault/vaults"
      apiVersion = "2023-07-01"
      name       = local.name
      location   = azurerm_resource_group.lab.location
      properties = {
        tenantId         = "00000000-0000-0000-0000-000000000002"
        sku              = { family = "A", name = "standard" }
        accessPolicies   = []
        enableSoftDelete = true
      }
    }]
  })
}

output "vault" {
  value = azurerm_resource_group_template_deployment.foundation.name
}
