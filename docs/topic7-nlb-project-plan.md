# Kế hoạch triển khai & Khuyến nghị dự án — Web Security Project (Topic 7)

**Đối tượng đọc:** Thành viên nhóm làm Topic 7 (*Load Balancing Algorithms, Web Server Load Balancing Clusters & Windows Server NLB*).
**Mục tiêu tài liệu:** Tổng hợp hiện trạng máy ảo trên máy host, đề xuất phương án triển khai thực tế nhất, và lên khung hoàn chỉnh cho 3 đầu ra bắt buộc: **Báo cáo tiếng Anh (25–30 trang)**, **Slide thuyết trình (~20 slide, tối đa 20 phút)** và **Q&A cá nhân**.

---

## 1. Hiện trạng phần cứng và máy ảo trên máy host

**Kết luận nhanh:** Máy host của bạn thừa sức chạy mượt cụm **3 node Windows Server NLB + 1 máy Client**, nhưng hiện **chưa có file ISO Windows Server** trên máy và **ổ `C:` chỉ còn khoảng 80 GB trống** — toàn bộ cụm lab mới nên đặt sang **ổ `D:` (còn 230,87 GB trống)**.

### 1.1 Tài nguyên máy host và hypervisor

| Hạng mục | Hiện trạng đo được | Đánh giá cho lab NLB |
| :--- | :--- | :--- |
| **CPU** | AMD Ryzen 9 8940HX (16 nhân / 32 luồng) | Rất mạnh, chạy cùng lúc 4–5 VM không bị nghẽn CPU. |
| **RAM** | Tổng 31,30 GB (lúc đo còn trống 8,19 GB) | Đủ chạy 3 node (6 GB) + 1 Client (2 GB), nhưng cần tắt bớt Edge/Discord/WSL2 (`wsl --shutdown`) trước khi bật cụm để dư 15–18 GB RAM trống. |
| **Ổ đĩa** | `C:` trống 80,13 GB (đang chứa 128,2 GB VM) · `D:` trống 230,87 GB | Tạo thư mục lab mới tại `D:\VMware-VMs\NLB-Lab\` để tránh đầy ổ `C:`. |
| **Hypervisor** | **VMware Workstation Pro 25** (đã cài sẵn `vmrun`, `vmnetcfg`, `VMnet1`, `VMnet8`, 2 LAN Segment) | Dùng trực tiếp VMware Workstation, không cần cài thêm VirtualBox hay Hyper-V. *(Lưu ý: VBS/WSL2 đang bật nên VMware chạy ở chế độ WHP — chạy VM bình thường rất ổn, chỉ hạn chế nested virtualization mà bài này không cần).* |
| **File ISO cài OS** | **Không có** trên toàn bộ `C:` và `D:` | Cần tải ISO Windows Server 2022 Standard Evaluation (~5 GB) trước khi dựng cụm. |

### 1.2 Danh sách máy ảo hiện có (`C:\VMware-VMs\`)

Tất cả 6 máy ảo đều đang tắt (`Powered Off`), không có máy nào đang chạy ngầm:

| Tên VM | Hệ điều hành | Cấu hình | Mức độ tận dụng cho Topic 7 |
| :--- | :--- | :--- | :--- |
| `Hiboxy DC` | Windows Server 2019 (Domain Controller) | 2 vCPU, 2 GB RAM, 10,5 GB đĩa | **Không nên clone làm node web** (đang là AD/DC, hạ cấp dễ lỗi). Chỉ nên giữ nguyên hoặc làm tùy chọn DNS/AD phụ trợ. |
| `kali-linux-2026.1` | Kali Linux (Debian 12) | 8 vCPU, 4 GB RAM, 2 NIC | **Rất phù hợp làm máy Client / Attacker / Benchmark** (có sẵn `nmap`, `curl`, `openssl`, Wireshark; nên giảm tạm xuống 2 vCPU / 2 GB RAM khi chạy chung cụm). |
| `FILE01` | Windows 10 x64 | 2 vCPU, 2 GB RAM, 11 GB đĩa | **Phù hợp làm máy Client Windows** (test trình duyệt, PowerShell, cài RSAT NLB Manager). |
| `SEC560 Windows 10 (I01)` | Windows 10 x64 | 2 vCPU, 2 GB RAM, 31,8 GB đĩa | Dự phòng (nặng dung lượng hơn `FILE01`, không cần đụng tới). |
| `Ubuntu Suspect` | Ubuntu x64 | 2 vCPU, 2 GB RAM, 2 NIC | Dự phòng (nếu muốn máy client Linux nhẹ hơn Kali). |
| `SEC560 Slingshot Linux (I01)` | Ubuntu 18.04 LTS | 2 vCPU, 3 GB RAM | Không cần dùng cho lab này. |

*(Ghi chú kỹ thuật: VMware đã cấu hình sẵn `VMnet1` Host-Only dải `192.168.131.0/24` với IP host `.1`, và `VMnet8` NAT dải `192.168.145.0/24` với gateway `.2` và DHCP từ `.128` đến `.254`. Thư mục `C:\Users\nguye\Documents` hiện chưa có folder nào cho Web Security Project.)*

---

## 2. Khuyến nghị triển khai (Deployment Recommendation)

**Khuyến nghị chính (Phương án A):** Dựng **3 node Windows Server 2022 sạch bằng kỹ thuật Linked Clone trên ổ `D:`**, cấu hình **Workgroup + 2 NIC (Dual-NIC) + NLB chế độ Multicast**, và tái sử dụng **`kali-linux-2026.1`** (kết hợp Windows 11 host hoặc `FILE01`) làm máy Client kiểm thử.

### 2.1 So sánh các phương án triển khai

| Tiêu chí | Phương án A (Khuyến nghị): 3 Linked Clone Win2022 + Workgroup | Phương án B (Nâng cao): 3 Linked Clone Win2022 + Nối `Hiboxy DC` | Phương án C (Không khuyến nghị): Clone từ `Hiboxy DC` |
| :--- | :--- | :--- | :--- |
| **Độ ổn định khi demo** | **Rất cao** — OS sạch, không lệ thuộc dịch vụ AD/DNS khi thuyết trình. | Cao, nhưng thêm 1 VM và thêm rủi ro lỗi Kerberos/DNS nếu DC trục trặc. | **Thấp** — hạ cấp Domain Controller + Sysprep dễ lỗi SID, dịch vụ AD thừa. |
| **Dung lượng đĩa (`D:`)** | **~16–18 GB** (1 base ~11 GB + 3 linked clone ~2 GB/máy). | ~18 GB trên `D:` (dùng lại `Hiboxy DC` trên `C:`). | ~35 GB và có nguy cơ làm hỏng lab AD cũ. |
| **RAM khi chạy cụm** | **6 GB** (3 node) + **2 GB** (Client) = **8 GB**. | **10 GB** (3 node + DC + Client). | ~8 GB. |
| **Điểm cộng báo cáo** | Đầy đủ IIS 10, TLS 1.3, PowerShell NLB mới nhất, cấu hình gọn dễ tái hiện. | Có thêm DNS nội bộ thật và AD CS cấp chứng chỉ HTTPS nội bộ. | Không có ưu thế nào ngoài việc không phải tải ISO 5 GB. |

**Chốt phương án:** Thực hiện **Phương án A** trước để đảm bảo chạy thông 100% toàn bộ 6 thí nghiệm trong tuần 1–2. Chỉ nâng cấp lên **Phương án B** nếu cả nhóm đã xong sớm và muốn thêm phần AD CS/DNS.

### 2.2 Kiến trúc mạng đề xuất (khớp sẵn VMware trên máy bạn)

Tách hoàn toàn lưu lượng quản trị và lưu lượng cụm NLB bằng **2 card mạng (Dual-NIC)** trên mỗi Windows Server, tránh mất kết nối RDP/NLB Manager khi cấu hình hoặc thử nghiệm sập node:

```mermaid
flowchart TB
    subgraph MgmtNet["Mạng Quản trị & Internet: VMnet8 NAT (192.168.145.0/24)"]
        HostMgmt["Windows 11 Host<br/>192.168.145.1 (RDP / Admin)"]
    end

    subgraph ClusterNet["Mạng Cụm NLB: VMnet1 Host-Only (192.168.131.0/24)"]
        Client["Client / Tester<br/>kali-linux hoặc FILE01<br/>192.168.131.50"]
        VIP(("NLB Virtual IP (VIP)<br/>192.168.131.100<br/>Multicast MAC: 03-BF-C0-A8-83-64<br/>www.seccluster.local"))
        Client -->|"HTTP 80 / HTTPS 443"| VIP
    end

    WEB01["WEB01 (Priority 1)<br/>NIC1 Mgmt: 192.168.145.11<br/>NIC2 NLB: 192.168.131.11"]
    WEB02["WEB02 (Priority 2)<br/>NIC1 Mgmt: 192.168.145.12<br/>NIC2 NLB: 192.168.131.12"]
    WEB03["WEB03 (Priority 3)<br/>NIC1 Mgmt: 192.168.145.13<br/>NIC2 NLB: 192.168.131.13"]

    HostMgmt -.-> WEB01
    HostMgmt -.-> WEB02
    HostMgmt -.-> WEB03

    VIP --> WEB01
    VIP --> WEB02
    VIP --> WEB03
