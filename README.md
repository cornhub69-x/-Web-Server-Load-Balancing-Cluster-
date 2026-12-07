# USTH Web Security Project — Topic 7: Windows Server NLB Web Cluster

> **Topic 7:** *Study the load balancing algorithms. Investigate web server load balancing clusters. Setup and experiment a web load balancing cluster of 2–3 Windows servers based on Network Load Balancing Protocol of MS Windows servers.*

---

## 1. Thành viên nhóm (Members)

- **Nguyễn Minh Kỳ**
- **Đinh Tiến Luân**
- **Dương Khánh Linh**
- **Lê Tùng Lâm**

---

## 2. Cấu trúc Repository & Vai trò của các file PowerShell (`.ps1`)

Repository này lưu gọn phần tài liệu hướng dẫn và bộ script tự động hóa cài đặt cụm Windows Server 2022 NLB:

```text
WebSecurity-Topic7-NLB/
├── README.md                                  # Đặc tả cấu hình VM & hướng dẫn triển khai từng bước
├── .gitignore                                 # Chặn ISO, ổ đĩa VMware (*.vmdk, *.vmss), key (*.pfx) & thư mục local
├── Topic7-NLB-Full-Setup-Plan.pdf             # Cẩm nang hướng dẫn triển khai chi tiết (19 trang, tiếng Việt)
└── scripts/
    ├── 01-base-prepare.ps1                    # Cài Web-Server (IIS 10.0), NLB & RSAT-NLB trên máy nền Win2022-Base
    ├── 02-node-network-firewall.ps1           # Cấu hình Dual-NIC, IP tĩnh, hosts, WinRM & Firewall VIP Hardening
    ├── 03-iis-webapp.ps1                      # Triển khai trang web kiểm chứng IIS, X-Cluster-Node & SAN TLS Cert
    ├── 04-nlb-cluster-setup.ps1               # Khởi tạo cụm NLB Multicast 3 node & Port Rules 80/443
    ├── 05-kali-client-test.sh                 # Kịch bản kiểm thử phân tải từ máy khách Linux/Bash
    └── 06-host-cluster-control.ps1            # Script điều phối thí nghiệm (Weights, Drainstop, Rejoin, Health)
```

### Các file `.ps1` (PowerShell Script) dùng để làm gì?
`.ps1` là định dạng **tệp kịch bản của Windows PowerShell** — chứa sẵn toàn bộ lệnh cấu hình hệ điều hành Windows Server để chạy tự động thay vì phải bấm giao diện chuột hay gõ tay hàng chục lệnh trên từng máy ảo:
- **`01-base-prepare.ps1`**: Chạy 1 lần trên máy gốc `Win2022-Base` trước khi clone để cài tự động IIS Web Server, NLB và NLB Manager (`RSAT-NLB`).
- **`02-node-network-firewall.ps1`**: Chạy trên từng node (`WEB01`, `WEB02`, `WEB03`) để tự đặt tên 2 card mạng (`Mgmt` & `NLB-Cluster`), gán IP tĩnh, ghi file `hosts`, bật WinRM quản trị từ xa và dựng tường lửa chặn cổng non-web vào VIP.
- **`03-iis-webapp.ps1`**: Tự tạo trang web định danh node trên IIS (`index.html`, `whoami.txt`, `web.config` gắn header `X-Cluster-Node`), đồng thời sinh/nhập chung 1 chứng chỉ HTTPS SAN TLS vào cổng `443`.
- **`04-nlb-cluster-setup.ps1`**: Chạy trên `WEB01` để khởi tạo cụm NLB Multicast (`192.168.131.100`), ghép `WEB02` & `WEB03` vào cụm và tạo 2 Port Rules (`TCP 80 Affinity=None`, `TCP 443 Affinity=Single`).
- **`06-host-cluster-control.ps1`** *(và `05-kali-client-test.sh`)*: Chứa sẵn các lệnh chạy 6 thí nghiệm kiểm chứng (đổi trọng số `50/30/20`, `Drainstop` bảo trì không gián đoạn, `Rejoin`, bắn request kiểm tra phân tải).

> **Không đẩy lên Git (đã chặn trong `.gitignore`):** Bộ cài Windows Server (`*.iso`), tệp máy ảo VMware (`*.vmdk`, `*.vmem`, `*.vmss`, `*.vmx`), khóa bí mật chứng chỉ (`*.pfx`, `*.key`) và các thư mục tài liệu/ảnh cục bộ (`docs/`, `experiments/`, `report/`, `slides/`).

---

## 3. Đặc tả Cấu hình Máy ảo & Kiến trúc Mạng (VMware Workstation Pro)

