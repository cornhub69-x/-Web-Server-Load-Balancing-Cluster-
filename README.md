# Web Server Load Balancing Cluster — Windows Server 2022 NLB

> **Topic:** Study load balancing algorithms, investigate web server load balancing clusters, and set up and experiment with a 3-node Windows Server web load balancing cluster using the Microsoft Network Load Balancing (NLB) protocol.

---

## 1. Overview

This lab deploys and evaluates a **3-node Windows Server 2022 IIS 10.0 web cluster** using **Microsoft Network Load Balancing (NLB)** in **VMware Workstation Pro**, featuring:

- **Stateless Layer-4 distribution** via the NDIS intermediate kernel driver (`wlbs.sys`).
- **Dual-NIC segmentation** separating management traffic (`VMnet8 NAT`) from cluster traffic (`VMnet1 Host-Only`).
- **Least-privilege hardening:** NLB Port Rules restricted to `TCP 80` (`Affinity = None`) and `TCP 443` (`Affinity = Single`), synchronized SAN TLS 1.3 certificate across all nodes, and Windows Defender Firewall blocking non-web ports on the Cluster VIP.
- **Empirical tests:** Client Affinity (`None` vs. `Single`), weighted balancing (`50 / 30 / 20`), zero-downtime `Drainstop`, convergence rejoin (`Event ID 29`), TLS 1.3 & VIP port filtering, throughput offload, and the Layer-4 application health-check blind spot.

---

## 2. Virtual Machine & Dual-NIC Architecture

Build one Golden Base VM (`Win2022-Base`, Windows Server 2022 Standard Desktop Experience + VMware Tools), generalize with `Sysprep`, snapshot as `Clean-Base`, and spawn **3 Linked Clones** (`WEB01`–`WEB03`) plus an external client (`CLIENT01`).

| VM Name | Role / Priority | Hardware | NIC 1 (`Mgmt` — `VMnet8 NAT`) | NIC 2 (`NLB-Cluster` — `VMnet1`) | Shared VIP |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`WEB01`** | Node 1 (**Default**, Priority `1`) | `2 vCPU / 2 GB / 40 GB` | `192.168.145.11/24` (GW `.2`) | `192.168.131.11/24` *(No GW)* | `192.168.131.100/24` |
| **`WEB02`** | Node 2 (Priority `2`) | `2 vCPU / 2 GB / 40 GB` | `192.168.145.12/24` (GW `.2`) | `192.168.131.12/24` *(No GW)* | `192.168.131.100/24` |
| **`WEB03`** | Node 3 (Priority `3`) | `2 vCPU / 2 GB / 40 GB` | `192.168.145.13/24` (GW `.2`) | `192.168.131.13/24` *(No GW)* | `192.168.131.100/24` |
| **`CLIENT01`** | External Client (Edge + `curl`) | `2 vCPU / 2 GB / 40 GB` | *(Not attached)* | `192.168.131.50/24` *(No GW)* | Targets `.100` |

- **Cluster FQDN / VIP:** `www.seccluster.local` → `192.168.131.100/24`
- **Operation Mode:** **Multicast** (`03-bf-c0-a8-83-64`) — preserves original NIC MACs and avoids VMware Unicast MAC spoofing conflicts.
- **Port Rules:** `TCP 80` (`Multiple`, `Equal`, `Affinity = None`) and `TCP 443` (`Multiple`, `Equal`, `Affinity = Single`).

---

## 3. Quick Setup & Deployment Guide

> **VMware Network Prerequisite:** Open **Edit → Virtual Network Editor → Change Settings** and set `VMnet8 (NAT)` to `192.168.145.0/24` (Gateway `192.168.145.2`) and `VMnet1 (Host-Only)` to `192.168.131.0/24` (or replace `145` / `131` below with your local VMware subnet prefixes).

