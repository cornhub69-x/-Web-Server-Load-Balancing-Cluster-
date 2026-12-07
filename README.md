# Web Server Load Balancing Cluster — Windows Server 2022 NLB

> **Topic:** Study load balancing algorithms, investigate web server load balancing clusters, and set up and experiment with a 3-node Windows Server web load balancing cluster using the Microsoft Network Load Balancing (NLB) protocol.

---

## 1. Overview

This lab deploys and evaluates a **3-node Windows Server 2022 IIS 10.0 web cluster** using **Microsoft Network Load Balancing (NLB)** in **VMware Workstation Pro**, featuring:

- **Stateless Layer-4 distribution** via the NDIS intermediate kernel driver (`wlbs.sys`).
- **Dual-NIC segmentation** separating management traffic (`VMnet8 NAT`) from cluster traffic (`VMnet1 Host-Only`).
- **Least-privilege hardening:** NLB Port Rules restricted to `TCP 80` (`Affinity = None`) and `TCP 443` (`Affinity = Single`), synchronized SAN TLS 1.3 certificate across all nodes, and Windows Firewall blocking non-web ports on the Cluster VIP.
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
- **Operation Mode:** **Multicast** (`03-bf-c0-a8-83-64`) — keeps original NIC MACs and avoids VMware Unicast MAC spoofing issues.
- **Port Rules:** `TCP 80` (`Multiple`, `Equal`, `Affinity = None`) and `TCP 443` (`Multiple`, `Equal`, `Affinity = Single`).

---

## 3. Quick Setup Guide

> **VMware Network Prerequisite:** Open **Edit → Virtual Network Editor → Change Settings** and set `VMnet8 (NAT)` to `192.168.145.0/24` (Gateway `192.168.145.2`) and `VMnet1 (Host-Only)` to `192.168.131.0/24` (or replace `145` / `131` below with your local VMware subnet prefixes).

### Step 1 — Base VM Roles & Sysprep (on `Win2022-Base`)
```powershell
Install-WindowsFeature Web-Server, Web-Mgmt-Tools, NLB, RSAT-NLB
C:\Windows\System32\Sysprep\sysprep.exe /generalize /oobe /shutdown
```
Snapshot as **`Clean-Base`**, create Linked Clones `WEB01`–`WEB03` & `CLIENT01`, and rename each server (`Rename-Computer -NewName "WEB01" -Restart`).

### Step 2 — Dual-NIC IPs, Remote Mgmt & VIP Firewall (on `WEB01`, `WEB02`, `WEB03`)
```powershell
$n = 1  # Set 1=WEB01, 2=WEB02, 3=WEB03
Rename-NetAdapter Ethernet0 Mgmt; Rename-NetAdapter Ethernet1 NLB-Cluster
Set-NetIPInterface -InterfaceAlias Mgmt,NLB-Cluster -Dhcp Disabled; New-NetIPAddress -InterfaceAlias Mgmt -IPAddress "192.168.145.1$n" -PrefixLength 24 -DefaultGateway 192.168.145.2
New-NetIPAddress -InterfaceAlias NLB-Cluster -IPAddress "192.168.131.1$n" -PrefixLength 24
"192.168.145.11 WEB01","192.168.145.12 WEB02","192.168.145.13 WEB03","192.168.131.100 www.seccluster.local" | Add-Content C:\Windows\System32\drivers\etc\hosts
Set-ItemProperty HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System LocalAccountTokenFilterPolicy 1; Enable-PSRemoting -Force; Enable-NetFirewallRule -DisplayGroup "Windows Management Instrumentation (WMI)"
New-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" -Direction Inbound -Protocol TCP -LocalAddress 192.168.131.100 -LocalPort 1-79,81-442,444-65535 -RemoteAddress 192.168.131.1-192.168.131.10,192.168.131.14-192.168.131.99,192.168.131.101-192.168.131.254 -Action Block
```

### Step 3 — IIS Probe & Shared SAN TLS Certificate (on `WEB01`, then import PFX on `WEB02`–`WEB03`)
```powershell
Import-Module WebAdministration; $p = ConvertTo-SecureString "CertPass@2026!" -AsPlainText -Force
Set-Content C:\inetpub\wwwroot\whoami.txt $env:COMPUTERNAME -NoNewline
Set-Content C:\inetpub\wwwroot\index.html "<h1>IIS NLB Node: $env:COMPUTERNAME</h1>"
# On WEB01 (copy C:\seccluster.pfx to WEB02 & WEB03 and replace with: $c = Import-PfxCertificate C:\seccluster.pfx Cert:\LocalMachine\My -Password $p):
$c = New-SelfSignedCertificate -DnsName "www.seccluster.local" -CertStoreLocation Cert:\LocalMachine\My; Export-PfxCertificate $c C:\seccluster.pfx -Password $p | Out-Null
New-WebBinding -Name "Default Web Site" -Protocol https -Port 443; (Get-WebBinding -Port 443).AddSslCertificate($c.Thumbprint, "My")
```

