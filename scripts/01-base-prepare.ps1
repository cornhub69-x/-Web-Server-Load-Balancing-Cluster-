# Run as Administrator on Win2022-Base BEFORE running Sysprep
Install-WindowsFeature -Name Web-Server, Web-Http-Logging, Web-Filtering, Web-Mgmt-Tools, NLB, RSAT-NLB

Get-NetAdapter | Format-Table Name, InterfaceDescription, MacAddress, Status
Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" } | Format-Table InterfaceAlias, IPAddress

# Adjust Ethernet0/Ethernet1 if VMnet8/VMnet1 mapped in reverse order
Rename-NetAdapter -Name "Ethernet0" -NewName "Mgmt"
Rename-NetAdapter -Name "Ethernet1" -NewName "NLB-Cluster"

Set-TimeZone -Id "SE Asia Standard Time"
Set-ItemProperty -Path 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name "fDenyTSConnections" -Value 0

Write-Host "Done! Next step: run C:\Windows\System32\Sysprep\sysprep.exe /generalize /oobe /shutdown" -ForegroundColor Green