```

| Máy ảo | Vai trò | Tài nguyên | NIC 1 (`Mgmt` — `VMnet8 NAT`) | NIC 2 (`NLB-Cluster` — `VMnet1 Host-Only`) | NLB Priority |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `WEB01` | IIS + NLB Node 1 (Default Host) | 2 vCPU, 2 GB RAM | `192.168.145.11/24` (GW `.2`) | `192.168.131.11/24` (không đặt GW) | `1` |
| `WEB02` | IIS + NLB Node 2 | 2 vCPU, 2 GB RAM | `192.168.145.12/24` (GW `.2`) | `192.168.131.12/24` (không đặt GW) | `2` |
| `WEB03` | IIS + NLB Node 3 | 2 vCPU, 2 GB RAM | `192.168.145.13/24` (GW `.2`) | `192.168.131.13/24` (không đặt GW) | `3` |
| `CLIENT01` | `kali-linux-2026.1` (hoặc `FILE01`) | 2 vCPU, 2 GB RAM | `VMnet8 NAT` (tùy chọn) | `192.168.131.50/24` | N/A |
| **Cluster VIP** | Địa chỉ truy cập dịch vụ Web | — | Không bind NLB | **`192.168.131.100/24`** | — |

*(Lưu ý định tuyến quan trọng: Chỉ đặt Default Gateway `192.168.145.2` trên NIC 1 `Mgmt`; **để trống Default Gateway trên NIC 2 `NLB-Cluster`** để tránh xung đột bảng định tuyến trên Windows Server. Toàn bộ IP tĩnh `.11–.13`, `.50`, `.100` đều nằm ngoài dải DHCP `.128–.254` của VMware nên không bao giờ bị trùng IP.)*

### 2.3 Bốn bẫy kỹ thuật phải tránh khi triển khai trên VMware Workstation

1. **Chọn chế độ Multicast thay vì Unicast trên VMware Workstation:** Chế độ Unicast ép tất cả node dùng chung một MAC (`02-BF-...`), dễ gây rớt gói và lỗi hội tụ trên virtual switch của VMware Workstation, đồng thời gây ngập mạng (switch flooding) ở Layer 2. Chế độ **Multicast (`03-BF-...`)** giữ nguyên MAC thật của từng node nên ổn định trên `VMnet1` và vẫn giữ giao tiếp giữa các node. *(Nếu thử từ Windows 11 host mà ARP không nhận multicast MAC, dùng trực tiếp Guest VM `CLIENT01` cùng gắn `VMnet1` hoặc chuyển NIC 2 sang LAN Segment `ServerNetwork` có sẵn — đây là môi trường Layer 2 thuần túy nhất.)*
2. **Bẫy HTTP Keep-Alive khi demo `Affinity = None`:** Trình duyệt web hiện đại giữ kết nối TCP mở liên tục (persistent connection). Vì Windows NLB hoạt động ở tầng 3/4, mọi request đi qua cùng một kết nối TCP luôn có cùng cặp `(IP nguồn, Port nguồn)` nên sẽ chỉ đổ vào **1 node duy nhất** dù đã bật `Affinity = None`. Khi chạy script kiểm thử phân tải, bắt buộc gửi header `Connection: close` (hoặc mở socket TCP mới) và **giải thích cơ chế này trong báo cáo** để ghi điểm sâu về bản chất L4.
3. **Đồng bộ xác thực Workgroup cho NLB Manager:** Vì dùng Workgroup thay cho Active Directory, cả 3 node cần đặt **cùng tài khoản Administrator và mật khẩu**, bật rule Firewall cho WinRM/WMI/RPC **chỉ trên NIC 1 (`Mgmt`)**, và khai báo 3 node + VIP trong file `hosts`.
4. **Quy trình dựng nhanh bằng Linked Clone:** Tải ISO Windows Server 2022 Evaluation → cài 1 máy `Win2022-Base` trên `D:\VMware-VMs\NLB-Lab\Win2022-Base\` → cài VMware Tools, bật sẵn tính năng `Web-Server`, `NLB`, `RSAT-NLB` → chạy `C:\Windows\System32\Sysprep\sysprep.exe /generalize /oobe /shutdown` → chụp 1 Snapshot `Clean-Base` → tạo 3 Linked Clones (`WEB01`, `WEB02`, `WEB03`). Cách này đảm bảo SID riêng biệt, tiết kiệm ~20 GB đĩa và tạo lại node mới trong chưa đầy 1 phút nếu cấu hình hỏng.

<details>
<summary><strong>Xem bộ lệnh PowerShell cấu hình cụm NLB & IIS mẫu (nhấn để mở)</strong></summary>

```powershell
# 1. Cài đặt IIS + NLB Feature trên máy Base (trước khi Sysprep)
Install-WindowsFeature Web-Server, Web-Http-Logging, Web-Filtering, Web-Mgmt-Tools, NLB, RSAT-NLB