### Step 4 — Create 3-Node Multicast NLB Cluster & Port Rules (on `WEB01`)
```powershell
New-NlbCluster -InterfaceName NLB-Cluster -ClusterName www.seccluster.local -ClusterPrimaryIP 192.168.131.100 -SubnetMask 255.255.255.0 -OperationMode Multicast
Get-NlbClusterPortRule | Remove-NlbClusterPortRule -Force
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 80  -EndPort 80  -Protocol Tcp -Mode Multiple -Affinity None
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 443 -EndPort 443 -Protocol Tcp -Mode Multiple -Affinity Single
"WEB02","WEB03" | % { Get-NlbCluster | Add-NlbClusterNode -NewNodeName $_ -NewNodeInterface NLB-Cluster }
nlb.exe query
```

### Step 5 — Verification & Experiment One-Liners
```powershell
arp -a 192.168.131.100                                                                                                         # Verify Multicast MAC 03-bf-c0-a8-83-64 (CLIENT01)
1..300 | % { (curl.exe -s -H "Connection: close" http://www.seccluster.local/whoami.txt).Trim() } | Group-Object               # Exp 1A: Equal distribution (CLIENT01)
Get-NlbCluster | Get-NlbClusterPortRule | ? StartPort -eq 80 | Set-NlbClusterPortRule -NewAffinity Single                      # Exp 1B: Switch Port 80 -> Single Affinity (WEB01)
Get-NlbClusterPortRule -HostName $env:COMPUTERNAME | ? StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -LoadWeight 50      # Exp 2: Set node weights 50/30/20 (restore via -Equal:$true)
Stop-NlbClusterNode -HostName WEB01 -Drain; Start-NlbClusterNode -HostName WEB01                                               # Exp 3 & 4: Zero-downtime Drainstop & Rejoin (WEB01)
Stop-Service W3SVC -Force                                                                                                      # Exp 6C: Layer-4 blind spot test (restore via Start-Service W3SVC)
```

---

## 4. Empirical Results Summary

| Experiment | Scenario | Observed Result |
| :--- | :--- | :--- |
| **Browser** | `http://` & `https://www.seccluster.local/` in Edge (`CLIENT01`) | Clean IIS verification page + trusted HTTPS padlock on port `443` |
| **Exp 1A** | Port 80, `Affinity = None`, Equal Weight (`300` reqs) | `WEB01 = 97 (32.3%)`, `WEB02 = 103 (34.3%)`, `WEB03 = 100 (33.3%)` — `0` errors |
| **Exp 1B** | Port 80, `Affinity = Single`, 1 client IP (`100` reqs) | `WEB03 = 100 (100.0%)` (deterministic per-IP pinning) |
| **Exp 2** | Node Load Weights `50 / 30 / 20` (`300` reqs) | `WEB01 = 163 (54.3%)`, `WEB02 = 73 (24.3%)`, `WEB03 = 64 (21.3%)` |
| **Exp 3** | Graceful `Drainstop` on `WEB01` (`120` reqs) | `WEB02 = 58 (48.3%)`, `WEB03 = 62 (51.7%)`, **`0` errors (100% uptime)** |
| **Exp 4** | `WEB01` Rejoin & Event Log (`120` reqs) | Converged in ~5 s (`Event ID 29`), 3-node balance restored |
| **Exp 5 & 6A** | Shared TLS 1.3 & VIP Port Surface (`192.168.131.100`) | `TLSv1.3 / Aes256` identical cert; `80, 443 OPEN`, `135, 445, 3389, 5985 BLOCKED` |
| **Exp 6B** | Concurrent Offload (`240` reqs, `c = 24`) | `2,856.2 RPS`, `0` errors (`WEB01 = 80`, `WEB02 = 83`, `WEB03 = 77`) |
| **Exp 6C** | Layer-4 Blind Spot (`W3SVC` Stopped on `WEB01`, `90` reqs) | NLB stayed `Converged (1, 2, 3)` → **`27 / 90 (30.0%)` `CONN_FAILED`** |
