# Run as Administrator on WEB01, WEB02, WEB03
Import-Module WebAdministration
$NodeName = $env:COMPUTERNAME
$NodeIP   = (Get-NetIPAddress -InterfaceAlias "NLB-Cluster" -AddressFamily IPv4 | Where-Object { $_.IPAddress -ne "192.168.131.100" } | Select-Object -First 1).IPAddress
$MgmtIP   = (Get-NetIPAddress -InterfaceAlias "Mgmt" -AddressFamily IPv4 | Select-Object -First 1).IPAddress
$MetaMap  = @{
  "WEB01" = @{ Color = "#0F2942"; Prio = "1 (Default Host)" }
  "WEB02" = @{ Color = "#166534"; Prio = "2" }
  "WEB03" = @{ Color = "#5B21B6"; Prio = "3" }
}
$Accent = if ($MetaMap.ContainsKey($NodeName)) { $MetaMap[$NodeName].Color } else { "#0F2942" }
$Prio   = if ($MetaMap.ContainsKey($NodeName)) { $MetaMap[$NodeName].Prio } else { "1" }

$webConfig = @"
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
  <system.webServer>
    <httpProtocol>
      <customHeaders>
        <remove name="X-Cluster-Node" />
        <add name="X-Cluster-Node" value="$NodeName" />
        <remove name="Cache-Control" />
        <add name="Cache-Control" value="no-store, no-cache, must-revalidate, max-age=0" />
        <remove name="Pragma" />
        <add name="Pragma" value="no-cache" />
      </customHeaders>
    </httpProtocol>
  </system.webServer>
</configuration>
"@
[IO.File]::WriteAllText("C:\inetpub\wwwroot\web.config", $webConfig, (New-Object System.Text.UTF8Encoding($false)))
[IO.File]::WriteAllText("C:\inetpub\wwwroot\whoami.txt", $NodeName, [System.Text.Encoding]::ASCII)

$html = @"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta http-equiv="Cache-Control" content="no-store, no-cache, must-revalidate">
<title>IIS NLB Cluster Node - $NodeName</title>
<style>
  body { font-family: Arial, Helvetica, sans-serif; background: #FFFFFF; color: #111111; margin: 0; padding: 0; }
  .topbar { background: $Accent; color: #FFFFFF; padding: 14px 28px; font-size: 16px; font-weight: bold; }
  .wrap { max-width: 760px; margin: 26px auto; padding: 0 20px; }
  h1 { font-size: 20px; margin: 0 0 6px 0; color: #111111; }
  .sub { font-size: 13px; color: #444444; margin: 0 0 18px 0; }
  .node-box { border-left: 5px solid $Accent; background: #F7F7F7; padding: 10px 14px; font-size: 15px; margin-bottom: 18px; }
  table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  th, td { border: 1px solid #333333; padding: 7px 10px; text-align: left; }
  th { background: #EFEFEF; width: 38%; font-weight: bold; }
  .note { margin-top: 14px; font-size: 12px; color: #555555; }
</style>
</head>
<body>
  <div class="topbar">USTH - Web Security Project (Topic 7): Windows Server NLB Cluster</div>
  <div class="wrap">
    <h1>IIS Web Server Cluster Verification Page</h1>
    <p class="sub">Microsoft Windows Server 2022 Standard Evaluation &bull; IIS 10.0 &bull; Network Load Balancing</p>
    <div class="node-box"><strong>Active Responding Node:</strong> $NodeName (Dedicated IP: $NodeIP)</div>
    <table>
      <tr><th>Server Hostname</th><td>$NodeName</td></tr>
      <tr><th>Host Priority</th><td>$Prio</td></tr>
      <tr><th>Dedicated IP (Cluster NIC)</th><td>$NodeIP</td></tr>
      <tr><th>Management IP (Admin NIC)</th><td>$MgmtIP</td></tr>
      <tr><th>Cluster Virtual IP / FQDN</th><td>192.168.131.100 (www.seccluster.local)</td></tr>
      <tr><th>NLB Operation Mode</th><td>Multicast (MAC: 03-bf-c0-a8-83-64)</td></tr>
      <tr><th>Configured Port Rules</th><td>TCP 80 (Multiple, Affinity: None) | TCP 443 (Multiple, Affinity: Single)</td></tr>
      <tr><th>Transport Protocol</th><td id="proto">HTTP (Port 80)</td></tr>
      <tr><th>Response Timestamp (UTC)</th><td id="ts">-</td></tr>
    </table>
    <p class="note">HTTP Response Header: <code>X-Cluster-Node: $NodeName</code> | Cache-Control: <code>no-store, no-cache</code></p>
  </div>
  <script>
    document.getElementById('proto').textContent = (window.location.protocol === 'https:')
      ? 'HTTPS (TLS Encrypted, Port 443)'
      : 'HTTP (Port 80)';
    document.getElementById('ts').textContent = new Date().toISOString();
  </script>
</body>
</html>
"@
[IO.File]::WriteAllText("C:\inetpub\wwwroot\index.html", $html, (New-Object System.Text.UTF8Encoding($false)))

# Shared SAN TLS Certificate (CN=www.seccluster.local, SAN: DNS=www.seccluster.local, IP=192.168.131.100)
# On WEB01: generate & export PFX; on WEB02/WEB03: import the exact same PFX from C:\NLB-Cert\seccluster.pfx
$certDir = "C:\NLB-Cert"
$pfxPath = Join-Path $certDir "seccluster.pfx"
$pfxPass = ConvertTo-SecureString "CertPass@2026!" -Force -AsPlainText
New-Item -ItemType Directory -Path $certDir -Force | Out-Null

$existing = Get-ChildItem Cert:\LocalMachine\My | Where-Object { $_.Subject -eq "CN=www.seccluster.local" } | Select-Object -First 1
if (-not $existing) {
  if (Test-Path $pfxPath) {
    $existing = Import-PfxCertificate -FilePath $pfxPath -CertStoreLocation Cert:\LocalMachine\My -Password $pfxPass -Exportable
  } elseif ($NodeName -eq "WEB01") {
    $existing = New-SelfSignedCertificate -Subject "CN=www.seccluster.local" `
      -TextExtension @("2.5.29.17={text}dns=www.seccluster.local&ipaddress=192.168.131.100") `
      -KeyAlgorithm RSA -KeyLength 2048 -HashAlgorithm SHA256 `
      -NotAfter (Get-Date).AddYears(2) -CertStoreLocation "Cert:\LocalMachine\My"
    Export-PfxCertificate -Cert $existing -FilePath $pfxPath -Password $pfxPass | Out-Null
    Export-Certificate -Cert $existing -FilePath (Join-Path $certDir "seccluster.cer") | Out-Null
  }
}

if ($existing) {
  if (-not (Get-WebBinding -Name "Default Web Site" -Protocol "https" -Port 443 -ErrorAction SilentlyContinue)) {
    New-WebBinding -Name "Default Web Site" -Protocol "https" -Port 443 -IPAddress "*" | Out-Null
  }
  $binding = Get-WebBinding -Name "Default Web Site" -Protocol "https" -Port 443
  $binding.AddSslCertificate($existing.Thumbprint, "My")
  Write-Host "HTTPS :443 bound with SAN Cert Thumbprint: $($existing.Thumbprint)" -ForegroundColor Cyan
}

Write-Host "Classic academic IIS page deployed on $NodeName ($NodeIP)." -ForegroundColor Green