### Step 1 — Base VM Roles, VMware Tools & Sysprep (on `Win2022-Base`)
Install **VMware Tools** (`VM → Install VMware Tools` → run `setup64.exe`), then install IIS/NLB features and generalize the image:
```powershell
Install-WindowsFeature Web-Server, Web-Http-Logging, Web-Filtering, Web-Mgmt-Tools, NLB, RSAT-NLB
C:\Windows\System32\Sysprep\sysprep.exe /generalize /oobe /shutdown
```
Snapshot as **`Clean-Base`**, create Linked Clones `WEB01`–`WEB03` (2 NICs: `VMnet8 NAT` + `VMnet1 Host-Only`) and `CLIENT01` (1 NIC: `VMnet1 Host-Only`), and rename each VM (`Rename-Computer -NewName "WEB01" -Restart`).

### Step 2 — Dual-NIC IPs, Remote Management & VIP Firewall (on `WEB01`, `WEB02`, `WEB03`)
```powershell
$n = 1  # Set 1=WEB01, 2=WEB02, 3=WEB03
Rename-NetAdapter Ethernet0 Mgmt; Rename-NetAdapter Ethernet1 NLB-Cluster
Set-NetIPInterface -InterfaceAlias Mgmt,NLB-Cluster -Dhcp Disabled
New-NetIPAddress -InterfaceAlias Mgmt -IPAddress "192.168.145.1$n" -PrefixLength 24 -DefaultGateway 192.168.145.2
New-NetIPAddress -InterfaceAlias NLB-Cluster -IPAddress "192.168.131.1$n" -PrefixLength 24
"192.168.145.11 WEB01","192.168.145.12 WEB02","192.168.145.13 WEB03","192.168.131.100 www.seccluster.local" | Add-Content C:\Windows\System32\drivers\etc\hosts
Set-ItemProperty HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System LocalAccountTokenFilterPolicy 1
Enable-PSRemoting -Force -SkipNetworkProfileCheck; Set-Item WSMan:\localhost\Client\TrustedHosts "WEB01,WEB02,WEB03,192.168.145.*" -Force
$trusted = @("192.168.145.0/24","192.168.131.11","192.168.131.12","192.168.131.13","192.168.131.100")
Enable-NetFirewallRule -DisplayGroup "Windows Management Instrumentation (WMI)"; Set-NetFirewallRule -DisplayGroup "Windows Management Instrumentation (WMI)" -RemoteAddress $trusted -Profile Any
New-NetFirewallRule -DisplayName "NLB-Allow-HTTP-HTTPS" -Direction Inbound -Protocol TCP -LocalPort 80,443 -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "NLB-Allow-ICMPv4" -Direction Inbound -Protocol ICMPv4 -IcmpType 8 -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "NLB-Internal-Cluster-Mgmt" -Direction Inbound -Protocol TCP -RemoteAddress $trusted -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" -Direction Inbound -Protocol TCP -LocalAddress 192.168.131.100 -LocalPort 1-79,81-442,444-65535 -RemoteAddress 192.168.131.1-192.168.131.10,192.168.131.14-192.168.131.99,192.168.131.101-192.168.131.254 -Action Block -Profile Any
```