### 3.1. Chiến lược dựng máy ảo (Golden Base + Sysprep + Linked Clone)
1. Tạo 1 máy nền **`Win2022-Base`** cài **Windows Server 2022 Standard Evaluation (x64, Desktop Experience)** + **VMware Tools**.
2. Cài sẵn IIS 10.0 (`Web-Server`, `Web-Http-Logging`, `Web-Filtering`, `Web-Mgmt-Tools`), `NLB`, `RSAT-NLB`.
3. Chạy `sysprep.exe /generalize /oobe /shutdown` để cấp **SID duy nhất** cho từng máy rồi chụp snapshot **`Clean-Base`**.
4. Tạo **3 Linked Clone** (`WEB01`, `WEB02`, `WEB03`) và **1 máy khách kiểm thử độc lập** (`CLIENT01`) từ snapshot `Clean-Base`.

### 3.2. Cấu hình phần cứng & Quy hoạch Dual-NIC

Mỗi máy chủ cụm sử dụng **2 card mạng tách biệt** giữa mặt phẳng quản trị (`Mgmt`) và mặt phẳng dữ liệu cụm (`NLB-Cluster`) để tránh Asymmetric Routing và cô lập hoàn toàn cổng quản trị khỏi Cluster VIP:

| Tên VM | Vai trò / Host Priority | Phần cứng (vCPU / RAM / Disk) | NIC 1 (`Mgmt` — `VMnet8 NAT`) | NIC 2 (`NLB-Cluster` — `VMnet1 Host-Only`) | Cluster VIP chung |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`WEB01`** | NLB Node 1 (**Default Host**, Priority `1`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.11/24` (GW `.2`) | `192.168.131.11/24` *(Không GW)* | `192.168.131.100/24` |
| **`WEB02`** | NLB Node 2 (Priority `2`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.12/24` (GW `.2`) | `192.168.131.12/24` *(Không GW)* | `192.168.131.100/24` |
| **`WEB03`** | NLB Node 3 (Priority `3`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | `192.168.145.13/24` (GW `.2`) | `192.168.131.13/24` *(Không GW)* | `192.168.131.100/24` |
| **`CLIENT01`** | Máy khách kiểm thử ngoài (Edge + `curl`) | `2 vCPU` / `2 GB RAM` / `40 GB Thin` | *(Không gắn)* | `192.168.131.50/24` *(Không GW)* | Truy cập `.100` |

### 3.3. Thông số NLB, IIS, TLS & Firewall Hardening

- **Cluster FQDN / Virtual IP:** `www.seccluster.local` → `192.168.131.100/24`
- **Chế độ hoạt động (Operation Mode):** **Multicast** — Cluster MAC `03-bf-c0-a8-83-64` (giữ nguyên MAC gốc từng NIC để giao tiếp nội bộ mượt mà và tương thích tốt với virtual switch của VMware Workstation).
- **Port Rules (xóa rule mặc định `0–65535`, chỉ mở tối thiểu):**
  - `TCP 80` (HTTP): Filtering Mode = `Multiple`, Load Weight = `Equal` (thử nghiệm thay đổi sang `50 / 30 / 20`), Client Affinity = `None`.
  - `TCP 443` (HTTPS): Filtering Mode = `Multiple`, Load Weight = `Equal`, Client Affinity = `Single`.
- **Shared SAN TLS 1.3 Certificate:** RSA 2048-bit / SHA-256, `CN=www.seccluster.local`, SAN `DNS=www.seccluster.local, IP=192.168.131.100`, đồng bộ cùng một cặp khóa/chứng chỉ trên cả 3 node, đàm phán `TLSv1.3 (TLS_AES_256_GCM_SHA384)`.
- **Windows Defender Firewall Hardening (đồng bộ trên 3 node):**
  - `NLB-Allow-HTTP-HTTPS`: Cho phép inbound `TCP 80, 443`.
  - `NLB-Allow-ICMPv4`: Cho phép `ICMPv4` chẩn đoán.
  - `NLB-Internal-Cluster-Mgmt`: Chỉ cho phép WMI/RPC quản trị cụm từ `192.168.145.0/24` và các IP cụm `.11, .12, .13, .100`.
  - `NLB-VIP-Block-NonWeb`: Chặn toàn bộ cổng TCP phi-web (`1-79, 81-442, 444-65535`) từ client ngoài đi vào VIP `192.168.131.100` (chặn `135/RPC`, `445/SMB`, `3389/RDP`, `5985/WinRM`).

---

## 4. Hướng dẫn Thực hiện & Tái lập Cụm Lab Từng Bước

### Bước 1: Chuẩn bị Golden Base VM & Tạo 3 Linked Clone
1. Tạo VM `Win2022-Base` (`2 vCPU`, `2 GB RAM`, `40 GB SCSI`, 2 NIC: `VMnet8 NAT` + `VMnet1 Host-Only`) và cài Windows Server 2022 Standard (Desktop Experience) + VMware Tools.
2. Mở PowerShell quyền Administrator trên `Win2022-Base` và chạy:
   ```powershell
   .\scripts\01-base-prepare.ps1
   ```
3. Tổng quát hóa hệ điều hành để tránh trùng SID:
   ```powershell
   C:\Windows\System32\Sysprep\sysprep.exe /generalize /oobe /shutdown
   ```
4. Khi máy tắt, chụp snapshot **`Clean-Base`** trên VMware Workstation và tạo 3 **Linked Clone** mang tên `WEB01`, `WEB02`, `WEB03` (và tùy chọn `CLIENT01`).

### Bước 2: Đổi Hostname, Cấu hình Dual-NIC & Firewall Hardening
Đổi tên từng máy (`Rename-Computer -NewName "WEB01" -Restart`, tương tự cho `WEB02`, `WEB03`), sau đó chạy script tương ứng:

```powershell
# Trên WEB01
.\scripts\02-node-network-firewall.ps1 -NodeNum 1

# Trên WEB02
.\scripts\02-node-network-firewall.ps1 -NodeNum 2

# Trên WEB03
.\scripts\02-node-network-firewall.ps1 -NodeNum 3
```

### Bước 3: Triển khai IIS Verification App & Đồng bộ Chứng chỉ SAN TLS
1. Chạy `.\scripts\03-iis-webapp.ps1` trên **`WEB01`** trước để triển khai web kiểm chứng và tự sinh `C:\NLB-Cert\seccluster.pfx` + `seccluster.cer`.
2. Copy tệp `C:\NLB-Cert\seccluster.pfx` sang `C:\NLB-Cert\` của `WEB02` và `WEB03` rồi chạy `.\scripts\03-iis-webapp.ps1` trên cả hai máy để gắn cùng một chứng chỉ TLS vào HTTPS cổng `443`.
3. *(Tùy chọn)* Copy `seccluster.cer` sang `CLIENT01` và chạy `Import-Certificate -FilePath seccluster.cer -CertStoreLocation Cert:\LocalMachine\Root` để trình duyệt Edge hiển thị ổ khóa HTTPS tin cậy.

### Bước 4: Khởi tạo Cụm NLB Multicast 3 Node & Port Rules
Mở PowerShell quyền Administrator trên **`WEB01`** và chạy:

```powershell
.\scripts\04-nlb-cluster-setup.ps1 -IncludeWeb03
```
Xác minh hội tụ:
```powershell
nlb.exe query
nlb.exe params | Select-String -Context 0,5 "NumberOfRules"
nlbmgr.exe   # Cluster -> Connect to Existing -> 192.168.131.100
```

### Bước 5: Chạy 6 Thực nghiệm Kiểm chứng & Đánh giá Bảo mật
Từ máy khách `CLIENT01` (`192.168.131.50`, đã thêm `192.168.131.100 www.seccluster.local` vào `hosts`), chạy kiểm thử:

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

# Exp 6C: Điểm mù kiểm tra sức khỏe tầng 4 (dừng IIS trong khi OS vẫn sống)
Stop-Service W3SVC -Force   # NLB vẫn báo Converged -> ~30% request lỗi; chạy Start-Service W3SVC để khôi phục
```

#### Bảng tổng hợp kết quả thực nghiệm đo được

| Thí nghiệm | Kịch bản kiểm thử | Kết quả thực đo |
| :--- | :--- | :--- |
| **Browser** | Truy cập `http://` & `https://www.seccluster.local` trên Edge (`CLIENT01`) | Hiển thị bảng xác minh node IIS + ổ khóa HTTPS tin cậy |
| **Exp 1A** | Port 80 `Affinity = None`, Equal Weight (`300` reqs) | `WEB01=97 (32.3%)`, `WEB02=103 (34.3%)`, `WEB03=100 (33.3%)` — `0` lỗi |
| **Exp 1B** | Port 80 `Affinity = Single`, 1 client IP (`100` reqs) | `WEB03=100 (100.0%)` (ghim cố định phiên theo IP nguồn) |
| **Exp 2** | Trọng số không đều `50 / 30 / 20` (`300` reqs) | `WEB01=163 (54.3%)`, `WEB02=73 (24.3%)`, `WEB03=64 (21.3%)` |
| **Exp 3** | `Drainstop` trên Default Host `WEB01` (`120` reqs) | `WEB02=58 (48.3%)`, `WEB03=62 (51.7%)`, **`0` lỗi (100% uptime)** |
| **Exp 4** | `WEB01` gia nhập lại cụm (`120` reqs + Event Log) | Hội tụ sau ~5s (`Event ID 29`), phân tải lại đều cả 3 node |
| **Exp 5 & 6A** | TLS 1.3 & Kiểm tra bề mặt cổng VIP `192.168.131.100` | `TLSv1.3 / Aes256` đồng nhất; `80, 443 OPEN`, `135, 445, 3389, 5985 BLOCKED` |
| **Exp 6B** | Tải đồng thời `240` reqs (`c = 24` luồng song song) | `2,856.2 RPS`, `0` lỗi, chia tải `WEB01=80 / WEB02=83 / WEB03=77` |
| **Exp 6C** | Điểm mù Layer-4 (`Stop-Service W3SVC` trên `WEB01`, `90` reqs) | NLB vẫn báo `Converged (1, 2, 3)` → **`27/90 (30.0%)` `CONN_FAILED`** |
