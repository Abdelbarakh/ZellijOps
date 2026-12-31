variable "subscription_id" {
  type        = string
  description = "Your Azure subscription UUID; supplied at runtime."
  sensitive   = true
}
variable "resource_group_name" {
  type    = string
  default = "rg-zellijops-lab"
}
variable "location" {
  type    = string
  default = "germanywestcentral"
}