### Step 3 — IIS Web Page, Custom Headers & Shared SAN TLS Certificate (on `WEB01`–`WEB03`)
```powershell
Import-Module WebAdministration; New-Item -ItemType Directory C:\NLB-Cert -Force | Out-Null
$p = ConvertTo-SecureString "CertPass@2026!" -AsPlainText -Force
$ip = (Get-NetIPAddress -InterfaceAlias NLB-Cluster -AddressFamily IPv4 | ? IPAddress -ne "192.168.131.100" | Select -First 1).IPAddress
$mip = (Get-NetIPAddress -InterfaceAlias Mgmt -AddressFamily IPv4 | Select -First 1).IPAddress
$pri = $ip.Split('.')[-1] - 10
Set-Content C:\inetpub\wwwroot\whoami.txt $env:COMPUTERNAME -NoNewline -Encoding ASCII
Set-Content C:\inetpub\wwwroot\index.html "<!DOCTYPE html><html><head><meta charset='utf-8'><title>$env:COMPUTERNAME - IIS NLB Test</title></head><body><h1>Welcome to IIS Web Server - $env:COMPUTERNAME</h1><hr><p><b>Server Hostname:</b> $env:COMPUTERNAME</p><p><b>Dedicated IP (Cluster NIC):</b> $ip</p><p><b>Management IP:</b> $mip</p><p><b>Cluster Virtual IP:</b> 192.168.131.100 (www.seccluster.local)</p><p><b>Host Priority:</b> $pri</p></body></html>" -Encoding UTF8
Set-Content C:\inetpub\wwwroot\web.config "<?xml version='1.0' encoding='UTF-8'?><configuration><system.webServer><httpProtocol><customHeaders><add name='X-Cluster-Node' value='$env:COMPUTERNAME'/><add name='Cache-Control' value='no-store, no-cache, must-revalidate, max-age=0'/></customHeaders></httpProtocol></system.webServer></configuration>" -Encoding UTF8
# Generate SAN cert on WEB01 (copy C:\NLB-Cert\seccluster.pfx to WEB02 & WEB03 before running this block on peers):
if ($env:COMPUTERNAME -eq "WEB01" -and -not (Test-Path C:\NLB-Cert\seccluster.pfx)) {
  $c = New-SelfSignedCertificate -Subject "CN=www.seccluster.local" -TextExtension @("2.5.29.17={text}dns=www.seccluster.local&ipaddress=192.168.131.100") -KeyAlgorithm RSA -KeyLength 2048 -HashAlgorithm SHA256 -NotAfter (Get-Date).AddYears(2) -CertStoreLocation Cert:\LocalMachine\My
  Export-PfxCertificate -Cert $c -FilePath C:\NLB-Cert\seccluster.pfx -Password $p | Out-Null
  Export-Certificate -Cert $c -FilePath C:\NLB-Cert\seccluster.cer | Out-Null
} else {
  $c = Import-PfxCertificate -FilePath C:\NLB-Cert\seccluster.pfx -CertStoreLocation Cert:\LocalMachine\My -Password $p -Exportable
}
if (-not (Get-WebBinding -Name "Default Web Site" -Protocol https -Port 443)) { New-WebBinding -Name "Default Web Site" -Protocol https -Port 443 | Out-Null }
(Get-WebBinding -Name "Default Web Site" -Protocol https -Port 443).AddSslCertificate($c.Thumbprint, "My")
```

### Step 4 — Create 3-Node Multicast NLB Cluster & Port Rules (Run on `WEB01`)
```powershell
New-NlbCluster -InterfaceName NLB-Cluster -ClusterName www.seccluster.local -ClusterPrimaryIP 192.168.131.100 -SubnetMask 255.255.255.0 -OperationMode Multicast
Start-Sleep 5
Get-NlbClusterPortRule | Remove-NlbClusterPortRule -Force
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 80  -EndPort 80  -Protocol Tcp -Affinity None
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 443 -EndPort 443 -Protocol Tcp -Affinity Single
Set-NlbClusterPortRule -InterfaceName NLB-Cluster -Port 80  -NewAffinity None
Set-NlbClusterPortRule -InterfaceName NLB-Cluster -Port 443 -NewAffinity Single
Get-NlbCluster | Add-NlbClusterNode -NewNodeName WEB02 -NewNodeInterface NLB-Cluster
Get-NlbCluster | Add-NlbClusterNode -NewNodeName WEB03 -NewNodeInterface NLB-Cluster
nlb.exe query; nlb.exe params | Select-String "80    80|443   443"
```

### Step 5 — External Client Setup (Run on `CLIENT01`)
```powershell
Set-NetIPInterface -InterfaceAlias Ethernet0 -Dhcp Disabled
New-NetIPAddress -InterfaceAlias Ethernet0 -IPAddress 192.168.131.50 -PrefixLength 24
Add-Content C:\Windows\System32\drivers\etc\hosts "`n192.168.131.100 www.seccluster.local"
# Copy seccluster.cer from WEB01 (C:\NLB-Cert\seccluster.cer) to CLIENT01 and trust as Root CA:
Import-Certificate -FilePath C:\seccluster.cer -CertStoreLocation Cert:\LocalMachine\Root
```

### Step 6 — Verification & Experiment Commands

**Run on `CLIENT01`** (verify Multicast MAC, equal load distribution, and VIP firewall filtering):
```powershell
# Verify Multicast MAC 03-bf-c0-a8-83-64 (ping first to populate ARP cache)
ping -n 1 192.168.131.100; arp -a 192.168.131.100

