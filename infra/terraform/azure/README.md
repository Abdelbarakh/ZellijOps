# Optional Azure networking lab
This Terraform root defines a resource group, isolated virtual network and workload subnet. It does not create an AKS cluster, VM or public IP. No cloud resources have been provisioned.

After installing Terraform: run `terraform init -backend=false`, `terraform fmt -check`, `terraform validate`. To plan in your own subscription, authenticate using Azure CLI, set `TF_VAR_subscription_id` privately, then run `terraform plan`. Only apply after reviewing costs, permissions and the plan. Destroy lab resources when finished. Do not commit credentials, plans, or state. CI validates configuration only; never applies.
