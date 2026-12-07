param(
  [switch]$IncludeWeb03
)

# Run as Administrator on WEB01
$ConfirmPreference = 'None'

New-NlbCluster -InterfaceName "NLB-Cluster" `
  -ClusterPrimaryIP 192.168.131.100 `
  -SubnetMask 255.255.255.0 `
  -ClusterName "www.seccluster.local" `
  -OperationMode Multicast

Start-Sleep -Seconds 10
Get-NlbCluster | Add-NlbClusterNode -NewNodeName "WEB02" -NewNodeInterface "NLB-Cluster"
if ($IncludeWeb03) {
  Start-Sleep -Seconds 8
  Get-NlbCluster | Add-NlbClusterNode -NewNodeName "WEB03" -NewNodeInterface "NLB-Cluster"
}

# Remove default 0-65535 rule and expose ONLY HTTP (80, Affinity=None) & HTTPS (443, Affinity=Single)
Start-Sleep -Seconds 8
Get-NlbClusterPortRule | ForEach-Object { if ($_) { Remove-NlbClusterPortRule -InputObject $_ -Force } }
Start-Sleep -Seconds 4
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 80  -EndPort 80  -Protocol Tcp -Mode Multiple -Affinity None
Start-Sleep -Seconds 4
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 443 -EndPort 443 -Protocol Tcp -Mode Multiple -Affinity Single

# Also block non-web TCP ports targeting VIP 192.168.131.100 via Windows Defender Firewall (run on each node)
Get-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" `
  -Direction Inbound -Action Block -Profile Any `
  -LocalAddress "192.168.131.100" -Protocol TCP `
  -LocalPort @("1-79","81-442","444-65535") | Out-Null

Start-Sleep -Seconds 8
nlb.exe query
nlb.exe params | Select-String -Context 0,5 "NumberOfRules"

# Helpful Experiment Commands (Windows Server 2022 verified syntax):
# - Switch Port 80 to Single Affinity:
#     Get-NlbClusterPortRule | Where-Object StartPort -eq 80 | Set-NlbClusterPortRule -NewAffinity Single
# - Set Unequal Weights 50 / 30 / 20 on Port 80:
#     Get-NlbClusterPortRule -HostName WEB01 | Where-Object StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -LoadWeight 50
#     Get-NlbClusterPortRule -HostName WEB02 | Where-Object StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -LoadWeight 30
#     Get-NlbClusterPortRule -HostName WEB03 | Where-Object StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -LoadWeight 20
# - Restore Equal Load on Port 80:
#     Get-NlbClusterPortRule -HostName WEB01 | Where-Object StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -Equal:$true
# - Graceful Maintenance Drainstop & Rejoin:
#     Stop-NlbClusterNode -HostName "WEB01" -Drain
#     Start-NlbClusterNode -HostName "WEB01"