# Exp 1A: Equal distribution across 300 HTTP requests (Affinity = None)
1..300 | % { (curl.exe -s -H "Connection: close" http://www.seccluster.local/whoami.txt).Trim() } | Group-Object | Format-Table Name, Count -AutoSize

# Exp 6A: Verify VIP TCP port surface (80 & 443 OPEN; 135, 445, 3389, 5985 BLOCKED)
@(80,443,135,445,3389,5985) | % { $t=New-Object Net.Sockets.TcpClient; $ok=$t.BeginConnect("192.168.131.100",$_,$null,$null).AsyncWaitHandle.WaitOne(700); "${_}: $(if($ok -and $t.Connected){'OPEN'}else{'BLOCKED'})"; $t.Close() }
```

**Run on `WEB01`** (control cluster state, then re-run the `curl` test on **`CLIENT01`** after each experiment):
```powershell
# Exp 1B: Switch Port 80 to Single Affinity (restore via -NewAffinity None)
Set-NlbClusterPortRule -InterfaceName NLB-Cluster -Port 80 -NewAffinity Single

# Exp 3 & 4: Zero-downtime Drainstop on WEB01, then rejoin cluster
Stop-NlbClusterNode -HostName WEB01 -Drain
Start-NlbClusterNode -HostName WEB01

# Exp 6C: Layer-4 blind spot test — stop IIS while Windows stays online (restore via Start-Service W3SVC)
Stop-Service W3SVC -Force
Start-Service W3SVC
```

**Run on each respective node (`WEB01`, `WEB02`, `WEB03`)** for **Exp 2 (Weighted Load 50 / 30 / 20)**:
```powershell
# Set LoadWeight to 50 on WEB01, 30 on WEB02, 20 on WEB03 (then test 300 requests on CLIENT01)
Get-NlbClusterPortRule -HostName $env:COMPUTERNAME | ? StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -LoadWeight 50
# Restore Equal weight on all 3 nodes after testing:
Get-NlbClusterPortRule -HostName $env:COMPUTERNAME | ? StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -Equal:$true
```

---

## 4. Empirical Results Summary

| Experiment | Scenario | Observed Result |
| :--- | :--- | :--- |
| **Browser** | `http://` & `https://www.seccluster.local/` in Edge (`CLIENT01`) | Minimal IIS node verification pages (`WEB02` HTTP, `WEB01` HTTPS) + trusted TLS padlock on port `443` |
| **Exp 1A** | Port 80, `Affinity = None`, Equal Weight (`300` reqs) | `WEB01 = 98 (32.7%)`, `WEB02 = 100 (33.3%)`, `WEB03 = 102 (34.0%)` — `0` errors |
| **Exp 1B** | Port 80, `Affinity = Single`, 1 client IP (`100` reqs) | `WEB03 = 100 (100.0%)` (deterministic per-IP pinning) |
| **Exp 2** | Node Load Weights `50 / 30 / 20` (`300` reqs) | `WEB01 = 152 (50.7%)`, `WEB02 = 91 (30.3%)`, `WEB03 = 57 (19.0%)` |
| **Exp 3** | Graceful `Drainstop` on `WEB01` (`120` reqs) | `WEB02 = 56 (46.7%)`, `WEB03 = 64 (53.3%)`, **`0` errors (100% uptime)** |
| **Exp 4** | `WEB01` Rejoin & Event Log (`120` reqs) | Converged in ~5 s (`Event ID 29`), `WEB01 = 37 (30.8%)`, `WEB02 = 41 (34.2%)`, `WEB03 = 42 (35.0%)` |
| **Exp 5 & 6A** | Shared TLS 1.3 & VIP Port Surface (`192.168.131.100`) | `TLSv1.3 / Aes256` identical cert; `80, 443 OPEN`, `135, 445, 3389, 5985 BLOCKED` |
| **Exp 6B** | Concurrent Offload (`240` reqs, `c = 24`) | `2,856.2 RPS`, `0` errors (`WEB01 = 80`, `WEB02 = 83`, `WEB03 = 77`) |
| **Exp 6C** | Layer-4 Blind Spot (`W3SVC` Stopped on `WEB01`, `90` reqs) | NLB stayed `Converged (1, 2, 3)` → **`26 / 90 (28.9%)` `CONN_FAILED`** |
