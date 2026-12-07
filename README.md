# Web Server Load Balancing Cluster — Windows Server 2022 NLB

> **Topic:** Study load balancing algorithms, investigate web server load balancing clusters, and set up and experiment with a 3-node Windows Server web load balancing cluster using the Microsoft Network Load Balancing (NLB) protocol.

---

## 1. Overview & Objectives

This laboratory project designs, deploys, and experimentally evaluates a **three-node Windows Server 2022 IIS 10.0 web cluster** powered by **Microsoft Network Load Balancing (NLB)** in **VMware Workstation Pro**. The setup demonstrates:

- Stateless Layer-4 distributed packet filtering via the NDIS intermediate kernel driver (`wlbs.sys`).
- Dual-NIC network segmentation separating out-of-band management traffic (`VMnet8`) from client cluster traffic (`VMnet1`).
- Least-privilege NLB Port Rules (`TCP 80` with `Affinity = None`, `TCP 443` with `Affinity = Single`), shared SAN TLS 1.3 certificates across all nodes, and host-based Windows Defender Firewall VIP isolation.
- Empirical testing of client affinity, weighted load balancing (`50 / 30 / 20`), zero-downtime `Drainstop` failover, automatic convergence rejoin (`Event ID 29`), VIP port surface filtering, concurrent throughput offload, and the Layer-4 application health-check blind spot.

---

## 2. Virtual Machine Specification & Dual-NIC Architecture

### 2.1. VM Build Workflow (Golden Base + Sysprep + Linked Clones)
1. Provision a single base VM (`Win2022-Base`) running **Windows Server 2022 Standard Evaluation (x64, Desktop Experience)** with **VMware Tools** installed.
2. Install required Windows roles (`Web-Server`, `Web-Http-Logging`, `Web-Filtering`, `Web-Mgmt-Tools`, `NLB`, `RSAT-NLB`).
3. Generalize the base image with `sysprep.exe /generalize /oobe /shutdown` to ensure unique Security Identifiers (SIDs) across all clones, then take a clean snapshot (`Clean-Base`).
4. Spawn three Linked Clones (`WEB01`, `WEB02`, `WEB03`) for the cluster plus one isolated external test client (`CLIENT01`).

### 2.2. Hardware Allocation & Dual-NIC IP Plan

Each cluster server uses two isolated virtual NICs to prevent asymmetric routing and restrict administrative services (WinRM, RDP, WMI, SMB) away from the client-facing Cluster Virtual IP (VIP):

