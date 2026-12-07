# USTH Web Security Project — Topic 7: Windows Server NLB Web Cluster

> **Topic 7:** *Study the load balancing algorithms. Investigate web server load balancing clusters. Setup and experiment a web load balancing cluster of 2–3 Windows servers based on Network Load Balancing Protocol of MS Windows servers.*

---

## 1. Thành viên nhóm (Members)

- **Nguyễn Minh Kỳ**
- **Đinh Tiến Luân**
- **Dương Khánh Linh**
- **Lê Tùng Lâm**

---

## 2. Cấu trúc Repository & Phạm vi lưu trữ trên Git

Toàn bộ mã nguồn cấu hình, báo cáo, số liệu đo và 18 ảnh chụp màn hình máy ảo thật được tổ chức gọn trong repo (~4 MB):

```text
WebSecurity-Topic7-NLB/
├── README.md                                        # Tài liệu cấu hình VM & hướng dẫn triển khai từng bước
├── .gitignore                                       # Loại trừ ISO, ổ đĩa VMware (*.vmdk, *.vmss) & private key (*.pfx)
├── Topic7-NLB-Full-Setup-Plan.pdf                   # Cẩm nang hướng dẫn triển khai chi tiết (19 trang, tiếng Việt)
├── docs/
│   └── topic7-nlb-project-plan.md                   # Kế hoạch dự án, dàn ý 20 slide & bộ 12 câu hỏi bảo vệ Q&A
├── report/
│   ├── Web Security Project - Group 7.pdf           # Báo cáo học thuật chính thức (29 trang, tiếng Anh, chuẩn USTH)
│   ├── build-report.py                              # Script Python 2-pass tự động biên dịch PDF + mục lục từ ảnh thật
│   └── assets/usth-logo.png                         # Logo USTH dùng cho trang bìa báo cáo
├── scripts/
│   ├── 01-base-prepare.ps1                          # Cài đặt Web-Server (IIS 10.0), NLB, RSAT-NLB trên Golden Base VM
│   ├── 02-node-network-firewall.ps1                 # Cấu hình Dual-NIC, IP tĩnh, hosts, WinRM & Firewall VIP Hardening
│   ├── 03-iis-webapp.ps1                            # Triển khai trang kiểm chứng IIS, X-Cluster-Node & SAN TLS Cert
│   ├── 04-nlb-cluster-setup.ps1                     # Khởi tạo cụm NLB Multicast 3 node & Port Rules 80/443
│   ├── 05-kali-client-test.sh                       # Kịch bản kiểm thử phân tải từ máy khách Linux/Bash
│   └── 06-host-cluster-control.ps1                  # Script điều phối thí nghiệm (Weights, Drainstop, Rejoin, Health)
├── experiments/
│   ├── experiment-results.json                      # Bộ số liệu đo thực nghiệm JSON của 6 thí nghiệm
│   └── screenshots/                                 # 18 ảnh chụp màn hình thật bên trong các máy ảo VMware (fig01–fig18)
└── slides/
    └── .gitkeep                                     # Thư mục lưu bài thuyết trình PowerPoint (~20 slide)
```