# 2. Tạo cụm NLB trên WEB01 (chế độ Multicast, gắn vào NIC "NLB-Cluster")
New-NlbCluster -InterfaceName "NLB-Cluster" `
  -ClusterPrimaryIP 192.168.131.100 `
  -SubnetMask 255.255.255.0 `
  -ClusterName "www.seccluster.local" `
  -OperationMode Multicast

# 3. Thêm WEB02 và WEB03 vào cụm
Get-NlbCluster | Add-NlbClusterNode -NewNodeName "WEB02" -NewNodeInterface "NLB-Cluster"
Get-NlbCluster | Add-NlbClusterNode -NewNodeName "WEB03" -NewNodeInterface "NLB-Cluster"

# 4. Cấu hình Port Rules theo hướng bảo mật (chỉ mở HTTP 80 và HTTPS 443 trên VIP)
Get-NlbClusterPortRule | Remove-NlbClusterPortRule -Force
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 80  -EndPort 80  -Protocol Tcp -Mode Multiple -Affinity None
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 443 -EndPort 443 -Protocol Tcp -Mode Multiple -Affinity Single

# 5. Kiểm tra trạng thái & thực nghiệm Failover
Get-NlbClusterNode
nlb.exe query
Stop-NlbClusterNode -HostName "WEB01" -Drain   # Drainstop an toàn (không ngắt phiên đang chạy)
Start-NlbClusterNode -HostName "WEB01"         # Cho WEB01 gia nhập lại cụm
```

</details>

---

## 3. Bộ 6 thực nghiệm & kịch bản Demo (gắn chặt góc nhìn Web Security)

**Điểm nhấn ăn điểm:** Vì đây là đồ án môn **Web Security**, ngoài việc chứng minh cân bằng tải và chịu lỗi (High Availability — chữ **A** trong bộ ba CIA), bộ thí nghiệm cần chứng minh thêm **HTTPS đồng nhất, thu hẹp bề mặt tấn công (Port Filtering), khả năng chịu tải trước flood**, và đặc biệt là **thí nghiệm chứng minh điểm mù tầng 4 của Windows NLB**.

| STT | Tên thực nghiệm | Cách thực hiện ngắn gọn | Kết quả kỳ vọng / Minh chứng cho báo cáo |
| :-: | :--- | :--- | :--- |
| **1** | **Phân tải & Hành vi Affinity** | Gửi 300 request (`Connection: close`) tới VIP theo 3 cấu hình: `Affinity = None`, `Single` (1 IP client), và `Single` (2–3 IP client giả lập). Đọc header `X-Cluster-Node`. | `None`: chia đều ~33%/33%/33%. `Single` (1 IP): 100% vào 1 node; nhiều IP client thì phân bổ đều lại. Kèm giải thích HTTP Keep-Alive. |
| **2** | **Phân tải theo trọng số (Weighted)** | Đặt Load Weight cổng 80 thành **50 / 30 / 20** bằng `Set-NlbClusterNodePortRule`, bắn 500 request. | Tỷ lệ thực đo bám sát 50/30/20 (tương ứng 30 / 18 / 12 trên tổng 60 hash bin của NLB). |
| **3** | **Failover: Drainstop vs Sập đột ngột** | Chạy script giám sát HTTP mỗi 1 giây trên `CLIENT01`. (A) Chạy `nlb drainstop` trên `WEB01`. (B) Ngắt card mạng `NLB-Cluster` (hoặc tắt nóng) của `WEB01`. | (A) 0 request lỗi, phiên cũ hoàn tất êm. (B) Khoảng 5–8 giây lỗi cục bộ (5 nhịp heartbeat 1 giây bị mất) rồi cụm tự hội tụ và 100% request chạy tiếp trên `WEB02/WEB03`. |
| **4** | **Tự động gia nhập lại (Node Rejoin)** | Bật lại NIC / nguồn của `WEB01`; chụp nhật ký NLB Manager, `nlb query` và Windows Event Viewer (`WLBS`/`NLB`). | `WEB01` chuyển `Stopped -> Converging -> Converged` và tự nhận lại ~33% lưu lượng. |
| **5** | **Bảo mật Web: HTTPS/TLS đồng nhất** | Tạo chứng chỉ TLS chứa SAN `www.seccluster.local` + `192.168.131.100`, cài file `.pfx` giống hệt lên cả 3 node IIS; kiểm thử qua `openssl s_client` và Wireshark. | Truy cập HTTPS qua VIP trơn tru không cảnh báo lệch chứng chỉ; giải thích vai trò `Affinity = Single` với TLS session cache. |
| **6** | **An toàn bề mặt, Chịu tải & Điểm mù L4** | (a) Quét `nmap -sS 192.168.131.100` trước và sau khi khóa port thừa bằng NLB Port Rule. (b) Chạy `ab`/`k6` so sánh 1 node đơn vs cụm 3 node (RPS, p95 latency). (c) Giữ Windows `WEB01` chạy nhưng dừng dịch vụ IIS (`Stop-Service W3SVC`). | (a) Chỉ lộ cổng 80/443. (b) Cụm chịu tải cao hơn rõ rệt và độ trễ thấp hơn. (c) **Phát hiện đắt giá:** NLB vẫn báo `Converged` và tiếp tục đẩy ~33% người dùng vào `WEB01` gây lỗi kết nối — minh chứng thực tế lý do hệ thống production phải kết hợp tầng 7 (IIS ARR, HAProxy, Nginx, WAF). |

---

## 4. Dàn ý Báo cáo tiếng Anh (25–30 trang — mục tiêu 29 trang)

**Quy cách nộp bài:** File PDF duy nhất đặt đúng tên `Web Security Project - Group <group number>.pdf`, viết hoàn toàn bằng tiếng Anh, trình bày học thuật (font 11–12 pt, giãn dòng 1,15–1,5, đánh số hình/bảng đầy đủ, trích dẫn kiểu IEEE).

| Chương / Phần | Khớp yêu cầu đề bài | Số trang dự kiến | Nội dung trọng tâm & Hình/Bảng bắt buộc |
| :--- | :--- | :---: | :--- |
| **Cover Page** | Cover page | 1 | Tên môn học, tiêu đề Topic 7, số nhóm, họ tên & MSSV toàn bộ thành viên, giảng viên, ngày nộp. |
| **Front Matter** | Chuẩn học thuật | 2 | Abstract (0,5 trang), Table of Contents, List of Figures, List of Tables. |
| **1. Introduction** | Introduction | 2 | Bài toán Availability (chữ A trong CIA Triad), rủi ro Single Point of Failure và DoS, mục tiêu 3 trụ cột của Topic 7, cấu trúc báo cáo. |
| **2. Load Balancing Algorithms & Web Server Clusters** | Content (Lý thuyết) | 6 | **2.1 Thuật toán (3 trang):** Static vs Dynamic; phân tích Round Robin, Weighted RR, Least Connections, Weighted LC, IP Hash, Least Response Time, Resource-based; bảng so sánh tổng hợp; cơ chế băm phi trạng thái 60 bin của Windows NLB.<br>**2.2 Cụm Web Server (3 trang):** DNS RR, Layer 4 vs Layer 7, Hardware LB vs Software LB; quản lý session & đồng bộ nội dung web; bảng so sánh Windows NLB, IIS ARR, HAProxy, Nginx, F5. |
| **3. Windows Server NLB: Architecture, Features & Evaluation** | Content (Architecture / Features / Pros & Cons) | 5 | **3.1 Kiến trúc (2 trang):** Driver trung gian `wlbs.sys` nằm giữa NDIS và TCP/IP (vẽ sơ đồ kiến trúc), cơ chế nhận-tất-cả và băm-cục-bộ; so sánh Unicast / Multicast / IGMP Multicast.<br>**3.2 Tính năng (1,5 trang):** Tối đa 32 node, Port Rules, Client Affinity, giao thức Convergence (heartbeat 1s/5s), Drainstop.<br>**3.3 Ưu, nhược điểm & Góc nhìn bảo mật (1,5 trang):** Ưu điểm không có SPOF ở bộ cân bằng tải, miễn phí theo Windows Server; nhược điểm thiếu health check L7, không có WAF/SSL offload, nguy cơ switch flooding ở Unicast. |
| **4. Cluster Installation & Configuration** | Content (Installation / Configuration) | 5 | **4.1 Thiết kế Lab & Mạng (1,5 trang):** Cấu hình máy ảo, sơ đồ mạng Dual-NIC, bảng IP, lý do chọn Multicast trên VMware.<br>**4.2 Cài đặt IIS & TLS (1,5 trang):** Cài IIS, triển khai trang web mẫu có badge nhận diện node + header `X-Cluster-Node`, tạo và đồng bộ chứng chỉ `.pfx`.<br>**4.3 Dựng cụm NLB & Hardening (2 trang):** Tạo cụm, thêm node, thiết lập Port Rules 80/443, phân vùng Firewall theo NIC, chụp ảnh kiểm chứng NLB Manager và PowerShell. |
| **5. Experiments, Security Evaluation & Demo Results** | Content (Demo) | 5 | Trình bày đủ **6 thí nghiệm** kèm phương pháp đo, ảnh chụp có chú thích, bảng số liệu và biểu đồ cột/đường: biểu đồ phân tải Affinity, đối chiếu trọng số 50/30/20, timeline Failover & Rejoin, bắt gói Wireshark HTTPS, kết quả `nmap` + benchmark RPS 1 node vs 3 node, và bằng chứng điểm mù khi tắt `W3SVC`. |
| **6. Conclusion & Hardening Recommendations** | Conclusion | 1,5 | Tóm tắt kết quả lý thuyết & thực nghiệm; khuyến nghị kiến trúc bảo vệ nhiều lớp trong thực tế (kết hợp L4 + L7 Proxy/WAF như IIS ARR / HAProxy / Nginx). |
| **7. References** | References | 1,5 | 15–20 nguồn uy tín định dạng IEEE (Microsoft Learn NLB & IIS, bài báo kỹ thuật WLBS, RFC HTTP/TLS/IGMP, tài liệu OWASP Availability/DoS, VMware KB). |

---

## 5. Dàn ý Slide thuyết trình (~20 slide, tổng 18 phút <= 20 phút)

**Nguyên tắc trình bày:** Thiết kế đúng **18 phút** (chừa 2 phút dự phòng trước giới hạn 20 phút). Luôn **quay sẵn video demo 1080p** cho 4 kịch bản demo nhúng vào slide dự phòng đề phòng máy chiếu hoặc VM bị giật khi lên lớp.

| Slide | Phần | Nội dung chính trên slide | Thời lượng |
| :---: | :--- | :--- | :---: |
| 1 | Mở đầu | Tiêu đề Topic 7, Nhóm, Thành viên, Ngày trình bày | 0:30 |
| 2 | Mở đầu | Mục lục & Vai trò Load Balancing trong Web Security (CIA — Availability, SPOF, DoS) | 0:45 |
| 3 | Lý thuyết | Phân loại thuật toán Load Balancing (Static vs Dynamic + sơ đồ trực quan) | 1:15 |
| 4 | Lý thuyết | Bảng so sánh thuật toán & Cơ chế băm 60-bin của Windows NLB | 1:00 |
| 5 | Lý thuyết | Kiến trúc cụm Web: DNS RR vs Layer 4 vs Layer 7 Proxy/WAF | 1:00 |
| 6 | Lý thuyết | So sánh Windows NLB với IIS ARR, HAProxy, Nginx, F5 | 0:45 |
| 7 | Kiến trúc | Bên trong Windows NLB: Driver `wlbs.sys` & Luồng lọc gói tin phân tán | 1:15 |
| 8 | Kiến trúc | Chế độ Unicast vs Multicast vs IGMP & Bẫy ảo hóa trên VMware | 1:00 |
| 9 | Tính năng | Port Rules, Client Affinity (None/Single/Network) & Chu trình Convergence | 1:00 |
| 10 | Đánh giá | Ưu điểm, Nhược điểm & Tác động bảo mật của Windows NLB | 0:45 |
| 11 | Triển khai | Sơ đồ mạng Lab thực tế (3× Win2022, Dual-NIC, VIP `192.168.131.100`, Kali Client) | 1:00 |
| 12 | Triển khai | Các điểm cấu hình cốt lõi: Linked Clone, Multicast, Chứng chỉ TLS chung, Khóa port | 0:45 |
| 13 | Demo | Lộ trình 4 kịch bản Demo trực tiếp / thực nghiệm | 0:30 |
| 14 | **Demo 1–2** | Phân tải (`Affinity = None` vs `Single`) & Biểu đồ trọng số 50/30/20 | 1:45 |
| 15 | **Demo 3** | Failover trực tiếp (ngắt `WEB01` → hội tụ ~5 giây → phục hồi) & Drainstop | 1:45 |
| 16 | **Demo 4** | Kiểm chứng Web Security: HTTPS đa node, `nmap` VIP, biểu đồ chịu tải 1 vs 3 node | 1:15 |
| 17 | Phát hiện | Điểm mù tầng 4 (`W3SVC` tắt nhưng NLB vẫn `Converged`) & Mô hình khắc phục L7/WAF | 1:00 |
| 18 | Kết luận | 4 bài học kỹ thuật cốt lõi khi triển khai cụm cân bằng tải Web | 0:45 |
| 19 | Tài liệu | Tài liệu tham khảo chính | 0:15 |
| 20 | Kết thúc | Cảm ơn & Mời Q&A (để hình thu nhỏ sơ đồ mạng trên màn hình để tiện chỉ khi trả lời) | 0:15 |

---

## 6. Bộ 12 câu hỏi Q&A trọng tâm (ôn thi cho từng thành viên)

Điểm Q&A tính **riêng từng cá nhân**, vì vậy mọi thành viên đều phải tự trả lời trôi chảy 12 câu nền tảng này (kể cả phần không phải mình trực tiếp code).

<details>
<summary><strong>Mở danh sách 12 câu hỏi và ý trả lời chuẩn (nhấn để xem)</strong></summary>

1. **Windows NLB có dùng thuật toán Round Robin không?**
   Không. Round Robin cần một bộ điều phối trung tâm giữ trạng thái. Windows NLB hoạt động phân tán: mọi node đều nhận gói tin gửi tới VIP tại tầng driver `wlbs.sys`, tự tính chung một hàm băm (dựa trên IP nguồn và Port nguồn nếu `Affinity=None`), ánh xạ vào **60 hash bin** được chia theo trọng số tải. Chỉ đúng 1 node nhận gói, các node còn lại âm thầm bỏ qua.
2. **Tại sao bấm F5 trên trình duyệt khi `Affinity = None` mà vẫn chỉ ra 1 server?**
   Do **HTTP Keep-Alive** tái sử dụng kết nối TCP cũ. Vì NLB hoạt động ở Layer 3/4, cùng một socket TCP có cùng `(IP nguồn, Port nguồn)` nên luôn băm vào cùng một node. Đóng kết nối (`Connection: close`) hoặc mở nhiều client/socket mới thì lưu lượng sẽ chia đều.
3. **Khác biệt giữa Unicast, Multicast và IGMP Multicast? Tại sao nhóm chọn Multicast?**
   Unicast ghi đè MAC mọi node thành 1 MAC chung (`02-BF-...`) gây switch flooding và làm mất liên lạc giữa các node nếu chỉ có 1 NIC. Multicast giữ MAC thật và gắn thêm MAC multicast (`03-BF-...`), chạy ổn định trên VMware Workstation và giữ được giao tiếp nội bộ. IGMP Multicast gửi gói IGMP join để switch hỗ trợ IGMP snooping chỉ đẩy gói tới đúng cổng chứa node NLB.
4. **Tại sao khi chạy NLB trong môi trường ảo hóa thường bị mất kết nối tới VIP?**
   Switch ảo mặc định chặn các khung tin có địa chỉ MAC khác với MAC được cấp cho card mạng ảo (chống MAC spoofing). Trên Hyper-V phải bật *Enable spoofing of MAC addresses*; trên ESXi/VirtualBox phải bật *Promiscuous Mode*; trên VMware Workstation cần dùng **Multicast** thay vì Unicast.
5. **Điều gì xảy ra khi 1 node bị sập đột ngột? Mất bao lâu để phục hồi?**
   Các node gửi heartbeat mỗi **1 giây**. Sau **5 nhịp liên tiếp không thấy phản hồi (~5 giây)**, các node sống khởi chạy quá trình **Convergence**, chia lại 60 hash bin cho các node còn lại. Người dùng đang vào node chết bị gián đoạn khoảng 5–8 giây rồi tự phục hồi; người dùng ở các node khỏe không bị ảnh hưởng.
6. **Phân biệt lệnh `Stop` và `Drainstop`?**
   `Stop` ngắt ngay lập tức mọi kết nối đang mở trên node đó (người dùng đang giao dịch bị lỗi). `Drainstop` ngừng nhận kết nối mới nhưng cho phép các phiên TCP đang chạy hoàn tất bình thường rồi mới rời cụm — dùng cho bảo trì không gián đoạn (zero-downtime maintenance).
7. **Client Affinity ảnh hưởng thế nào tới HTTPS và phiên đăng nhập (Session)?**
   Nếu đặt `Affinity = None`, các kết nối TCP liên tiếp của cùng 1 người dùng có thể nhảy sang node khác, làm mất cache phiên TLS (phải handshake lại) và làm mất session lưu trong RAM của IIS (văng đăng nhập). Đặt `Affinity = Single` giữ 1 IP client bám 1 node; `Affinity = Network` giữ cả dải `/24` (cho người dùng sau proxy NAT xoay IP). Giải pháp chuẩn production là tách session ra Redis/SQL Server.
8. **Windows NLB giúp gì cho Web Security và lỗ hổng lớn nhất của nó là gì?**
   *Hỗ trợ:* Tăng tính sẵn sàng (Availability), phân tán tải khi gặp lượng truy cập đột biến, và dùng Port Rules + Dual-NIC để chỉ mở đúng cổng 80/443 trên VIP. *Điểm yếu:* Không kiểm tra tầng 7 (không có WAF chặn SQLi/XSS, không chống được tấn công L7 như Slowloris), và chế độ Unicast gây ngập switch tạo nguy cơ nghe lén gói tin cùng VLAN.
9. **Nếu Windows Server vẫn sống nhưng dịch vụ IIS (`W3SVC`) bị crash thì NLB có chuyển tải không?**
   **Không.** Vì `wlbs.sys` chỉ kiểm tra heartbeat ở mức hệ điều hành/card mạng (L3/L4), node đó vẫn báo `Converged` và tiếp tục nhận ~33–50% lưu lượng rồi trả lỗi về client. Muốn khắc phục phải viết script giám sát dịch vụ tự gọi `Stop-NlbClusterNode`, hoặc đặt một **L7 Load Balancer** (IIS ARR, HAProxy, Nginx) ở phía trước.
10. **Tại sao nên dùng 2 card mạng (Dual-NIC) thay vì 1 card mạng?**
    Để cô lập lưu lượng người dùng bên ngoài (Cluster NIC) khỏi lưu lượng quản trị nội bộ (Management NIC: RDP, WinRM, NLB Manager, đồng bộ file), giữ khả năng quản trị ngay cả khi mạng cụm bị flood hoặc cấu hình nhầm, và tránh khóa giao tiếp nội bộ ở chế độ Unicast.
11. **Xử lý chứng chỉ SSL/TLS như thế nào trong cụm Windows NLB?**
    NLB không giải mã TLS (không làm SSL offloading) mà đẩy thẳng gói TCP/443 mã hóa xuống các node. Do đó **mọi node IIS phải cài cùng một cặp chứng chỉ + khóa bí mật** (có SAN khớp tên miền/IP của VIP), hoặc cấu hình IIS Centralized Certificate Store (CCS).
12. **Trong doanh nghiệp thực tế ngày nay, có nên dùng mỗi Windows NLB cho Web Server không?**
    Không nên dùng độc lập. Trong production nên dùng L7 Reverse Proxy/WAF (Nginx, HAProxy, F5, Azure Application Gateway) hoặc kết hợp tầng 4 với **IIS ARR / WAF** để có health check ở mức HTTP, giải mã TLS tập trung, định tuyến theo URL và lọc tấn công OWASP Top 10.

</details>

---

## 7. Phân công công việc nhóm & Lộ trình thực hiện 3 tuần

### 7.1 Phân vai đề xuất (nhóm 3–4 thành viên — bắt buộc học chéo để thi Q&A)

| Vai trò | Phụ trách chính | Phần báo cáo | Phần slide | Học chéo bắt buộc cho Q&A |
| :--- | :--- | :--- | :--- | :--- |
| **Thành viên 1: Kiến trúc & Lab NLB** | Tải ISO, dựng `Win2022-Base` + 3 Linked Clones trên `D:`, cấu hình Dual-NIC, dựng cụm NLB Multicast & bộ lệnh PowerShell | Chương 3 (Kiến trúc/Tính năng) & Mục 4.1, 4.3 | Slide 7–9, 11–12 | Nắm chắc lý thuyết thuật toán (TV2) và kết quả đo (TV3). |
| **Thành viên 2: Lý thuyết & Web Stack** | Tổng hợp thuật toán Load Balancing & cụm Web (L4 vs L7), cài IIS, trang web demo có header `X-Cluster-Node`, đồng bộ chứng chỉ HTTPS | Chương 1, Chương 2 & Mục 4.2 | Slide 1–6 | Tự tay thao tác lệnh `nlb query` / `drainstop` trên lab ít nhất 1 lần. |
| **Thành viên 3: Bảo mật & Thực nghiệm** | Chạy toàn bộ 6 thí nghiệm bằng Kali/`FILE01`, quét `nmap`, chạy `ab`/`k6`, chụp Wireshark, test tắt `W3SVC`, vẽ biểu đồ | Mục 3.3 (Pros/Cons/Security), Chương 5, Chương 6 | Slide 10, 13–18 | Hiểu rõ cấu hình mạng Dual-NIC và thuật toán 60-bin. |
| **Thành viên 4 *(nếu nhóm 4 người)*: Tổng hợp & QA** | Chuẩn hóa định dạng báo cáo 25–30 trang & trích dẫn IEEE, thiết kế slide đồng bộ, quay video demo dự phòng, điều phối buổi Q&A thử | Cover, Front Matter, Chương 7, rà soát toàn văn | Slide 19–20 & hoàn thiện deck | Chạy lại trọn vẹn luồng demo 1 lần để trả lời được mọi câu hỏi kỹ thuật. |

*(Nếu nhóm có 3 người, chia đều việc biên tập/slide của Thành viên 4 cho 3 bạn còn lại.)*

### 7.2 Lộ trình triển khai 3 tuần

- **Tuần 1 — Chuẩn bị hạ tầng & Viết nền lý thuyết:**
  1. Tải ISO Windows Server 2022 Evaluation (~5 GB) về `D:\ISOs\`.
  2. Dựng `Win2022-Base` tại `D:\VMware-VMs\NLB-Lab\` → Sysprep → tạo 3 Linked Clones (`WEB01`, `WEB02`, `WEB03`).
  3. Cấu hình Dual-NIC (`VMnet8` + `VMnet1`), dựng cụm NLB Multicast (VIP `192.168.131.100`), kiểm chứng `Get-NlbClusterNode` báo `Converged` cả 3 node.
  4. Hoàn thành bản nháp Chương 1, 2, 3 của báo cáo.
- **Tuần 2 — Bảo mật, Thực nghiệm & Hoàn thiện Báo cáo:**
  1. Cài chứng chỉ HTTPS chung lên 3 node IIS, khóa port thừa trên NLB Port Rules và cấu hình Windows Firewall theo NIC.
  2. Chạy đủ **6 thí nghiệm**, lưu số liệu CSV, vẽ biểu đồ, chụp ảnh màn hình rõ nét + log Event Viewer + Wireshark.
  3. Hoàn thiện Chương 4–7, xuất file PDF đúng chuẩn `Web Security Project - Group <group number>.pdf` (kiểm tra đủ 25–30 trang).
- **Tuần 3 — Slide, Video dự phòng & Diễn tập Q&A:**
  1. Dựng 20 slide trực tiếp từ biểu đồ và sơ đồ đã kiểm chứng trong báo cáo.
  2. Quay video demo dự phòng 1080p cho 4 kịch bản demo.
  3. Chạy thử 2 lượt bấm giờ (chốt <= 18 phút) và 1 buổi hỏi đáp thử 30 phút với đủ 12 câu Q&A.
