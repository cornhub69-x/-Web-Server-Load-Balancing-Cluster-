param(
  [ValidateSet("status", "start", "stop", "open-gui", "test-load", "test-https", "rdp-web01")]
  [string]$Action = "status",
  [int]$Requests = 90
)

# 1-Click Host Helper for Windows 11 — Manage & Test the 3-Node Windows Server 2022 NLB Cluster
$vmrun  = "C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe"
$vmware = "C:\Program Files (x86)\VMware\VMware Workstation\vmware.exe"
$vms    = @(
  "D:\VMware-VMs\NLB-Lab\WEB01\WEB01.vmx",
  "D:\VMware-VMs\NLB-Lab\WEB02\WEB02.vmx",
  "D:\VMware-VMs\NLB-Lab\WEB03\WEB03.vmx"
)
$vip = "192.168.131.100"

switch ($Action) {
  "status" {
    Write-Host "=== Running VMware VMs ===" -ForegroundColor Cyan
    & $vmrun -T ws list
    Write-Host "`n=== Quick VIP Health & Multicast ARP ===" -ForegroundColor Cyan
    $node = (curl.exe -s --max-time 2 -H "Connection: close" "http://$vip/whoami.txt")
    Write-Host "VIP http://$vip/whoami.txt responded from: $node" -ForegroundColor Green
    arp -a | Select-String $vip
  }
  "start" {
    foreach ($v in $vms) {
      Write-Host "Starting $v..." -ForegroundColor Cyan
      & $vmrun -T ws start $v gui
    }
  }
  "stop" {
    foreach ($v in $vms) {
      Write-Host "Gracefully shutting down $v..." -ForegroundColor Yellow
      & $vmrun -T ws stop $v soft
    }
  }
  "open-gui" {
    Start-Process -FilePath $vmware -ArgumentList ($vms | ForEach-Object { "`"$_`"" })
    Write-Host "Opened WEB01, WEB02, WEB03 in VMware Workstation GUI." -ForegroundColor Green
  }
  "test-load" {
    Write-Host "Sending $Requests HTTP requests (Connection: close) to VIP http://$vip/whoami.txt ..." -ForegroundColor Cyan
    $res = 1..$Requests | ForEach-Object {
      (curl.exe -s --max-time 2 -H "Connection: close" "http://$vip/whoami.txt").Trim()
    }
    $res | Group-Object | Sort-Object Name | Select-Object Name, Count, @{n='Percent';e={ "$([math]::Round(($_.Count/$Requests)*100,1))%" }} | Format-Table -AutoSize
  }
  "test-https" {
    Write-Host "Testing HTTPS / TLS on https://$vip/ ..." -ForegroundColor Cyan
    curl.exe -skI --max-time 3 "https://$vip/" | Select-String -Pattern "HTTP/|Server:|X-Cluster-Node:|Cache-Control:"
  }
  "rdp-web01" {
    Start-Process mstsc.exe -ArgumentList "/v:192.168.145.11"
  }
}