> **Không đẩy lên Git (đã chặn trong `.gitignore`):**
> - Bộ cài Windows Server (`WinServer2022_Eval_x64.iso`, ~5 GB)
> - Toàn bộ tệp máy ảo VMware (`*.vmdk`, `*.vmem`, `*.vmss`, `*.nvram`, `*.vmx` lưu cục bộ tại `D:\VMware-VMs\NLB-Lab\`)
> - Chứng chỉ chứa khóa bí mật (`*.pfx`, `*.key`) — được script `scripts/03-iis-webapp.ps1` tự động sinh khi triển khai.

---

## 3. Đặc tả Cấu hình Máy ảo & Kiến trúc Mạng (VMware Workstation Pro)

### 3.1. Chiến lược dựng máy ảo (Golden Base + Sysprep + Linked Clone)
Thay vì cài thủ công 3 lần, cụm được dựng theo mô hình chuẩn hóa:
1. Tạo 1 máy nền **`Win2022-Base`** cài **Windows Server 2022 Standard Evaluation (x64, Desktop Experience)** + **VMware Tools**.
2. Cài sẵn IIS 10.0 (`Web-Server`, `Web-Http-Logging`, `Web-Filtering`, `Web-Mgmt-Tools`), `NLB`, `RSAT-NLB`.
3. Chạy `sysprep.exe /generalize /oobe /shutdown` để cấp **SID duy nhất** cho từng máy rồi chụp snapshot **`Clean-Base`**.
4. Tạo **3 Linked Clone** (`WEB01`, `WEB02`, `WEB03`) và **1 máy khách kiểm thử độc lập** (`CLIENT01`) từ snapshot `Clean-Base` giúp tiết kiệm dung lượng ổ đĩa host mà vẫn tách biệt hoàn toàn hệ điều hành.

### 3.2. Cấu hình phần cứng & Quy hoạch Dual-NIC

Mỗi máy chủ cụm sử dụng **2 card mạng tách biệt** giữa mặt phẳng quản trị (`Mgmt`) và mặt phẳng dữ liệu cụm (`NLB-Cluster`) nhằm tránh Asymmetric Routing và cô lập hoàn toàn cổng quản trị khỏi Cluster VIP:

| Tên VM | Vai trò / Host Priority | Phần cứng (vCPU / RAM / Disk) | NIC 1 (`Mgmt` — `VMnet8 NAT`) | NIC 2 (`NLB-Cluster` — `VMnet1 Host-Only`) | Cluster VIP chung |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`WEB01`** | NLB Node 1 (**Default Host**, Priority `1`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.11/24` (GW `.2`) | `192.168.131.11/24` *(Không GW)* | `192.168.131.100/24` |
| **`WEB02`** | NLB Node 2 (Priority `2`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.12/24` (GW `.2`) | `192.168.131.12/24` *(Không GW)* | `192.168.131.100/24` |
| **`WEB03`** | NLB Node 3 (Priority `3`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.13/24` (GW `.2`) | `192.168.131.13/24` *(Không GW)* | `192.168.131.100/24` |
| **`CLIENT01`** | Máy khách kiểm thử ngoài (Edge + `curl`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | *(Không gắn)* | `192.168.131.50/24` *(Không GW)* | Truy cập `.100` |

### 3.3. Thông số NLB, IIS, TLS & Firewall Hardening

- **Cluster FQDN / Virtual IP:** `www.seccluster.local` → `192.168.131.100/24`
- **Chế độ hoạt động (Operation Mode):** **Multicast** — Cluster MAC `03-bf-c0-a8-83-64` (giữ nguyên MAC gốc từng NIC để giao tiếp nội bộ mượt mà và tương thích hoàn toàn với virtual switch của VMware Workstation).
- **Port Rules (xóa rule mặc định `0–65535`, chỉ mở tối thiểu):**
  - `TCP 80` (HTTP): Filtering Mode = `Multiple`, Load Weight = `Equal` (thử nghiệm thay đổi sang `50 / 30 / 20`), Client Affinity = `None` (cân tải từng kết nối TCP).
  - `TCP 443` (HTTPS): Filtering Mode = `Multiple`, Load Weight = `Equal`, Client Affinity = `Single` (duy trì phiên TLS Session Resumption theo IP khách).
- **Shared SAN TLS 1.3 Certificate:** RSA 2048-bit / SHA-256, `CN=www.seccluster.local`, SAN `DNS=www.seccluster.local, IP=192.168.131.100`, đồng bộ cùng một cặp khóa/chứng chỉ (Thumbprint giống hệt nhau trên cả 3 node), đàm phán `TLSv1.3 (TLS_AES_256_GCM_SHA384)`.
- **Windows Defender Firewall Hardening (đồng bộ trên 3 node):**
  - `NLB-Allow-HTTP-HTTPS`: Cho phép inbound `TCP 80, 443`.
  - `NLB-Allow-ICMPv4`: Cho phép `ICMPv4` chẩn đoán.
  - `NLB-Internal-Cluster-Mgmt`: Chỉ cho phép WMI/RPC quản trị cụm từ dải `192.168.145.0/24` và các IP cụm `.11, .12, .13, .100`.
  - `NLB-VIP-Block-NonWeb`: Chặn triệt để toàn bộ cổng TCP phi-web (`1-79, 81-442, 444-65535`) từ client ngoài đi vào VIP `192.168.131.100` (chặn `135/RPC`, `445/SMB`, `3389/RDP`, `5985/WinRM`).

---

## 4. Hướng dẫn Thực hiện & Tái lập Cụm Lab Từng Bước

### Bước 1: Chuẩn bị Golden Base VM & Tạo 3 Linked Clone
1. Tạo VM `Win2022-Base` (`2 vCPU`, `2 GB RAM`, `40 GB SCSI`, 2 NIC: `VMnet8 NAT` + `VMnet1 Host-Only`) và cài Windows Server 2022 Standard (Desktop Experience) + VMware Tools.
2. Mở PowerShell quyền Administrator trên `Win2022-Base` và chạy:
   ```powershell
   .\scripts\01-base-prepare.ps1
   # Cài Web-Server, Web-Http-Logging, Web-Filtering, Web-Mgmt-Tools, NLB, RSAT-NLB
   ```
3. Tổng quát hóa hệ điều hành để tránh trùng SID:
   ```powershell
   C:\Windows\System32\Sysprep\sysprep.exe /generalize /oobe /shutdown
   ```
4. Khi máy tắt, chụp snapshot **`Clean-Base`** trên VMware Workstation và tạo 3 **Linked Clone** mang tên `WEB01`, `WEB02`, `WEB03` (và tùy chọn `CLIENT01`).

### Bước 2: Đổi Hostname, Cấu hình Dual-NIC & Firewall Hardening
Khởi động từng máy, đổi tên máy (`Rename-Computer -NewName "WEB01" -Restart`, tương tự cho `WEB02`, `WEB03`), sau đó chạy trên từng node tương ứng (`-NodeNum 1`, `2`, `3`):

```powershell
# Trên WEB01
.\scripts\02-node-network-firewall.ps1 -NodeNum 1

# Trên WEB02
.\scripts\02-node-network-firewall.ps1 -NodeNum 2

# Trên WEB03
.\scripts\02-node-network-firewall.ps1 -NodeNum 3
```
Xác minh: `ipconfig` hiển thị `Mgmt` (`192.168.145.1x`, có Gateway `.2`) và `NLB-Cluster` (`192.168.131.1x`, **không Gateway**); các node ping thông nhau qua cả hai dải mạng.

### Bước 3: Triển khai IIS Verification App & Đồng bộ Chứng chỉ SAN TLS
1. Chạy `03-iis-webapp.ps1` trên **`WEB01`** trước để triển khai `index.html`, `whoami.txt`, `web.config` (`X-Cluster-Node`, `Cache-Control: no-store`) đồng thời tự động sinh chứng chỉ SAN và xuất `C:\NLB-Cert\seccluster.pfx` + `seccluster.cer`:
   ```powershell
   .\scripts\03-iis-webapp.ps1
   ```
2. Copy tệp `C:\NLB-Cert\seccluster.pfx` sang `C:\NLB-Cert\` của `WEB02` và `WEB03` rồi chạy `.\scripts\03-iis-webapp.ps1` trên cả hai máy để gắn đúng cùng một chứng chỉ TLS vào HTTPS cổng `443`.
3. *(Tùy chọn cho trình duyệt Edge không cảnh báo đỏ)*: Copy `seccluster.cer` sang `CLIENT01` và chạy `Import-Certificate -FilePath seccluster.cer -CertStoreLocation Cert:\LocalMachine\Root`.

### Bước 4: Khởi tạo Cụm NLB Multicast 3 Node & Port Rules
Mở PowerShell quyền Administrator trên **`WEB01`** và chạy:

```powershell
.\scripts\04-nlb-cluster-setup.ps1 -IncludeWeb03
```
Kiểm tra trạng thái hội tụ trên cả dòng lệnh và giao diện đồ họa:
```powershell
nlb.exe query
nlb.exe params | Select-String -Context 0,5 "NumberOfRules"
nlbmgr.exe   # Cluster -> Connect to Existing -> 192.168.131.100
```
Kết quả đạt chuẩn: cả 3 node `WEB01 (Priority 1)`, `WEB02 (Priority 2)`, `WEB03 (Priority 3)` đều báo xanh **`Converged`**, Cluster MAC `03-bf-c0-a8-83-64`, 2 rule `TCP 80 (Multiple, Eql, None)` và `TCP 443 (Multiple, Eql, Single)`.

### Bước 5: Chạy 6 Thực nghiệm Kiểm chứng & Đánh giá Bảo mật
Từ máy khách `CLIENT01` (`192.168.131.50`, đã thêm `192.168.131.100 www.seccluster.local` vào `hosts`) hoặc máy host, chạy bộ kiểm chứng (tham khảo lệnh mẫu trong `scripts/06-host-cluster-control.ps1` và `scripts/05-kali-client-test.sh`):

```powershell
# Kiểm tra ARP Multicast MAC của VIP
arp -a 192.168.131.100   # -> 03-bf-c0-a8-83-64 dynamic

# Exp 1A: Gửi 300 HTTP request (Connection: close, Affinity=None)
1..300 | % { (curl.exe -s -H "Connection: close" http://www.seccluster.local/whoami.txt).Trim() } | Group-Object

# Exp 2: Đổi trọng số Port 80 -> WEB01=50, WEB02=30, WEB03=20 (chạy trên từng node)
Get-NlbClusterPortRule -HostName $env:COMPUTERNAME | Where-Object StartPort -eq 80 | Set-NlbClusterPortRuleNodeWeight -LoadWeight 50

# Exp 3 & 4: Bảo trì không gián đoạn (Drainstop) & Rejoin trên WEB01
Stop-NlbClusterNode -HostName "WEB01" -Drain
Start-NlbClusterNode -HostName "WEB01"
Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-NLB'} -MaxEvents 5

# Exp 6C: Chứng minh điểm mù kiểm tra sức khỏe tầng 4 (dừng IIS trong khi OS vẫn sống)
Stop-Service W3SVC -Force   # NLB vẫn báo Converged -> ~30% request lỗi; chạy Start-Service W3SVC để khôi phục
```

#### Bảng tổng hợp kết quả thực nghiệm đo được

| Thí nghiệm | Kịch bản kiểm thử | Kết quả thực đo | Ảnh bằng chứng |
| :--- | :--- | :--- | :--- |
| **Browser** | Truy cập `http://` & `https://www.seccluster.local` trên Edge (`CLIENT01`) | Hiển thị bảng xác minh node IIS + ổ khóa HTTPS tin cậy | [`fig11`](experiments/screenshots/fig11-edge-browser-http-vip-nodes.png), [`fig12`](experiments/screenshots/fig12-edge-browser-https-vip-tls.png) |
| **Exp 1A** | Port 80 `Affinity = None`, Equal Weight (`300` reqs) | `WEB01=97 (32.3%)`, `WEB02=103 (34.3%)`, `WEB03=100 (33.3%)` — `0` lỗi | [`fig13`](experiments/screenshots/fig13-exp1-conhost-affinity-none-vs-single.png) |
| **Exp 1B** | Port 80 `Affinity = Single`, 1 client IP (`100` reqs) | `WEB03=100 (100.0%)` (ghim cố định phiên theo IP nguồn) | [`fig13`](experiments/screenshots/fig13-exp1-conhost-affinity-none-vs-single.png) |
| **Exp 2** | Trọng số không đều `50 / 30 / 20` (`300` reqs) | `WEB01=163 (54.3%)`, `WEB02=73 (24.3%)`, `WEB03=64 (21.3%)` | [`fig14`](experiments/screenshots/fig14-exp2-conhost-weights-50-30-20.png) |
| **Exp 3** | `Drainstop` trên Default Host `WEB01` (`120` reqs) | `WEB02=58 (48.3%)`, `WEB03=62 (51.7%)`, **`0` lỗi (100% uptime)** | [`fig15`](experiments/screenshots/fig15-exp3-nlbmgr-and-conhost-drainstop.png) |
| **Exp 4** | `WEB01` gia nhập lại cụm (`120` reqs + Event Log) | Hội tụ sau ~5s (`Event ID 29`), phân tải lại đều cả 3 node | [`fig16`](experiments/screenshots/fig16-exp4-eventvwr-rejoin-convergence.png) |
| **Exp 5 & 6A** | TLS 1.3 & Kiểm tra bề mặt cổng VIP `192.168.131.100` | `TLSv1.3 / Aes256` đồng nhất; `80, 443 OPEN`, `135, 445, 3389, 5985 BLOCKED` | [`fig17`](experiments/screenshots/fig17-exp5-exp6ab-conhost-tls13-and-portfilter.png) |
| **Exp 6B** | Tải đồng thời `240` reqs (`c = 24` luồng song song) | `2,856.2 RPS`, `0` lỗi, chia tải `WEB01=80 / WEB02=83 / WEB03=77` | [`experiment-results.json`](experiments/experiment-results.json) |
| **Exp 6C** | Điểm mù Layer-4 (`Stop-Service W3SVC` trên `WEB01`, `90` reqs) | NLB vẫn báo `Converged (1, 2, 3)` → **`27/90 (30.0%)` `CONN_FAILED`** | [`fig18`](experiments/screenshots/fig18-exp6c-services-and-nlbmgr-l4-blindspot.png) |

#### Một số ảnh chụp trực tiếp tiêu biểu từ cụm VMware

| NLB Manager — 3 Node Converged (`fig09`) | HTTPS Trusted Padlock trên Edge (`fig12`) |
| :---: | :---: |
| ![NLB Manager 3 Nodes Converged](experiments/screenshots/fig09-nlbmgr-3nodes-converged.png) | ![Edge HTTPS VIP Trusted](experiments/screenshots/fig12-edge-browser-https-vip-tls.png) |

| Drainstop Failover Zero-Error (`fig15`) | Layer-4 Blind Spot — `W3SVC` Stopped (`fig18`) |
| :---: | :---: |
| ![Drainstop Failover](experiments/screenshots/fig15-exp3-nlbmgr-and-conhost-drainstop.png) | ![L4 Blind Spot](experiments/screenshots/fig18-exp6c-services-and-nlbmgr-l4-blindspot.png) |

### Bước 6: Biên dịch lại file Báo cáo PDF (29 trang, chuẩn USTH)
Nếu cần chỉnh sửa nội dung và xuất lại báo cáo `report/Web Security Project - Group 7.pdf` (tự động tính số trang Mục lục 2-pass qua Google Chrome/Edge headless):

```powershell
uv run --with pypdf python report/build-report.py
```
