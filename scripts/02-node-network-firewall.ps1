param(
  [Parameter(Mandatory=$true)]
  [ValidateRange(1,3)]
  [int]$NodeNum
)

# Example: .\02-node-network-firewall.ps1 -NodeNum 1
$MgmtIP = "192.168.145.$(10 + $NodeNum)"
$NlbIP  = "192.168.131.$(10 + $NodeNum)"

# Auto-detect & rename NICs after Sysprep (VMnet8 DHCP=192.168.145.x -> Mgmt; VMnet1 DHCP=192.168.131.x -> NLB-Cluster)
if (-not (Get-NetAdapter -Name "Mgmt" -ErrorAction SilentlyContinue)) {
  $mgmtNic = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -like "192.168.145.*" } | Select-Object -First 1
  if ($mgmtNic) { Rename-NetAdapter -Name $mgmtNic.InterfaceAlias -NewName "Mgmt" }
}
if (-not (Get-NetAdapter -Name "NLB-Cluster" -ErrorAction SilentlyContinue)) {
  $nlbNic = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -like "192.168.131.*" } | Select-Object -First 1
  if ($nlbNic) { Rename-NetAdapter -Name $nlbNic.InterfaceAlias -NewName "NLB-Cluster" }
}
# Fallback if DHCP hasn't assigned yet
if (-not (Get-NetAdapter -Name "Mgmt" -ErrorAction SilentlyContinue)) {
  $eth0 = Get-NetAdapter -Name "Ethernet0" -ErrorAction SilentlyContinue
  if ($eth0) { Rename-NetAdapter -Name "Ethernet0" -NewName "Mgmt" }
}
if (-not (Get-NetAdapter -Name "NLB-Cluster" -ErrorAction SilentlyContinue)) {
  $eth1 = Get-NetAdapter -Name "Ethernet1" -ErrorAction SilentlyContinue
  if ($eth1) { Rename-NetAdapter -Name "Ethernet1" -NewName "NLB-Cluster" }
}

Set-NetConnectionProfile -InterfaceAlias "Mgmt"        -NetworkCategory Private
Set-NetConnectionProfile -InterfaceAlias "NLB-Cluster" -NetworkCategory Private

# NIC 1 (Mgmt - VMnet8 NAT, WITH Default Gateway)
Get-NetIPAddress -InterfaceAlias "Mgmt" -AddressFamily IPv4 -ErrorAction SilentlyContinue | Remove-NetIPAddress -Confirm:$false
Get-NetRoute -InterfaceAlias "Mgmt" -DestinationPrefix "0.0.0.0/0" -ErrorAction SilentlyContinue | Remove-NetRoute -Confirm:$false
New-NetIPAddress -InterfaceAlias "Mgmt" -IPAddress $MgmtIP -PrefixLength 24 -DefaultGateway "192.168.145.2"
Set-DnsClientServerAddress -InterfaceAlias "Mgmt" -ServerAddresses ("192.168.145.2","8.8.8.8")

# NIC 2 (NLB-Cluster - VMnet1 Host-Only, NO Default Gateway)
Get-NetIPAddress -InterfaceAlias "NLB-Cluster" -AddressFamily IPv4 -ErrorAction SilentlyContinue | Remove-NetIPAddress -Confirm:$false
New-NetIPAddress -InterfaceAlias "NLB-Cluster" -IPAddress $NlbIP -PrefixLength 24
Set-DnsClientServerAddress -InterfaceAlias "NLB-Cluster" -ResetServerAddresses

# Hosts entries
$hostsPath = "C:\Windows\System32\drivers\etc\hosts"
$entries = @"

# === NLB Lab Cluster ===
192.168.145.11  WEB01
192.168.145.12  WEB02
192.168.145.13  WEB03
192.168.131.100 www.seccluster.local
"@
if (-not (Select-String -Path $hostsPath -Pattern "www.seccluster.local" -Quiet)) {
  Add-Content -Path $hostsPath -Value $entries
}

# Workgroup remote management for NLB Manager / PowerShell
Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" `
  -Name "LocalAccountTokenFilterPolicy" -Value 1 -Type DWord
Enable-PSRemoting -Force -SkipNetworkProfileCheck
Set-Item WSMan:\localhost\Client\TrustedHosts -Value "WEB01,WEB02,WEB03,192.168.145.*" -Force

# Firewall Hardening (Least-Privilege VIP Isolation + Internal Cluster WMI/RPC Mgmt)
$trustedMgmt = @("192.168.145.0/24","192.168.131.11","192.168.131.12","192.168.131.13","192.168.131.100")
if (-not (Get-NetFirewallRule -DisplayName "NLB-Allow-HTTP-HTTPS" -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName "NLB-Allow-HTTP-HTTPS" -Direction Inbound -Protocol TCP -LocalPort 80,443 -Action Allow -Profile Any | Out-Null
}
if (-not (Get-NetFirewallRule -DisplayName "NLB-Allow-ICMPv4" -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName "NLB-Allow-ICMPv4" -Direction Inbound -Protocol ICMPv4 -IcmpType 8 -Action Allow -Profile Any | Out-Null
}
Get-NetFirewallRule -DisplayName "NLB-Internal-Cluster-Mgmt" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName "NLB-Internal-Cluster-Mgmt" -Direction Inbound -Protocol TCP `
  -RemoteAddress $trustedMgmt -Action Allow -Profile Any | Out-Null

Get-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" -Direction Inbound -Protocol TCP `
  -LocalAddress "192.168.131.100" -LocalPort @("1-79","81-442","444-65535") `
  -RemoteAddress @("192.168.131.1-192.168.131.10","192.168.131.14-192.168.131.99","192.168.131.101-192.168.131.254") `
  -Action Block -Profile Any | Out-Null

Enable-NetFirewallRule -DisplayGroup "Windows Management Instrumentation (WMI)"
Set-NetFirewallRule -DisplayGroup "Windows Management Instrumentation (WMI)" -RemoteAddress $trustedMgmt -Profile Any -Enabled True
Enable-NetFirewallRule -DisplayGroup "Remote Desktop"
Set-NetFirewallRule -DisplayGroup "Remote Desktop" -RemoteAddress 192.168.145.0/24 -Profile Any

Write-Host "Configured WEB0$NodeNum -> Mgmt: $MgmtIP | NLB-Cluster: $NlbIP (VIP Hardening Active)" -ForegroundColor Green