| VM Name | Role / Host Priority | Hardware (`vCPU / RAM / Disk`) | NIC 1 (`Mgmt` — `VMnet8 NAT`) | NIC 2 (`NLB-Cluster` — `VMnet1 Host-Only`) | Shared Cluster VIP |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`WEB01`** | NLB Node 1 (**Default Host**, Priority `1`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.11/24` (GW `.2`) | `192.168.131.11/24` *(No GW)* | `192.168.131.100/24` |
| **`WEB02`** | NLB Node 2 (Priority `2`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.12/24` (GW `.2`) | `192.168.131.12/24` *(No GW)* | `192.168.131.100/24` |
| **`WEB03`** | NLB Node 3 (Priority `3`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.13/24` (GW `.2`) | `192.168.131.13/24` *(No GW)* | `192.168.131.100/24` |
| **`CLIENT01`** | External Test Client (Edge + `curl`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | *(Not attached)* | `192.168.131.50/24` *(No GW)* | Targets `.100` |

### 2.3. NLB, TLS & Firewall Hardening Parameters

- **Cluster FQDN / VIP:** `www.seccluster.local` → `192.168.131.100/24`
- **Cluster Operation Mode:** **Multicast** (`03-bf-c0-a8-83-64`) — preserves each NIC's factory MAC address, allows native inter-node communication, and avoids Unicast MAC spoofing conflicts on VMware virtual switches.
- **Configured Port Rules (default `0–65535` catch-all rule removed):**
  - `TCP 80` (HTTP): Filtering Mode `Multiple`, Weight `Equal` (also tested at `50 / 30 / 20`), Affinity `None`.
  - `TCP 443` (HTTPS): Filtering Mode `Multiple`, Weight `Equal`, Affinity `Single` (preserves TLS session resumption per client IP).
- **Shared SAN TLS Certificate:** 2048-bit RSA / SHA-256 (`CN=www.seccluster.local`, SAN `DNS=www.seccluster.local, IP=192.168.131.100`), exported as PKCS#12 and bound identically to IIS HTTPS `:443` on all 3 nodes (`TLSv1.3 / TLS_AES_256_GCM_SHA384`).
- **Windows Defender Firewall VIP Isolation:**
  - `NLB-Allow-HTTP-HTTPS`: Allows inbound `TCP 80, 443`.
  - `NLB-Allow-ICMPv4`: Allows diagnostic ICMP echo requests.
  - `NLB-Internal-Cluster-Mgmt`: Restricts WMI/RPC management to `192.168.145.0/24` and peer cluster IPs (`.11, .12, .13, .100`).
  - `NLB-VIP-Block-NonWeb`: Explicitly blocks external inbound TCP traffic on ports `1–79, 81–442, 444–65535` targeting VIP `192.168.131.100` (blocking `135/RPC`, `445/SMB`, `3389/RDP`, `5985/WinRM`).

---

## 3. Step-by-Step Setup & Configuration Guide

### Step 1: Prepare the Golden Base VM & Create Linked Clones
Run in an elevated PowerShell session on `Win2022-Base`:

```powershell
# 1. Install IIS 10.0, NLB kernel driver, and NLB Manager tools
Install-WindowsFeature Web-Server, Web-Http-Logging, Web-Filtering, Web-Mgmt-Tools, NLB, RSAT-NLB

# 2. Generalize OS to guarantee unique SIDs across clones
C:\Windows\System32\Sysprep\sysprep.exe /generalize /oobe /shutdown
```

After shutdown, take a VMware snapshot named **`Clean-Base`** and create three Linked Clones (`WEB01`, `WEB02`, `WEB03`) plus an external client (`CLIENT01`).

### Step 2: Configure Hostname, Dual-NIC Segmentation & VIP Firewall Hardening
Rename each node (`Rename-Computer -NewName "WEB01" -Restart`, repeat for `WEB02` and `WEB03`), then run the following on each node (adjust `$NodeNum = 1, 2, 3`):

```powershell
$NodeNum = 1  # Set 1 for WEB01, 2 for WEB02, 3 for WEB03
$MgmtIP  = "192.168.145.$(10 + $NodeNum)"
$NlbIP   = "192.168.131.$(10 + $NodeNum)"

# Rename adapters and set Private network profile
Rename-NetAdapter -Name "Ethernet0" -NewName "Mgmt"
Rename-NetAdapter -Name "Ethernet1" -NewName "NLB-Cluster"
Set-NetConnectionProfile -InterfaceAlias "Mgmt","NLB-Cluster" -NetworkCategory Private

# NIC 1: Management plane (VMnet8 NAT, WITH Default Gateway)
New-NetIPAddress -InterfaceAlias "Mgmt" -IPAddress $MgmtIP -PrefixLength 24 -DefaultGateway "192.168.145.2"
Set-DnsClientServerAddress -InterfaceAlias "Mgmt" -ServerAddresses ("192.168.145.2","8.8.8.8")

# NIC 2: Cluster plane (VMnet1 Host-Only, NO Default Gateway)
New-NetIPAddress -InterfaceAlias "NLB-Cluster" -IPAddress $NlbIP -PrefixLength 24

# Local hosts resolution for workgroup cluster management
Add-Content -Path "C:\Windows\System32\drivers\etc\hosts" -Value @"

192.168.145.11  WEB01
192.168.145.12  WEB02
192.168.145.13  WEB03
192.168.131.100 www.seccluster.local
"@

# Enable workgroup remote management (WinRM / WMI)
Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" `
  -Name "LocalAccountTokenFilterPolicy" -Value 1 -Type DWord
Enable-PSRemoting -Force -SkipNetworkProfileCheck
Set-Item WSMan:\localhost\Client\TrustedHosts -Value "WEB01,WEB02,WEB03,192.168.145.*" -Force

# Least-privilege VIP firewall hardening
$trusted = @("192.168.145.0/24","192.168.131.11","192.168.131.12","192.168.131.13","192.168.131.100")
New-NetFirewallRule -DisplayName "NLB-Allow-HTTP-HTTPS" -Direction Inbound -Protocol TCP -LocalPort 80,443 -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "NLB-Allow-ICMPv4" -Direction Inbound -Protocol ICMPv4 -IcmpType 8 -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "NLB-Internal-Cluster-Mgmt" -Direction Inbound -Protocol TCP -RemoteAddress $trusted -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" -Direction Inbound -Protocol TCP `
  -LocalAddress "192.168.131.100" -LocalPort @("1-79","81-442","444-65535") `
  -RemoteAddress @("192.168.131.1-192.168.131.10","192.168.131.14-192.168.131.99","192.168.131.101-192.168.131.254") `
  -Action Block -Profile Any
Set-NetFirewallRule -DisplayGroup "Windows Management Instrumentation (WMI)" -RemoteAddress $trusted -Profile Any -Enabled True
```

### Step 3: Deploy IIS Verification Endpoint & Shared SAN TLS 1.3 Certificate
Deploy a lightweight node identifier (`whoami.txt`), anti-cache `web.config` (`X-Cluster-Node` header), and synchronize an identical SAN TLS certificate across all three nodes:

```powershell
Import-Module WebAdministration
$NodeName = $env:COMPUTERNAME

# Lightweight node probe & custom headers (no-cache so node switching is always observable)
Set-Content -Path "C:\inetpub\wwwroot\whoami.txt" -Value $NodeName -NoNewline -Encoding ASCII
Set-Content -Path "C:\inetpub\wwwroot\web.config" -Encoding UTF8 -Value @"
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <system.webServer>
    <httpProtocol>
      <customHeaders>
        <add name="X-Cluster-Node" value="$NodeName" />
        <add name="Cache-Control" value="no-store, no-cache, must-revalidate, max-age=0" />
      </customHeaders>
    </httpProtocol>
  </system.webServer>
</configuration>
"@

# On WEB01: generate SAN certificate & export PFX (copy C:\NLB-Cert\seccluster.pfx to WEB02 & WEB03)
$pfxPass = ConvertTo-SecureString "CertPass@2026!" -Force -AsPlainText
New-Item -ItemType Directory -Path "C:\NLB-Cert" -Force | Out-Null
$cert = New-SelfSignedCertificate -Subject "CN=www.seccluster.local" `
  -TextExtension @("2.5.29.17={text}dns=www.seccluster.local&ipaddress=192.168.131.100") `
  -KeyAlgorithm RSA -KeyLength 2048 -HashAlgorithm SHA256 -CertStoreLocation "Cert:\LocalMachine\My"
Export-PfxCertificate -Cert $cert -FilePath "C:\NLB-Cert\seccluster.pfx" -Password $pfxPass | Out-Null
Export-Certificate -Cert $cert -FilePath "C:\NLB-Cert\seccluster.cer" | Out-Null

# On WEB02 & WEB03, import the exact same PFX instead of generating a new cert:
# $cert = Import-PfxCertificate -FilePath "C:\NLB-Cert\seccluster.pfx" -CertStoreLocation Cert:\LocalMachine\My -Password $pfxPass -Exportable

# Bind shared certificate to HTTPS :443 on all 3 nodes
New-WebBinding -Name "Default Web Site" -Protocol "https" -Port 443 -IPAddress "*"
(Get-WebBinding -Name "Default Web Site" -Port 443).AddSslCertificate($cert.Thumbprint, "My")
```

*(Optional on `CLIENT01`)*: Copy `seccluster.cer` to `CLIENT01` and run `Import-Certificate -FilePath seccluster.cer -CertStoreLocation Cert:\LocalMachine\Root` so browsers trust `https://www.seccluster.local/` natively.

### Step 4: Initialize the 3-Node Multicast NLB Cluster & Port Rules
Run in an elevated PowerShell session on **`WEB01`**:

```powershell
$ConfirmPreference = 'None'

# Create Multicast cluster on WEB01
New-NlbCluster -InterfaceName "NLB-Cluster" `
  -ClusterPrimaryIP 192.168.131.100 -SubnetMask 255.255.255.0 `
  -ClusterName "www.seccluster.local" -OperationMode Multicast

# Join WEB02 (Priority 2) and WEB03 (Priority 3)
Get-NlbCluster | Add-NlbClusterNode -NewNodeName "WEB02" -NewNodeInterface "NLB-Cluster"
Get-NlbCluster | Add-NlbClusterNode -NewNodeName "WEB03" -NewNodeInterface "NLB-Cluster"

# Replace default 0-65535 rule with least-privilege HTTP (80) & HTTPS (443) rules
Get-NlbClusterPortRule | Select-Object -First 1 | Remove-NlbClusterPortRule -Force
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 80  -EndPort 80  -Protocol Tcp -Mode Multiple -Affinity None
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 443 -EndPort 443 -Protocol Tcp -Mode Multiple -Affinity Single

# Verify convergence and rules
nlb.exe query
nlb.exe params | Select-String -Context 0,5 "NumberOfRules"
```

### Step 5: Experimental Verification & Security Evaluation Commands

```powershell
# 1. Verify Multicast ARP resolution on CLIENT01 (192.168.131.50)
arp -a 192.168.131.100   # Expected: 03-bf-c0-a8-83-64 dynamic

# 2. Exp 1A (Affinity = None, 300 HTTP requests forcing fresh TCP sockets)
1..300 | % { (curl.exe -s -H "Connection: close" http://www.seccluster.local/whoami.txt).Trim() } | Group-Object

# 3. Exp 1B (Switch Port 80 to Affinity = Single on WEB01, then send 100 requests from CLIENT01)
Get-NlbCluster | Get-NlbClusterPortRule | Where-Object StartPort -eq 80 | Set-NlbClusterPortRule -NewAffinity Single

# 4. Exp 2 (Weighted load distribution 50 / 30 / 20 on Port 80 with Affinity = None)
# Run on WEB01 (50), WEB02 (30), WEB03 (20):
Get-NlbClusterPortRule -HostName $env:COMPUTERNAME | Where-Object StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -LoadWeight 50
# Restore Equal weight afterward:
Get-NlbClusterPortRule -HostName $env:COMPUTERNAME | Where-Object StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -Equal:$true

# 5. Exp 3 & 4 (Graceful Drainstop maintenance, Rejoin & Convergence audit on WEB01)
Stop-NlbClusterNode -HostName "WEB01" -Drain
Start-NlbClusterNode -HostName "WEB01"
Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-NLB'} -MaxEvents 5

# 6. Exp 6C (Layer-4 application health-check blind spot on WEB01)
Stop-Service W3SVC -Force   # NLB stays Converged -> ~30% client requests fail; restore via Start-Service W3SVC
```

---

## 4. Empirical Verification Results Summary

| Experiment | Test Scenario | Observed Result |
| :--- | :--- | :--- |
| **Browser Check** | `http://` & `https://www.seccluster.local/` in Microsoft Edge (`CLIENT01`) | Renders IIS verification page cleanly with a trusted HTTPS padlock on port `443` |
| **Exp 1A** | Port 80, `Affinity = None`, Equal Weight (`300` requests) | `WEB01 = 97 (32.3%)`, `WEB02 = 103 (34.3%)`, `WEB03 = 100 (33.3%)`, `0` errors |
| **Exp 1B** | Port 80, `Affinity = Single`, single client IP (`100` requests) | `WEB03 = 100 (100.0%)` (deterministic per-IP pinning) |
| **Exp 2** | Custom Node Load Weights `50 / 30 / 20` (`300` requests) | `WEB01 = 163 (54.3%)`, `WEB02 = 73 (24.3%)`, `WEB03 = 64 (21.3%)` |
| **Exp 3** | Graceful `Drainstop` on Default Host `WEB01` (`120` requests) | `WEB02 = 58 (48.3%)`, `WEB03 = 62 (51.7%)`, **`0` failed requests (100% uptime)** |
| **Exp 4** | `WEB01` Rejoin & System Event Log audit (`120` requests) | Converged in ~5 s (`Microsoft-Windows-NLB` Event ID `29`), 3-node balance restored |
| **Exp 5 & 6A** | Shared TLS 1.3 Handshake & VIP TCP Port Surface (`192.168.131.100`) | `TLSv1.3 / Aes256` identical cert thumbprint; `80, 443 OPEN`, `135, 445, 3389, 5985 BLOCKED` |
| **Exp 6B** | Concurrent Load Offload (`240` requests, `c = 24` parallel threads) | `2,856.2 RPS`, `0` errors, evenly split `WEB01 = 80`, `WEB02 = 83`, `WEB03 = 77` |
| **Exp 6C** | Layer-4 Blind Spot (`Stop-Service W3SVC` on `WEB01`, `90` requests) | NLB remained `Converged (1, 2, 3)` → **`27 / 90 (30.0%)` `CONN_FAILED`** |
