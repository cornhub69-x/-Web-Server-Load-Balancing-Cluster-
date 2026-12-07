import base64
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pypdf import PdfReader

REPORT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(REPORT_DIR)
SHOT_DIR = os.path.join(BASE_DIR, "experiments", "screenshots")
LOGO_PATH = os.path.join(REPORT_DIR, "assets", "usth-logo.png")
OUT_MAIN = os.path.join(REPORT_DIR, "Web Security Project - Group 7.pdf")
OUT_COPY = os.path.join(BASE_DIR, "Topic7-NLB-Verification-Screenshots-Report.pdf")
HTML_PATH = os.path.join(tempfile.gettempdir(), "usth-nlb-report.html")
CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
CHROME_EXE = next((p for p in CHROME_CANDIDATES if os.path.exists(p)), CHROME_CANDIDATES[0])


def b64_img(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def shot(filename):
    p = os.path.join(SHOT_DIR, filename)
    if not os.path.exists(p):
        raise FileNotFoundError(f"Missing screenshot: {p}")
    return b64_img(p)


# ---------------------------------------------------------------------------
# CLEAN MONOCHROME TECHNICAL SVG DIAGRAMS (Matching USTH Academic Style)
# ---------------------------------------------------------------------------
SVG_FIG1 = """
<svg viewBox="0 0 680 235" xmlns="http://www.w3.org/2000/svg" style="width:94%;max-width:640px;height:auto;display:block;margin:0 auto;">
  <defs>
    <marker id="arr1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#000"/>
    </marker>
  </defs>
  <!-- Left Panel: Layer 4 -->
  <rect x="8" y="8" width="320" height="218" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="168" y="26" font-family="Times New Roman, serif" font-size="12" font-weight="bold" text-anchor="middle">(a) Layer-4 Transport Load Balancing</text>
  <rect x="113" y="38" width="110" height="30" fill="#f7f7f7" stroke="#000" stroke-width="1"/>
  <text x="168" y="57" font-family="Times New Roman, serif" font-size="11" text-anchor="middle">Client (TCP/IP)</text>
  <line x1="168" y1="68" x2="168" y2="95" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <text x="236" y="85" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">Single TCP Flow</text>
  <rect x="58" y="97" width="220" height="44" fill="#f0f0f0" stroke="#000" stroke-width="1.2"/>
  <text x="168" y="114" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">L4 Dispatcher / NLB Filter</text>
  <text x="168" y="130" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">Inspects Src/Dst IP &amp; Port (No TLS Decrypt)</text>
  <line x1="110" y1="141" x2="72" y2="173" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <line x1="168" y1="141" x2="168" y2="173" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <line x1="226" y1="141" x2="264" y2="173" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <rect x="28" y="175" width="84" height="36" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="70" y="191" font-family="Times New Roman, serif" font-size="10.5" font-weight="bold" text-anchor="middle">WEB01</text>
  <text x="70" y="204" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">TLS + IIS</text>
  <rect x="126" y="175" width="84" height="36" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="168" y="191" font-family="Times New Roman, serif" font-size="10.5" font-weight="bold" text-anchor="middle">WEB02</text>
  <text x="168" y="204" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">TLS + IIS</text>
  <rect x="224" y="175" width="84" height="36" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="266" y="191" font-family="Times New Roman, serif" font-size="10.5" font-weight="bold" text-anchor="middle">WEB03</text>
  <text x="266" y="204" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">TLS + IIS</text>

  <!-- Right Panel: Layer 7 -->
  <rect x="352" y="8" width="320" height="218" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="512" y="26" font-family="Times New Roman, serif" font-size="12" font-weight="bold" text-anchor="middle">(b) Layer-7 Reverse Proxy Load Balancing</text>
  <rect x="457" y="38" width="110" height="30" fill="#f7f7f7" stroke="#000" stroke-width="1"/>
  <text x="512" y="57" font-family="Times New Roman, serif" font-size="11" text-anchor="middle">Client (HTTPS)</text>
  <line x1="512" y1="68" x2="512" y2="95" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <text x="588" y="85" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">TLS Terminates Here</text>
  <rect x="394" y="97" width="236" height="44" fill="#f0f0f0" stroke="#000" stroke-width="1.2"/>
  <text x="512" y="114" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">L7 Reverse Proxy / WAF</text>
  <text x="512" y="130" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">Inspects HTTP URI, Host, Cookies, Health</text>
  <line x1="454" y1="141" x2="416" y2="173" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <line x1="512" y1="141" x2="512" y2="173" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <line x1="570" y1="141" x2="608" y2="173" stroke="#000" stroke-width="1" marker-end="url(#arr1)"/>
  <rect x="372" y="175" width="84" height="36" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="414" y="191" font-family="Times New Roman, serif" font-size="10.5" font-weight="bold" text-anchor="middle">App Node 1</text>
  <text x="414" y="204" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">/api/*</text>
  <rect x="470" y="175" width="84" height="36" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="512" y="191" font-family="Times New Roman, serif" font-size="10.5" font-weight="bold" text-anchor="middle">App Node 2</text>
  <text x="512" y="204" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">/static/*</text>
  <rect x="568" y="175" width="84" height="36" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="610" y="191" font-family="Times New Roman, serif" font-size="10.5" font-weight="bold" text-anchor="middle">App Node 3</text>
  <text x="610" y="204" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Health Probe</text>
</svg>
"""

SVG_FIG2 = """
<svg viewBox="0 0 680 250" xmlns="http://www.w3.org/2000/svg" style="width:94%;max-width:640px;height:auto;display:block;margin:0 auto;">
  <defs>
    <marker id="arr2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#000"/>
    </marker>
  </defs>
  <!-- Top Network Bus -->
  <rect x="60" y="10" width="560" height="32" fill="#f5f5f5" stroke="#000" stroke-width="1.2"/>
  <text x="340" y="30" font-family="Times New Roman, serif" font-size="11.5" font-weight="bold" text-anchor="middle">Shared Cluster Broadcast / Multicast Segment (VIP 192.168.131.100 -> MAC 03-BF-C0-A8-83-64)</text>
  <!-- Arrows down to 3 hosts -->
  <line x1="130" y1="42" x2="130" y2="68" stroke="#000" stroke-width="1" marker-end="url(#arr2)"/>
  <line x1="340" y1="42" x2="340" y2="68" stroke="#000" stroke-width="1" marker-end="url(#arr2)"/>
  <line x1="550" y1="42" x2="550" y2="68" stroke="#000" stroke-width="1" marker-end="url(#arr2)"/>

  <!-- Host 1 (WEB01 - Accepts) -->
  <rect x="35" y="70" width="190" height="168" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="130" y="86" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">WEB01 (Priority 1)</text>
  <rect x="52" y="94" width="156" height="24" fill="#fafafa" stroke="#000" stroke-width="0.9"/>
  <text x="130" y="110" font-family="Times New Roman, serif" font-size="10" text-anchor="middle">NIC Miniport Driver (vmxnet3)</text>
  <line x1="130" y1="118" x2="130" y2="132" stroke="#000" stroke-width="1" marker-end="url(#arr2)"/>
  <rect x="52" y="134" width="156" height="34" fill="#e9e9e9" stroke="#000" stroke-width="1.2"/>
  <text x="130" y="149" font-family="Times New Roman, serif" font-size="10" font-weight="bold" text-anchor="middle">wlbs.sys (NDIS Filter)</text>
  <text x="130" y="162" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Hash(Tuple) mod 60 -> Bin in Host 1</text>
  <line x1="130" y1="168" x2="130" y2="184" stroke="#000" stroke-width="1" marker-end="url(#arr2)"/>
  <text x="172" y="180" font-family="Times New Roman, serif" font-size="9" font-weight="bold">ACCEPT</text>
  <rect x="52" y="186" width="156" height="20" fill="#fafafa" stroke="#000" stroke-width="0.9"/>
  <text x="130" y="200" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">TCP/IP Stack (tcpip.sys)</text>
  <rect x="52" y="210" width="156" height="20" fill="#ffffff" stroke="#000" stroke-width="0.9"/>
  <text x="130" y="224" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">IIS 10.0 / HTTP.sys (80, 443)</text>

  <!-- Host 2 (WEB02 - Drops) -->
  <rect x="245" y="70" width="190" height="168" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="340" y="86" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">WEB02 (Priority 2)</text>
  <rect x="262" y="94" width="156" height="24" fill="#fafafa" stroke="#000" stroke-width="0.9"/>
  <text x="340" y="110" font-family="Times New Roman, serif" font-size="10" text-anchor="middle">NIC Miniport Driver (vmxnet3)</text>
  <line x1="340" y1="118" x2="340" y2="132" stroke="#000" stroke-width="1" marker-end="url(#arr2)"/>
  <rect x="262" y="134" width="156" height="34" fill="#e9e9e9" stroke="#000" stroke-width="1.2"/>
  <text x="340" y="149" font-family="Times New Roman, serif" font-size="10" font-weight="bold" text-anchor="middle">wlbs.sys (NDIS Filter)</text>
  <text x="340" y="162" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Hash(Tuple) mod 60 -> Not Owned</text>
  <line x1="340" y1="168" x2="340" y2="180" stroke="#000" stroke-width="1" stroke-dasharray="3,2"/>
  <text x="340" y="194" font-family="Times New Roman, serif" font-size="9.5" font-style="italic" text-anchor="middle">Frame Silently Dropped in Kernel</text>
  <rect x="262" y="210" width="156" height="20" fill="#ffffff" stroke="#666" stroke-width="0.8" stroke-dasharray="3,2"/>
  <text x="340" y="224" font-family="Times New Roman, serif" font-size="9.5" fill="#444" text-anchor="middle">TCP/IP &amp; IIS (Not Notified)</text>

  <!-- Host 3 (WEB03 - Drops) -->
  <rect x="455" y="70" width="190" height="168" fill="#ffffff" stroke="#000" stroke-width="1"/>
  <text x="550" y="86" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">WEB03 (Priority 3)</text>
  <rect x="472" y="94" width="156" height="24" fill="#fafafa" stroke="#000" stroke-width="0.9"/>
  <text x="550" y="110" font-family="Times New Roman, serif" font-size="10" text-anchor="middle">NIC Miniport Driver (vmxnet3)</text>
  <line x1="550" y1="118" x2="550" y2="132" stroke="#000" stroke-width="1" marker-end="url(#arr2)"/>
  <rect x="472" y="134" width="156" height="34" fill="#e9e9e9" stroke="#000" stroke-width="1.2"/>
  <text x="550" y="149" font-family="Times New Roman, serif" font-size="10" font-weight="bold" text-anchor="middle">wlbs.sys (NDIS Filter)</text>
  <text x="550" y="162" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Hash(Tuple) mod 60 -> Not Owned</text>
  <line x1="550" y1="168" x2="550" y2="180" stroke="#000" stroke-width="1" stroke-dasharray="3,2"/>
  <text x="550" y="194" font-family="Times New Roman, serif" font-size="9.5" font-style="italic" text-anchor="middle">Frame Silently Dropped in Kernel</text>
  <rect x="472" y="210" width="156" height="20" fill="#ffffff" stroke="#666" stroke-width="0.8" stroke-dasharray="3,2"/>
  <text x="550" y="224" font-family="Times New Roman, serif" font-size="9.5" fill="#444" text-anchor="middle">TCP/IP &amp; IIS (Not Notified)</text>
</svg>
"""

SVG_FIG3 = """
<svg viewBox="0 0 680 185" xmlns="http://www.w3.org/2000/svg" style="width:94%;max-width:640px;height:auto;display:block;margin:0 auto;">
  <defs>
    <marker id="arr3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#000"/>
    </marker>
  </defs>
  <!-- States -->
  <rect x="20" y="65" width="122" height="52" rx="6" fill="#f7f7f7" stroke="#000" stroke-width="1.2"/>
  <text x="81" y="88" font-family="Times New Roman, serif" font-size="11.5" font-weight="bold" text-anchor="middle">STOPPED</text>
  <text x="81" y="104" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">No VIP Traffic Handled</text>

  <rect x="195" y="65" width="136" height="52" rx="6" fill="#efefef" stroke="#000" stroke-width="1.2"/>
  <text x="263" y="88" font-family="Times New Roman, serif" font-size="11.5" font-weight="bold" text-anchor="middle">CONVERGING</text>
  <text x="263" y="104" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Recomputing 60-Bin Map</text>

  <rect x="385" y="65" width="136" height="52" rx="6" fill="#ffffff" stroke="#000" stroke-width="1.8"/>
  <text x="453" y="88" font-family="Times New Roman, serif" font-size="11.5" font-weight="bold" text-anchor="middle">CONVERGED</text>
  <text x="453" y="104" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Heartbeat Every 1000 ms</text>

  <rect x="556" y="65" width="110" height="52" rx="6" fill="#f7f7f7" stroke="#000" stroke-width="1.2"/>
  <text x="611" y="88" font-family="Times New Roman, serif" font-size="11.5" font-weight="bold" text-anchor="middle">DRAINING</text>
  <text x="611" y="104" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Finish Active TCP</text>

  <!-- Transitions -->
  <line x1="142" y1="91" x2="193" y2="91" stroke="#000" stroke-width="1" marker-end="url(#arr3)"/>
  <text x="167" y="82" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Start Node</text>

  <line x1="331" y1="84" x2="383" y2="84" stroke="#000" stroke-width="1" marker-end="url(#arr3)"/>
  <text x="357" y="75" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">Consistent</text>
  <text x="357" y="64" font-family="Times New Roman, serif" font-size="8.5" text-anchor="middle">Event ID 29</text>

  <line x1="385" y1="100" x2="333" y2="100" stroke="#000" stroke-width="1" marker-end="url(#arr3)"/>
  <text x="359" y="114" font-family="Times New Roman, serif" font-size="8.5" text-anchor="middle">5 Missed HBs</text>
  <text x="359" y="125" font-family="Times New Roman, serif" font-size="8.5" text-anchor="middle">or Rule Edit</text>

  <line x1="521" y1="91" x2="554" y2="91" stroke="#000" stroke-width="1" marker-end="url(#arr3)"/>
  <text x="538" y="81" font-family="Times New Roman, serif" font-size="9" text-anchor="middle">-Drain</text>

  <!-- Draining back to Stopped (bottom arc) -->
  <path d="M 611 117 L 611 162 L 81 162 L 81 119" fill="none" stroke="#000" stroke-width="1" marker-end="url(#arr3)"/>
  <text x="346" y="156" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">All Established TCP Sessions Closed (Zero Dropped Client Requests)</text>

  <!-- Converged direct Stop (top arc) -->
  <path d="M 453 65 L 453 26 L 81 26 L 81 63" fill="none" stroke="#000" stroke-width="1" stroke-dasharray="4,2" marker-end="url(#arr3)"/>
  <text x="267" y="20" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">Abrupt Stop / Host Crash (Immediate Heartbeat Loss -> Remaining Hosts Re-Converge in ~5 s)</text>
</svg>
"""

SVG_FIG4 = """
<svg viewBox="0 0 680 285" xmlns="http://www.w3.org/2000/svg" style="width:95%;max-width:650px;height:auto;display:block;margin:0 auto;">
  <defs>
    <marker id="arr4" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#000"/>
    </marker>
  </defs>
  <!-- Top: Client & Host -->
  <rect x="30" y="10" width="215" height="44" fill="#f7f7f7" stroke="#000" stroke-width="1.2"/>
  <text x="137" y="28" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">External Client (CLIENT01)</text>
  <text x="137" y="44" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">VMnet1: 192.168.131.50/24 (Edge + curl)</text>

  <rect x="435" y="10" width="215" height="44" fill="#f7f7f7" stroke="#000" stroke-width="1.2"/>
  <text x="542" y="28" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">VMware Host / Admin Console</text>
  <text x="542" y="44" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">VMnet1 (.1) &amp; VMnet8 NAT (.1 / GW .2)</text>

  <!-- Cluster Bus (VMnet1) -->
  <line x1="137" y1="54" x2="137" y2="82" stroke="#000" stroke-width="1.2" marker-end="url(#arr4)"/>
  <line x1="505" y1="54" x2="505" y2="82" stroke="#000" stroke-width="1" stroke-dasharray="3,2"/>
  <rect x="20" y="84" width="640" height="30" fill="#ececec" stroke="#000" stroke-width="1.3"/>
  <text x="340" y="103" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">VMnet1 (Host-Only) — NLB Cluster Segment: 192.168.131.0/24 | Cluster VIP: 192.168.131.100 (Multicast 03-BF-C0-A8-83-64)</text>

  <!-- Vertical drops from VMnet1 to 3 nodes -->
  <line x1="120" y1="114" x2="120" y2="140" stroke="#000" stroke-width="1.2" marker-end="url(#arr4)"/>
  <line x1="340" y1="114" x2="340" y2="140" stroke="#000" stroke-width="1.2" marker-end="url(#arr4)"/>
  <line x1="560" y1="114" x2="560" y2="140" stroke="#000" stroke-width="1.2" marker-end="url(#arr4)"/>

  <!-- WEB01 -->
  <rect x="28" y="142" width="184" height="78" fill="#ffffff" stroke="#000" stroke-width="1.2"/>
  <text x="120" y="159" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">WEB01 (Priority 1 / Default)</text>
  <text x="120" y="175" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">NIC2 NLB-Cluster: 192.168.131.11</text>
  <text x="120" y="190" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">NIC1 Mgmt: 192.168.145.11</text>
  <text x="120" y="206" font-family="Times New Roman, serif" font-size="9" font-style="italic" text-anchor="middle">IIS 10.0 (80/443) + Shared SAN Cert</text>

  <!-- WEB02 -->
  <rect x="248" y="142" width="184" height="78" fill="#ffffff" stroke="#000" stroke-width="1.2"/>
  <text x="340" y="159" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">WEB02 (Priority 2)</text>
  <text x="340" y="175" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">NIC2 NLB-Cluster: 192.168.131.12</text>
  <text x="340" y="190" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">NIC1 Mgmt: 192.168.145.12</text>
  <text x="340" y="206" font-family="Times New Roman, serif" font-size="9" font-style="italic" text-anchor="middle">IIS 10.0 (80/443) + Shared SAN Cert</text>

  <!-- WEB03 -->
  <rect x="468" y="142" width="184" height="78" fill="#ffffff" stroke="#000" stroke-width="1.2"/>
  <text x="560" y="159" font-family="Times New Roman, serif" font-size="11" font-weight="bold" text-anchor="middle">WEB03 (Priority 3)</text>
  <text x="560" y="175" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">NIC2 NLB-Cluster: 192.168.131.13</text>
  <text x="560" y="190" font-family="Times New Roman, serif" font-size="9.5" text-anchor="middle">NIC1 Mgmt: 192.168.145.13</text>
  <text x="560" y="206" font-family="Times New Roman, serif" font-size="9" font-style="italic" text-anchor="middle">IIS 10.0 (80/443) + Shared SAN Cert</text>

  <!-- Vertical drops to VMnet8 -->
  <line x1="120" y1="220" x2="120" y2="246" stroke="#000" stroke-width="1" stroke-dasharray="4,2"/>
  <line x1="340" y1="220" x2="340" y2="246" stroke="#000" stroke-width="1" stroke-dasharray="4,2"/>
  <line x1="560" y1="220" x2="560" y2="246" stroke="#000" stroke-width="1" stroke-dasharray="4,2"/>

  <!-- Bottom Management Bus (VMnet8) -->
  <rect x="20" y="246" width="640" height="28" fill="#fafafa" stroke="#000" stroke-width="1" stroke-dasharray="5,3"/>
  <text x="340" y="264" font-family="Times New Roman, serif" font-size="10.5" text-anchor="middle">VMnet8 (NAT) — Dedicated Out-of-Band Management Plane: 192.168.145.0/24 (GW 192.168.145.2 | WinRM / RDP / WMI)</text>
</svg>
"""

TOC_ITEMS = [
    ("I.", "Introduction", "h1"),
    ("1.1", "Web Service Availability in the CIA Triad", "h2"),
    ("1.2", "Single Point of Failure and Denial-of-Service Exposure", "h2"),
    ("1.3", "Project Objectives and Experimental Scope", "h2"),
    ("II.", "Load Balancing Algorithms and Web Server Clusters", "h1"),
    ("2.1", "Static and Dynamic Load Balancing Algorithms", "h2"),
    ("2.2", "Microsoft NLB Stateless 60-Bin Hashing Mechanism", "h2"),
    ("2.3", "Web Server Cluster Architectures and State Synchronization", "h2"),
    ("III.", "Microsoft Windows Server Network Load Balancing", "h1"),
    ("3.1", "NDIS Kernel Intermediate Filter Driver Architecture", "h2"),
    ("3.2", "Cluster Operation Modes: Unicast, Multicast, and IGMP Multicast", "h2"),
    ("3.3", "Core Protocol Features: Port Rules, Affinity, Convergence, and Drainstop", "h2"),
    ("3.4", "Advantages, Limitations, and Web Security Analysis", "h2"),
    ("IV.", "Cluster Installation and Configuration", "h1"),
    ("4.1", "Virtualization Environment, Linked-Clone Build, and Dual-NIC Topology", "h2"),
    ("4.2", "Role Installation and Dual-NIC Network Segmentation", "h2"),
    ("4.3", "IIS Web Application Deployment and Shared SAN TLS Certificate", "h2"),
    ("4.4", "Three-Node NLB Cluster Creation, Port Rules, and VIP Firewall Hardening", "h2"),
    ("V.", "Experimental Demonstration and Web Security Evaluation", "h1"),
    ("5.1", "External Browser Verification Over HTTP and Trusted HTTPS", "h2"),
    ("5.2", "Experiment 1: Client Affinity Comparison (None vs. Single)", "h2"),
    ("5.3", "Experiment 2: Weighted Load Distribution (50 / 30 / 20)", "h2"),
    ("5.4", "Experiments 3 and 4: Graceful Drainstop Failover and Convergence Rejoin", "h2"),
    ("5.5", "Experiments 5 and 6: TLS 1.3, VIP Filtering, Throughput, and Layer-4 Blind Spot", "h2"),
    ("VI.", "Limitations, Production Hardening, and Conclusion", "h1"),
    ("6.1", "Defense-in-Depth Hardening Recommendations", "h2"),
    ("6.2", "Conclusion", "h2"),
    ("", "References", "h1"),
]


def build_toc_html(page_map):
    rows = []
    for num, title, lvl in TOC_ITEMS:
        key = f"{num} {title}".strip()
        pg = page_map.get(key, "00")
        cls = "toc-l1" if lvl == "h1" else "toc-l2"
        label = f"{num} {title}" if num else title
        rows.append(
            f'<div class="toc-row {cls}">'
            f'<span class="toc-label">{label}</span>'
            f'<span class="toc-dots"></span>'
            f'<span class="toc-pg">{pg}</span>'
            f'</div>'
        )
    return "\n".join(rows)


def render_html(page_map):
    logo_uri = b64_img(LOGO_PATH)
    s01 = shot("fig01-vm-system-and-features-web01.png")
    s02 = shot("fig02-dual-nic-ncpa-ipconfig-web01.png")
    s03 = shot("fig03-dual-nic-verify-web02.png")
    s04 = shot("fig04-dual-nic-verify-web03.png")
    s05 = shot("fig05-iis-manager-bindings-web01.png")
    s06 = shot("fig06-shared-tls-certificate-web01.png")
    s07 = shot("fig07-nlbmgr-cluster-parameters.png")
    s08 = shot("fig08-nlbmgr-port-rules.png")
    s09 = shot("fig09-nlbmgr-3nodes-converged.png")
    s10 = shot("fig10-firewall-vip-hardening-web01.png")
    s11 = shot("fig11-edge-browser-http-vip-nodes.png")
    s12 = shot("fig12-edge-browser-https-vip-tls.png")
    s13 = shot("fig13-exp1-conhost-affinity-none-vs-single.png")
    s14 = shot("fig14-exp2-conhost-weights-50-30-20.png")
    s15 = shot("fig15-exp3-nlbmgr-and-conhost-drainstop.png")
    s16 = shot("fig16-exp4-eventvwr-rejoin-convergence.png")
    s17 = shot("fig17-exp5-exp6ab-conhost-tls13-and-portfilter.png")
    s18 = shot("fig18-exp6c-services-and-nlbmgr-l4-blindspot.png")

    toc_html = build_toc_html(page_map)

    return rf"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Web Security Project - Group 7</title>
<style>
  @page {{
    size: A4;
    margin: 22mm 22mm 22mm 22mm;
    @bottom-right {{
      content: counter(page);
      font-family: "Times New Roman", Times, serif;
      font-size: 10.5pt;
      color: #000000;
    }}
  }}
  @page :first {{
    @bottom-right {{
      content: none;
    }}
  }}
  * {{
    box-sizing: border-box;
  }}
  body {{
    font-family: "Times New Roman", Times, serif;
    font-size: 11.5pt;
    line-height: 1.46;
    color: #000000;
    background: #ffffff;
    margin: 0;
    padding: 0;
  }}
  p {{
    text-align: justify;
    margin: 0 0 7pt 0;
  }}
  ul, ol {{
    margin: 2pt 0 8pt 20pt;
    padding: 0;
  }}
  li {{
    text-align: justify;
    margin-bottom: 3.5pt;
  }}
  h1 {{
    font-size: 14pt;
    font-weight: bold;
    color: #000000;
    margin: 14pt 0 6pt 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h2 {{
    font-size: 12pt;
    font-weight: bold;
    color: #000000;
    margin: 10pt 0 4pt 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h3 {{
    font-size: 11.5pt;
    font-weight: bold;
    font-style: italic;
    color: #000000;
    margin: 8pt 0 3pt 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  .page-break {{
    page-break-before: always;
    break-before: page;
  }}
  /* Cover Page */
  .cover {{
    text-align: center;
    padding-top: 12mm;
    min-height: 245mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .cover-univ {{
    font-size: 13pt;
    font-weight: bold;
    letter-spacing: 0.4pt;
    text-transform: uppercase;
    margin-bottom: 4pt;
  }}
  .cover-dept {{
    font-size: 11.5pt;
    margin-bottom: 18mm;
  }}
  .cover-title {{
    font-size: 20pt;
    font-weight: bold;
    text-transform: uppercase;
    line-height: 1.3;
    margin: 0 auto 8pt auto;
    max-width: 155mm;
  }}
  .cover-subtitle {{
    font-size: 13pt;
    line-height: 1.45;
    margin: 0 auto 10pt auto;
    max-width: 150mm;
  }}
  .cover-course {{
    font-size: 12pt;
    font-style: italic;
    margin-bottom: 14mm;
  }}
  .cover-logo {{
    width: 56mm;
    height: auto;
    margin: 0 auto 14mm auto;
    display: block;
  }}
  .cover-members-heading {{
    font-size: 12pt;
    font-style: italic;
    font-weight: bold;
    margin-bottom: 6pt;
  }}
  .cover-members {{
    font-size: 12pt;
    line-height: 1.55;
    margin: 0 auto;
  }}
  .cover-footer {{
    font-size: 11.5pt;
    margin-top: 14mm;
  }}
  /* Table of Contents */
  .toc-title {{
    text-align: center;
    font-size: 14pt;
    font-weight: bold;
    text-transform: uppercase;
    margin: 0 0 12pt 0;
  }}
  .toc-row {{
    display: flex;
    align-items: baseline;
    margin-bottom: 4pt;
    font-size: 11.5pt;
  }}
  .toc-l1 {{
    font-weight: bold;
    margin-top: 6pt;
  }}
  .toc-l2 {{
    padding-left: 16pt;
    font-weight: normal;
  }}
  .toc-dots {{
    flex: 1;
    border-bottom: 1px dotted #000000;
    margin: 0 6pt;
    min-width: 12pt;
  }}
  .toc-pg {{
    min-width: 18pt;
    text-align: right;
  }}
  /* Academic Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8pt 0 4pt 0;
    font-size: 10pt;
    line-height: 1.35;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #000000;
    padding: 4pt 5.5pt;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    font-weight: bold;
    background: #ffffff;
  }}
  .tbl-caption {{
    text-align: center;
    font-style: italic;
    font-size: 10.5pt;
    margin: 2pt 0 10pt 0;
    page-break-before: avoid;
    break-before: avoid;
  }}
  /* Figures */
  figure {{
    margin: 8pt 0 10pt 0;
    text-align: center;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  figure img.shot {{
    max-width: 96%;
    max-height: 82mm;
    width: auto;
    height: auto;
    border: 1px solid #333333;
    display: block;
    margin: 0 auto;
  }}
  figcaption {{
    text-align: center;
    font-style: italic;
    font-size: 10.2pt;
    line-height: 1.35;
    margin-top: 4pt;
    color: #000000;
  }}
  /* Plain-text command blocks (Lab Report Style) */
  pre.cmd {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.6pt;
    line-height: 1.32;
    background: #fafafa;
    border: 1px solid #777777;
    padding: 5pt 7pt;
    margin: 5pt 0 7pt 0;
    white-space: pre-wrap;
    word-break: break-word;
    color: #000000;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 9.8pt;
  }}
  .eq {{
    text-align: center;
    font-style: italic;
    margin: 6pt 0 7pt 0;
    font-size: 11pt;
  }}
  .ref-list {{
    margin: 4pt 0 0 22pt;
    padding: 0;
    font-size: 10.5pt;
    line-height: 1.42;
  }}
  .ref-list li {{
    margin-bottom: 4.5pt;
    text-align: left;
  }}
</style>
</head>
<body>

<!-- ==================== PAGE 1: COVER PAGE ==================== -->
<div class="cover">
  <div>
    <div class="cover-univ">University of Science and Technology of Hanoi</div>
    <div class="cover-dept">Department of Information and Communication Technology</div>
  </div>
  <div>
    <div class="cover-title">Web Server Load Balancing Cluster</div>
    <div class="cover-subtitle">Study of Load Balancing Algorithms and Experimental Evaluation of Microsoft Windows Server Network Load Balancing (NLB)</div>
    <div class="cover-course">Web Security Project &mdash; Topic 7</div>
    <img src="{logo_uri}" alt="USTH Logo" class="cover-logo">
    <div class="cover-members-heading">Members</div>
    <div class="cover-members">
      Nguyễn Minh Kỳ<br>
      Đinh Tiến Luân<br>
      Dương Khánh Linh<br>
      Lê Tùng Lâm
    </div>
  </div>
  <div class="cover-footer">Hanoi, 2026</div>
</div>

<!-- ==================== PAGE 2: TABLE OF CONTENTS ==================== -->
<div class="page-break">
  <div class="toc-title">Table of Contents</div>
  {toc_html}
</div>

<!-- ==================== SECTION I: INTRODUCTION ==================== -->
<div class="page-break">
  <h1>I. Introduction</h1>

  <h2>1.1 Web Service Availability in the CIA Triad</h2>
  <p>Web security is structured around the CIA triad of Confidentiality, Integrity, and Availability. While TLS encryption protects confidentiality in transit and cryptographic signatures or input validation preserve data integrity, availability ensures that legitimate users can reach web applications continuously within acceptable latency bounds. Modern web services host authentication portals, financial APIs, institutional learning platforms, and public information portals whose downtime immediately interrupts operations and erodes user trust. In practice, availability is not merely a performance metric; it is a security property directly targeted by denial-of-service (DoS) campaigns, resource-exhaustion floods, and unscheduled maintenance outages.</p>
  <p>Traditional single-host web server deployments rely on vertical scaling, adding CPU cores, RAM, and faster storage to one operating system instance. Vertical scaling hits both economic and architectural ceilings. Regardless of hardware capacity, a single Windows or Linux server remains vulnerable to kernel panics, operating system patching reboots, network interface failures, and memory leaks in the web application runtime. Horizontal scaling resolves this constraint by grouping multiple independent server nodes behind a unified network endpoint, presenting a single logical service address to external clients while distributing incoming TCP connections across the pool.</p>

  <h2>1.2 Single Point of Failure and Denial-of-Service Exposure</h2>
  <p>A single point of failure (SPOF) occurs whenever the failure or saturation of one component renders the entire web application unreachable. On a solitary IIS web server, a sudden surge of concurrent HTTP connections or a transport-layer SYN flood can exhaust worker threads, ephemeral sockets, or NIC interrupt capacity. Even legitimate operational tasks such as applying monthly security updates or rotating TLS certificates force complete service interruption unless traffic can be transparently shifted to peer hosts.</p>
  <p>Clustering eliminates the web-tier SPOF by running identical copies of web content, application configuration, and TLS certificates across two or more servers. A load balancing mechanism continuously maps client requests onto healthy nodes and automatically detects node loss so surviving members absorb the load. Furthermore, separating public client traffic from internal administrative interfaces prevents attackers who can reach the web Virtual IP (VIP) from directly targeting management protocols such as SMB, RDP, RPC, or WinRM.</p>

  <h2>1.3 Project Objectives and Experimental Scope</h2>
  <p>This report addresses Topic 7 of the Web Security Project with three interconnected objectives. First, it reviews static and dynamic load balancing algorithms and compares major web server cluster architectures across DNS, Layer-4 transport, and Layer-7 application tiers. Second, it examines the internal kernel architecture, operation modes, convergence protocol, and security boundaries of Microsoft Windows Server Network Load Balancing (NLB). Third, it documents the complete end-to-end deployment and experimental verification of a three-node Windows Server 2022 IIS 10.0 NLB cluster (<code>WEB01</code>, <code>WEB02</code>, and <code>WEB03</code>) built in VMware Workstation Pro using dual-NIC segmentation, Multicast mode, shared SAN TLS 1.3 certificates, and host-based firewall hardening.</p>
  <p>Every configuration step and experimental claim in Sections IV and V is supported by direct screenshots captured live inside the running Windows Server 2022 virtual machines and an isolated external test client (<code>CLIENT01</code>). Beyond confirming load distribution and zero-downtime <code>Drainstop</code> failover, the evaluation deliberately tests a critical security and reliability blind spot of Layer-4 load balancers: stopping the IIS service (<code>W3SVC</code>) on one host while keeping its operating system online to observe how NLB responds.</p>

<!-- ==================== SECTION II: ALGORITHMS & CLUSTERS ==================== -->
  <h1>II. Load Balancing Algorithms and Web Server Clusters</h1>

  <h2>2.1 Static and Dynamic Load Balancing Algorithms</h2>
  <p>A load balancing algorithm determines which backend server receives each incoming network flow or HTTP request. Algorithms are divided into <i>static</i> schemes, which dispatch traffic without consulting live server utilization telemetry, and <i>dynamic</i> schemes, which continuously monitor active connection counts, latency, or host resource metrics before making a routing decision.</p>
  <ul>
    <li><b>Round Robin (RR):</b> Assigns successive requests sequentially across servers <i>S<sub>1</sub>, S<sub>2</sub>, &hellip;, S<sub>N</sub></i> in cyclic order: <code>idx = k mod N</code>. Round Robin has O(1) computational cost and requires no backend probing, making it effective when all nodes have identical hardware and request processing times are uniform. However, it performs poorly when requests vary heavily in CPU cost or when backend servers are heterogeneous.</li>
    <li><b>Weighted Round Robin (WRR):</b> Extends Round Robin by assigning each server <i>S<sub>i</sub></i> an integer weight <i>w<sub>i</sub></i> proportional to its compute capacity. Over a cycle of length <i>W = &Sigma; w<sub>i</sub></i>, node <i>S<sub>i</sub></i> receives fraction <i>w<sub>i</sub> / W</i> of incoming requests. Smooth WRR interleaves selections to avoid sending long bursts to the highest-weight node.</li>
    <li><b>Source IP / Tuple Hashing:</b> Computes a deterministic hash <i>h(src_ip) mod N</i> (or over the 4-tuple <code>src_ip, src_port, dst_ip, dst_port</code>) to select the target server. Hashing over source IP alone guarantees natural session affinity without storing a central session table, which reduces memory overhead and resists state-exhaustion attacks. Its weakness is skew when many users sit behind a single corporate NAT gateway or carrier-grade NAT IP.</li>
    <li><b>Least Connections (LC) and Weighted Least Connections (WLC):</b> Dynamically routes each new connection to the node minimizing active connections <i>C<sub>i</sub></i> (for LC) or normalized load ratio <i>C<sub>i</sub> / w<sub>i</sub></i> (for WLC). These algorithms handle long-lived TCP streams, WebSockets, and uneven dynamic API latency substantially better than static Round Robin, at the expense of maintaining per-node active connection state on the dispatcher.</li>
    <li><b>Least Response Time (LRT):</b> Selects the server minimizing the product or weighted combination of active connections and exponentially weighted moving average HTTP response time (TTFB). LRT automatically steers traffic away from a node experiencing garbage-collection pauses or disk contention.</li>
    <li><b>Resource-Based (Adaptive) Load Balancing:</b> Relies on lightweight agents installed on backend servers that report real-time CPU utilization, memory pressure, and IIS request queue depth to the controller. While highly accurate for heterogeneous enterprise workloads, agent polling introduces feedback delay and an additional management surface that must be authenticated and encrypted.</li>
  </ul>

  <table>
    <thead>
      <tr>
        <th style="width:17%;">Algorithm</th>
        <th style="width:10%;">Category</th>
        <th style="width:24%;">Selection Criterion</th>
        <th style="width:25%;">Primary Strengths</th>
        <th style="width:24%;">Limitations / Security Notes</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>Round Robin</b></td>
        <td>Static</td>
        <td>Cyclic index <code>k mod N</code></td>
        <td>O(1) overhead; zero backend state required</td>
        <td>Ignores heavy requests and heterogeneous server capacity</td>
      </tr>
      <tr>
        <td><b>Weighted Round Robin</b></td>
        <td>Static</td>
        <td>Proportional share <code>w<sub>i</sub> / &Sigma;w</code></td>
        <td>Matches unequal hardware sizes predictably</td>
        <td>Cannot adapt to sudden runtime slowdowns on a node</td>
      </tr>
      <tr>
        <td><b>Source IP / Tuple Hash</b></td>
        <td>Static</td>
        <td><code>Hash(IP [, Port])</code></td>
        <td>Stateless affinity; immune to central state-table flood</td>
        <td>NAT gateways cause skew under IP-only hashing</td>
      </tr>
      <tr>
        <td><b>Least Connections</b></td>
        <td>Dynamic</td>
        <td><code>min(C<sub>i</sub>)</code></td>
        <td>Balances uneven connection durations effectively</td>
        <td>Requires stateful tracking; fast-failing node can attract flood</td>
      </tr>
      <tr>
        <td><b>Weighted Least Conn.</b></td>
        <td>Dynamic</td>
        <td><code>min(C<sub>i</sub> / w<sub>i</sub>)</code></td>
        <td>Combines hardware weights with live concurrency</td>
        <td>Slightly higher dispatcher CPU and state memory cost</td>
      </tr>
      <tr>
        <td><b>Least Response Time</b></td>
        <td>Dynamic</td>
        <td><code>min(TTFB<sub>i</sub>, C<sub>i</sub>)</code></td>
        <td>Detects application stalls and backend DB latency</td>
        <td>Requires active Layer-7 probing; probe overhead</td>
      </tr>
      <tr>
        <td><b>Resource-Based</b></td>
        <td>Dynamic</td>
        <td>Agent CPU / RAM / Queue</td>
        <td>Accurate reflection of OS-level saturation</td>
        <td>Agent polling lag; expands internal management surface</td>
      </tr>
    </tbody>
  </table>
  <div class="tbl-caption">Table 1: Comparison of Static and Dynamic Load Balancing Algorithms</div>

  <h2>2.2 Microsoft NLB Stateless 60-Bin Hashing Mechanism</h2>
  <p>Unlike centralized load balancers that maintain an active connection table in memory, Microsoft Windows Server NLB implements a fully distributed, stateless hash-mapping algorithm executed independently inside the network driver of every cluster node. Upon convergence, the cluster divides the output space of a proprietary 32-bit hash function into exactly 60 equal buckets (bins), indexed <code>0</code> through <code>59</code>. Each active host claims an exclusive, non-overlapping subset of bins strictly proportional to its configured load weight for a given port rule:</p>
  <div class="eq">Bins(S<sub>i</sub>) = round( 60 &times; w<sub>i</sub> / &Sigma;<sub>j=1..N</sub> w<sub>j</sub> )</div>
  <p>For a three-node cluster configured with <code>Equal</code> load distribution, each host owns exactly 20 bins (33.33% of the hash space). When configured with custom weights of 50, 30, and 20, <code>WEB01</code> owns 30 bins (50.0%), <code>WEB02</code> owns 18 bins (30.0%), and <code>WEB03</code> owns 12 bins (20.0%). Because every node computes the exact same deterministic hash over incoming packets and agrees on the 60-bin ownership map during convergence, exactly one node accepts each packet while all peer nodes drop it immediately in kernel space without any inter-node forwarding.</p>
  <p>The input tuple fed into the hash function depends directly on the configured <b>Client Affinity</b> mode of the matching port rule:</p>
  <ul>
    <li><b>Affinity = None:</b> Hashes the client source IP address <i>and</i> client ephemeral TCP source port <code>Hash(SrcIP, SrcPort) mod 60</code>. Every new TCP connection from the same client selects a fresh ephemeral port and therefore distributes statistically across all active nodes.</li>
    <li><b>Affinity = Single:</b> Hashes only the full 32-bit client source IPv4 address <code>Hash(SrcIP) mod 60</code>. All TCP connections originating from a given client IP deterministically land on the exact same node until cluster membership changes.</li>
    <li><b>Affinity = Network (Class C):</b> Hashes only the upper 24 bits of the client IPv4 address <code>Hash(SrcIP &amp; 255.255.255.0) mod 60</code>, pinning clients behind multi-IP proxy farms within the same <code>/24</code> prefix to one server.</li>
  </ul>

  <h2>2.3 Web Server Cluster Architectures and State Synchronization</h2>
  <p>Web server clusters are deployed using three primary traffic distribution architectures, each exhibiting distinct tradeoffs between throughput, observability, and web security controls. <b>DNS Round Robin</b> returns multiple <code>A</code> or <code>AAAA</code> records in rotated order, costing nothing in network hardware but providing no health checks because client resolvers cache stale records until DNS TTL expires. <b>Layer-4 Transport Load Balancing</b> (such as Windows NLB or Linux IPVS) inspects only IP and TCP/UDP headers, forwarding packets at line rate without terminating TLS. <b>Layer-7 Application Reverse Proxies</b> (such as NGINX, HAProxy, Envoy, or IIS Application Request Routing) terminate the client TCP and TLS sessions, parse full HTTP headers, cookies, and URIs, enforce Web Application Firewall (WAF) rules, and open separate backend connections.</p>

  <figure>
    {SVG_FIG1}
    <figcaption>Figure 1: Layer-4 Transport-Level Load Balancing vs. Layer-7 Application-Level Reverse Proxy Architecture</figcaption>
  </figure>

  <table>
    <thead>
      <tr>
        <th style="width:18%;">Dimension</th>
        <th style="width:24%;">DNS Round Robin</th>
        <th style="width:28%;">Layer-4 NLB / Transport LB</th>
        <th style="width:30%;">Layer-7 Reverse Proxy / WAF</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>OSI Inspection Layer</b></td>
        <td>Resolution phase only</td>
        <td>Layer 3/4 (IP, TCP/UDP port)</td>
        <td>Layer 7 (HTTP method, URI, headers, cookies)</td>
      </tr>
      <tr>
        <td><b>TLS Handling</b></td>
        <td>End-to-end on web nodes</td>
        <td>End-to-end (identical cert on all nodes)</td>
        <td>Terminated at proxy (centralized cert &amp; inspection)</td>
      </tr>
      <tr>
        <td><b>Failure Detection</b></td>
        <td>None (bound by DNS TTL)</td>
        <td>OS/NIC heartbeat (~5 s); no HTTP check</td>
        <td>Active HTTP <code>/health</code> status-code probes</td>
      </tr>
      <tr>
        <td><b>Single Point of Failure</b></td>
        <td>None if authoritative DNS redundant</td>
        <td>None (peer-to-peer distributed kernel driver)</td>
        <td>Proxy itself is SPOF unless paired with VRRP/NLB</td>
      </tr>
      <tr>
        <td><b>Security Inspection</b></td>
        <td>None</td>
        <td>Port/protocol filtering and host firewalls only</td>
        <td>WAF signatures, rate-limiting, header sanitization</td>
      </tr>
    </tbody>
  </table>
  <div class="tbl-caption">Table 2: Comparison of Web Server Cluster Load Balancing Architectures</div>

  <p>Regardless of the load balancing tier, running multiple web servers behind one domain name imposes strict synchronization requirements. Static HTML, scripts, and IIS configuration files must remain identical across nodes using tools such as Microsoft Shared Configuration, DFS Replication (DFSR), or CI/CD deployment pipelines. For HTTPS on a Layer-4 cluster where TLS terminates directly on each backend server, every node must possess the exact same X.509 certificate and private key bound to TCP port 443; mismatched certificates cause intermittent browser TLS warnings and break TLS session resumption. Finally, authenticated web applications should externalize session state into a shared store (such as Redis or SQL Server) or use stateless signed tokens (JWT) rather than relying solely on in-memory ASP.NET sessions and sticky IP affinity.</p>

<!-- ==================== SECTION III: WINDOWS SERVER NLB ==================== -->
  <h1 class="page-break">III. Microsoft Windows Server Network Load Balancing</h1>

  <h2>3.1 NDIS Kernel Intermediate Filter Driver Architecture</h2>
  <p>Microsoft Windows Server Network Load Balancing is an operating-system-native clustering technology introduced in Windows NT 4.0 (originally named WLBS) and included as a standard feature in Windows Server 2022. Its defining architectural trait is the complete absence of a dedicated front-end dispatcher appliance. Instead, NLB runs as a kernel-mode Network Driver Interface Specification (NDIS) intermediate filter driver (<code>wlbs.sys</code>) inserted directly between the NIC miniport driver and the Windows TCP/IP protocol driver (<code>tcpip.sys</code>) on every participating server.</p>
  <p>All cluster hosts share a common Cluster Virtual IP (VIP) address and a common Cluster MAC address on their cluster-facing network interface. When a client sends an Ethernet frame destined for the cluster VIP, the Layer-2 switch delivers an identical copy of that frame simultaneously to every node in the cluster. Each host's NIC accepts the frame and hands it upward to <code>wlbs.sys</code>. Within microseconds, <code>wlbs.sys</code> evaluates its deterministic 60-bin hash table against the packet's source IP and port. The single host that owns the resulting bin passes the packet upward to <code>tcpip.sys</code> and IIS (<code>HTTP.sys</code>); all other hosts silently discard the frame inside the kernel filter before it ever reaches the TCP/IP stack. Outgoing responses flow directly from the selected server back to the client via standard IP routing (direct server return).</p>

  <figure>
    {SVG_FIG2}
    <figcaption>Figure 2: Internal Architecture of the Windows Server NLB Kernel Filter Driver (wlbs.sys) in the NDIS Stack</figcaption>
  </figure>

  <p>This parallel-filtering design delivers high linear scalability up to Microsoft's supported limit of 32 hosts per cluster while eliminating the load balancer itself as a single point of failure. Because no single server proxies traffic for its peers, cluster throughput scales with aggregate NIC and CPU capacity across all active members.</p>

  <h2>3.2 Cluster Operation Modes: Unicast, Multicast, and IGMP Multicast</h2>
  <p>Windows Server NLB supports three Layer-2 operation modes that govern how the Cluster MAC address is constructed and how physical or virtual Ethernet switches deliver traffic to all cluster nodes simultaneously.</p>
  <ul>
    <li><b>Unicast Mode (<code>02-BF-xx-xx-xx-xx</code>):</b> NLB overwrites the burned-in factory MAC address of the cluster NIC on every node with the exact same locally administered unicast MAC derived from the VIP (for <code>192.168.131.100</code>, <code>02-BF-C0-A8-83-64</code>). To prevent switches from learning that identical MAC on a single port, NLB masks each node's source MAC on outbound frames with a unique bogus value (<code>02-0h-xx-xx-xx-xx</code>), forcing the switch to treat the Cluster MAC as unknown unicast and flood inbound frames to all ports in the VLAN. A major operational drawback is that cluster hosts sharing the same Unicast MAC cannot communicate directly with each other over the cluster NIC, mandating a second dedicated network adapter for inter-node management and synchronization. Furthermore, hypervisors such as VMware ESXi and Workstation drop frames with spoofed MAC addresses unless promiscuous mode and forged transmits are explicitly enabled.</li>
    <li><b>Multicast Mode (<code>03-BF-xx-xx-xx-xx</code>):</b> NLB preserves each node's original factory unicast MAC address for dedicated IP traffic and attaches a shared Layer-2 multicast MAC address (<code>03-BF-C0-A8-83-64</code> for <code>192.168.131.100</code>) as a secondary receive address on the NIC. ARP replies for the VIP return this multicast MAC (unicast IP mapped to multicast MAC, an intentionally non-standard RFC 1812 construct). Because each node retains its unique factory MAC, nodes can communicate freely with each other and with the hypervisor host without MAC spoofing conflicts, making Multicast mode the recommended default for virtualized VMware and Hyper-V clusters. On physical Cisco or Juniper routers, administrators must configure a static ARP entry binding the VIP to the <code>03-BF</code> MAC because many hardware routers reject dynamic ARP replies containing multicast MACs for security reasons.</li>
    <li><b>IGMP Multicast Mode (<code>01-00-5E-7F-xx-xx</code>):</b> Uses an IEEE/IANA-compliant multicast MAC prefix (<code>01-00-5E</code>) and instructs NLB nodes to emit periodic IGMP membership join reports for multicast group <code>239.255.x.y</code>. Switches supporting IGMP snooping then restrict cluster traffic flooding strictly to the switch ports hosting active NLB nodes, preventing unnecessary broadcast overhead on unrelated VLAN ports.</li>
  </ul>

  <table>
    <thead>
      <tr>
        <th style="width:18%;">Property</th>
        <th style="width:27%;">Unicast Mode</th>
        <th style="width:28%;">Multicast Mode (Lab Choice)</th>
        <th style="width:27%;">IGMP Multicast Mode</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>Cluster MAC Prefix</b></td>
        <td><code>02-BF-xx-xx-xx-xx</code></td>
        <td><code>03-BF-xx-xx-xx-xx</code></td>
        <td><code>01-00-5E-7F-xx-xx</code></td>
      </tr>
      <tr>
        <td><b>Original NIC MAC</b></td>
        <td>Overwritten by Cluster MAC</td>
        <td>Preserved for Dedicated IP</td>
        <td>Preserved for Dedicated IP</td>
      </tr>
      <tr>
        <td><b>Inter-Node Comm.</b></td>
        <td>Blocked on single NIC (needs 2 NICs)</td>
        <td>Supported on same NIC</td>
        <td>Supported on same NIC</td>
      </tr>
      <tr>
        <td><b>Switch Flooding Scope</b></td>
        <td>All ports in VLAN (unknown unicast)</td>
        <td>All ports in VLAN (unless static CAM)</td>
        <td>Restricted to IGMP-joined switch ports</td>
      </tr>
      <tr>
        <td><b>Hypervisor Compatibility</b></td>
        <td>Poor (MAC spoofing conflicts)</td>
        <td>Excellent (native VMware / Hyper-V)</td>
        <td>Requires IGMP-snooping vSwitch</td>
      </tr>
    </tbody>
  </table>
  <div class="tbl-caption">Table 3: Comparison of Windows Server NLB Cluster Operation Modes</div>

  <h2>3.3 Core Protocol Features: Port Rules, Affinity, Convergence, and Drainstop</h2>
  <p>Traffic filtering policy in NLB is governed by <b>Port Rules</b>, each specifying a VIP scope, TCP/UDP port range, filtering mode (<code>Multiple host</code>, <code>Single host</code>, or <code>Disabled</code>), load weight distribution, and Client Affinity. Every node in the cluster must maintain an identical list of port rules; if any host holds conflicting port ranges or affinity values, NLB flags that host as <code>Misconfigured</code> and excludes it from convergence until rules match.</p>
  <p>A subtle interaction occurs between NLB Client Affinity and <b>HTTP/1.1 persistent connections (Keep-Alive)</b>. Because NLB operates strictly at Layer 4, it assigns an entire TCP connection upon observing the initial <code>TCP SYN</code> packet. Even when Port 80 is configured with <code>Affinity = None</code>, a browser or CLI client that reuses one persistent TCP socket for 100 consecutive HTTP GET requests will see all 100 responses served by the same backend host. Only when new TCP connections are established with fresh ephemeral source ports (such as multiple users, parallel browser sockets, or explicit <code>Connection: close</code> headers) does <code>Affinity = None</code> distribute requests evenly across nodes. Conversely, for HTTPS on TCP port 443, configuring <code>Affinity = Single</code> allows a client IP to reuse cached TLS session tickets across multiple short-lived sockets on the same server, reducing full asymmetric handshake CPU cost.</p>
  <p>Cluster membership health is coordinated through lightweight UDP/IP heartbeat broadcasts emitted every <code>1000 ms</code> (<code>AliveMsgPeriod</code>) over the cluster interface. Each heartbeat carries the sender's unique Host Priority (1&ndash;32), current host map, and port-rule signature. If a host misses five consecutive heartbeats (<code>AliveMsgTolerance = 5</code>, totaling 5 seconds) or an administrator adds, stops, or modifies a node, all surviving nodes enter the <b>Converging</b> state. During convergence, hosts exchange updated membership vectors, elect the surviving node with the lowest Host Priority number as the <b>Default Host</b>, recalculate the 60-bin ownership map, log <code>Event ID 29</code> under provider <code>Microsoft-Windows-NLB</code> in the Windows System log, and resume normal traffic handling within seconds. Existing TCP connections on unaffected nodes continue uninterrupted.</p>

  <figure>
    {SVG_FIG3}
    <figcaption>Figure 3: Windows NLB Cluster Heartbeat and Convergence State Machine</figcaption>
  </figure>

  <p>For planned maintenance such as IIS patching or OS updates, NLB provides the <b>Drainstop</b> command (<code>Stop-NlbClusterNode -Drain</code>). Unlike an abrupt <code>Stop</code>, which immediately terminates active TCP sessions on the target node, <code>Drainstop</code> instructs the node to reject all new TCP connections (causing peers to converge and immediately absorb new traffic) while allowing already-established connections on the draining host to finish cleanly before transitioning to the <code>Stopped</code> state.</p>

  <h2>3.4 Advantages, Limitations, and Web Security Analysis</h2>
  <p>From an operational standpoint, Windows Server NLB offers compelling strengths: zero additional licensing cost beyond Windows Server, minimal kernel latency, linear horizontal scaling up to 32 nodes, built-in zero-downtime <code>Drainstop</code> maintenance, and native PowerShell automation via the <code>NetworkLoadBalancingClusters</code> module. Because it requires no external hardware appliance, small-to-medium organizations can deploy high-availability IIS clusters rapidly.</p>
  <p>However, a security-focused audit reveals four concrete architectural limitations that must be accounted for in production designs:</p>
  <ol>
    <li><b>Lack of Layer-7 Application Health Probing:</b> NLB heartbeats verify only that the Windows kernel and <code>wlbs.sys</code> driver are alive. If the IIS web service (<code>W3SVC</code>) crashes, an application pool hangs with HTTP <code>503</code> errors, or a TLS binding breaks while the OS remains online, NLB keeps routing roughly <i>1/N</i> of all client traffic straight into the broken host. This limitation is explicitly proven experimentally in Section 5.5.</li>
    <li><b>Switch Port Flooding and Eavesdropping Risk:</b> Both Unicast and plain Multicast NLB intentionally replicate every inbound client packet to all ports in the cluster VLAN. If unrelated servers or untrusted workstations share the same VLAN, those devices receive copies of cluster traffic and can observe unencrypted HTTP requests or saturate their NICs. Isolating cluster NICs on a dedicated VLAN and enforcing HTTPS (TLS 1.3) end-to-end are mandatory mitigations.</li>
    <li><b>No Layer-7 Attack Inspection or Rate Limiting:</b> Operating at Layer 4, NLB cannot inspect HTTP payloads to block SQL injection, Cross-Site Scripting (XSS), slowloris HTTP header exhaustion, or credential-stuffing bots.</li>
    <li><b>Expanded Host Firewall Responsibility:</b> Because the Cluster VIP is bound directly to every web server's TCP/IP stack, any port left open in Windows Firewall on the cluster interface becomes reachable through the VIP. Restricting inbound VIP rules strictly to TCP 80 and 443 and moving WinRM, RDP, SMB, and WMI exclusively to a segmented management network is critical to prevent lateral movement.</li>
  </ol>

<!-- ==================== SECTION IV: INSTALLATION & CONFIGURATION ==================== -->
  <h1 class="page-break">IV. Cluster Installation and Configuration</h1>

  <h2>4.1 Virtualization Environment, Linked-Clone Build, and Dual-NIC Topology</h2>
  <p>The experimental three-node cluster was deployed on VMware Workstation Pro 25 running on a Windows 11 host. Rather than performing three separate manual operating system installations, a reproducible <b>Golden Base VM + Sysprep + Linked Clone</b> workflow was adopted. First, a base virtual machine (<code>Win2022-Base</code>) was installed from the official Microsoft Windows Server 2022 Standard Evaluation ISO (<code>WinServer2022_Eval_x64.iso</code>, Desktop Experience), equipped with VMware Tools, IIS 10.0, NLB, and RSAT-NLB management utilities. The base image was generalized via <code>sysprep.exe /generalize /oobe /shutdown</code> to guarantee unique Security Identifiers (SIDs) across all clones, and a snapshot named <code>Clean-Base</code> was captured. Three linked clones (<code>WEB01</code>, <code>WEB02</code>, and <code>WEB03</code>) plus one external client virtual machine (<code>CLIENT01</code>) were then spawned from <code>Clean-Base</code>, conserving host disk space while maintaining full OS isolation.</p>
  <p>Each cluster server was provisioned with <b>two virtual network adapters</b> to establish strict separation between the client-facing data plane and the administrative control plane, as illustrated in Figure 4 and summarized in Table 4. <code>NIC1 (Mgmt)</code> connects to <code>VMnet8</code> (NAT, <code>192.168.145.0/24</code>) with default gateway <code>192.168.145.2</code> for WinRM, RDP, and administrative access. <code>NIC2 (NLB-Cluster)</code> connects to <code>VMnet1</code> (Host-Only, <code>192.168.131.0/24</code>) with <b>no default gateway</b>, preventing asymmetric routing loops while carrying all Cluster VIP traffic (<code>192.168.131.100</code>) and NLB heartbeats.</p>

  <figure>
    {SVG_FIG4}
    <figcaption>Figure 4: Dual-NIC Laboratory Network Topology in VMware Workstation Pro (VMnet8 Management vs. VMnet1 NLB Cluster)</figcaption>
  </figure>

  <table>
    <thead>
      <tr>
        <th style="width:13%;">VM Name</th>
        <th style="width:14%;">Role / Priority</th>
        <th style="width:15%;">vCPU / RAM</th>
        <th style="width:20%;">NIC1 Mgmt (VMnet8)</th>
        <th style="width:21%;">NIC2 Cluster (VMnet1)</th>
        <th style="width:17%;">Shared VIP</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>WEB01</b></td>
        <td>NLB Node 1 (Default)</td>
        <td>2 vCPU / 2 GB</td>
        <td><code>192.168.145.11/24</code> (GW .2)</td>
        <td><code>192.168.131.11/24</code> (No GW)</td>
        <td><code>192.168.131.100</code></td>
      </tr>
      <tr>
        <td><b>WEB02</b></td>
        <td>NLB Node 2</td>
        <td>2 vCPU / 2 GB</td>
        <td><code>192.168.145.12/24</code> (GW .2)</td>
        <td><code>192.168.131.12/24</code> (No GW)</td>
        <td><code>192.168.131.100</code></td>
      </tr>
      <tr>
        <td><b>WEB03</b></td>
        <td>NLB Node 3</td>
        <td>2 vCPU / 2 GB</td>
        <td><code>192.168.145.13/24</code> (GW .2)</td>
        <td><code>192.168.131.13/24</code> (No GW)</td>
        <td><code>192.168.131.100</code></td>
      </tr>
      <tr>
        <td><b>CLIENT01</b></td>
        <td>External Test Client</td>
        <td>2 vCPU / 2 GB</td>
        <td>Not attached</td>
        <td><code>192.168.131.50/24</code> (No GW)</td>
        <td>Target <code>.100</code></td>
      </tr>
    </tbody>
  </table>
  <div class="tbl-caption">Table 4: Virtual Machine Hardware, Dual-NIC IP Addressing, and Host Priority Allocation</div>

  <h2>4.2 Role Installation and Dual-NIC Network Segmentation</h2>
  <p>On the base image, the IIS web server engine, request filtering, HTTP logging, NLB kernel driver, and NLB Manager console were installed via PowerShell. Figure 5 shows the live PowerShell verification on <code>WEB01</code> confirming execution on VMware virtual hardware (<code>VMware, Inc. / VMware Virtual Platform</code>, Windows Server 2022 Standard Evaluation Build 20348) with all required roles in the <code>Installed</code> state.</p>

  <pre class="cmd">Install-WindowsFeature Web-Server, Web-Http-Logging, Web-Filtering, Web-Mgmt-Tools, NLB, RSAT-NLB
Get-WindowsFeature Web-Server, Web-Http-Logging, Web-Filtering, NLB, RSAT-NLB | Format-Table Name, InstallState</pre>

  <figure>
    <img src="{s01}" alt="WEB01 System and Features" class="shot">
    <figcaption>Figure 5: WEB01 System Verification and Installed Server Roles (Web-Server, NLB, RSAT-NLB) on VMware Virtual Hardware</figcaption>
  </figure>

  <p>Following linked-clone creation, each server was renamed (<code>WEB01</code>, <code>WEB02</code>, <code>WEB03</code>), and its two Ethernet adapters were explicitly labeled <code>Mgmt</code> and <code>NLB-Cluster</code> and assigned static IPv4 addresses. Using deterministic interface names avoids ambiguity during automated NLB binding. On all cluster nodes, the local hosts file was populated with <code>192.168.131.100 www.seccluster.local</code> alongside dedicated peer records so WMI and NLB Manager resolve hostnames reliably without requiring an Active Directory domain.</p>

  <pre class="cmd"># Executed per node (example shown for WEB01; .12 and .13 used on WEB02 and WEB03)
Rename-NetAdapter -Name "Ethernet0" -NewName "Mgmt"
Rename-NetAdapter -Name "Ethernet1" -NewName "NLB-Cluster"
New-NetIPAddress -InterfaceAlias "Mgmt" -IPAddress 192.168.145.11 -PrefixLength 24 -DefaultGateway 192.168.145.2
New-NetIPAddress -InterfaceAlias "NLB-Cluster" -IPAddress 192.168.131.11 -PrefixLength 24</pre>

  <figure>
    <img src="{s02}" alt="WEB01 Dual-NIC Configuration" class="shot">
    <figcaption>Figure 6: Dual-NIC Segmentation (Mgmt and NLB-Cluster) in ncpa.cpl and ipconfig on WEB01</figcaption>
  </figure>

  <p>Figures 7 and 8 confirm symmetric Dual-NIC IP assignment, inter-node reachability, and active NLB convergence on peer nodes <code>WEB02</code> (<code>192.168.131.12</code>, Host Priority 2) and <code>WEB03</code> (<code>192.168.131.13</code>, Host Priority 3). Note that after NLB binding, <code>ipconfig</code> displays both the host's Dedicated IP and the shared Cluster VIP (<code>192.168.131.100</code>) bound to the <code>NLB-Cluster</code> interface on every node.</p>

  <figure>
    <img src="{s03}" alt="WEB02 Dual-NIC Verification" class="shot">
    <figcaption>Figure 7: Dedicated Interface, Inter-Node Connectivity, and NLB Convergence Verification on WEB02 (192.168.131.12)</figcaption>
  </figure>

  <figure>
    <img src="{s04}" alt="WEB03 Dual-NIC Verification" class="shot">
    <figcaption>Figure 8: Dedicated Interface, Inter-Node Connectivity, and NLB Convergence Verification on WEB03 (192.168.131.13)</figcaption>
  </figure>

  <h2>4.3 IIS Web Application Deployment and Shared SAN TLS Certificate</h2>
  <p>To make load balancing decisions immediately observable in both browser and command-line tests, each server hosts a clean HTML verification page (<code>C:\inetpub\wwwroot\index.html</code>) reporting its hostname, host priority, dedicated IP, management IP, cluster VIP, and UTC response timestamp, paired with a lightweight plain-text probe endpoint (<code>whoami.txt</code>) returning the exact node identifier (<code>WEB01</code>, <code>WEB02</code>, or <code>WEB03</code>). A custom <code>web.config</code> file injects the <code>X-Cluster-Node</code> HTTP response header and strict anti-caching directives (<code>Cache-Control: no-store, no-cache, must-revalidate, max-age=0</code>) so neither browsers nor intermediaries mask node switching.</p>
  <p>For HTTPS support across the cluster, a single 2048-bit RSA X.509 certificate with Subject Alternative Names (SAN) covering both <code>DNS=www.seccluster.local</code> and <code>IP=192.168.131.100</code> was generated on <code>WEB01</code>, exported as a password-protected PKCS#12 archive (<code>C:\NLB-Cert\seccluster.pfx</code>), imported into <code>Cert:\LocalMachine\My</code> on <code>WEB02</code> and <code>WEB03</code>, and bound to IIS <code>Default Web Site</code> on TCP port 443 across all three nodes. Figures 9 and 10 verify the IIS Manager site bindings, <code>web.config</code> headers, and identical certificate thumbprint (<code>F9E575FB73300F06969A1AC67E1748AE737D8A89</code>) on <code>WEB01</code>.</p>

  <pre class="cmd"># Generate shared SAN certificate on WEB01, export PFX, and bind to IIS HTTPS :443 on all 3 nodes
$cert = New-SelfSignedCertificate -Subject "CN=www.seccluster.local" `
  -TextExtension @("2.5.29.17={{text}}dns=www.seccluster.local&amp;ipaddress=192.168.131.100") `
  -KeyAlgorithm RSA -KeyLength 2048 -HashAlgorithm SHA256 -CertStoreLocation "Cert:\LocalMachine\My"
Export-PfxCertificate -Cert $cert -FilePath "C:\NLB-Cert\seccluster.pfx" -Password $pfxPass
New-WebBinding -Name "Default Web Site" -Protocol "https" -Port 443 -IPAddress "*"
(Get-WebBinding -Name "Default Web Site" -Port 443).AddSslCertificate($cert.Thumbprint, "My")</pre>

  <figure>
    <img src="{s05}" alt="IIS Manager and Bindings on WEB01" class="shot">
    <figcaption>Figure 9: IIS Manager (InetMgr.exe), HTTP/HTTPS Bindings, and X-Cluster-Node Header Configuration on WEB01</figcaption>
  </figure>

  <figure>
    <img src="{s06}" alt="Shared SAN TLS Certificate on WEB01" class="shot">
    <figcaption>Figure 10: Shared SAN TLS Certificate (CN=www.seccluster.local, Thumbprint F9E575FB...8A89) Installed in LocalMachine\My</figcaption>
  </figure>

  <h2>4.4 Three-Node NLB Cluster Creation, Port Rules, and VIP Firewall Hardening</h2>
  <p>With network segmentation and IIS verified, the NLB cluster was initialized on <code>WEB01</code> in <b>Multicast</b> operation mode using Cluster VIP <code>192.168.131.100/24</code> and FQDN <code>www.seccluster.local</code>. The default catch-all port rule (TCP/UDP 0&ndash;65535) was intentionally removed and replaced with two least-privilege rules: TCP port 80 (<code>Multiple</code> host mode, <code>Equal</code> weight, <code>Affinity = None</code>) to demonstrate per-connection HTTP distribution, and TCP port 443 (<code>Multiple</code> host mode, <code>Equal</code> weight, <code>Affinity = Single</code>) to preserve TLS session efficiency. Nodes <code>WEB02</code> (Priority 2) and <code>WEB03</code> (Priority 3) were then joined to the cluster.</p>

  <pre class="cmd"># Create Multicast NLB Cluster on WEB01, replace default rule with HTTP :80 and HTTPS :443, and join peers
New-NlbCluster -InterfaceName "NLB-Cluster" -ClusterName "www.seccluster.local" `
  -ClusterPrimaryIP 192.168.131.100 -SubnetMask 255.255.255.0 -OperationMode Multicast
Get-NlbClusterPortRule | Remove-NlbClusterPortRule -Force
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 80  -EndPort 80  -Protocol Tcp -Mode Multiple -Affinity None
Get-NlbCluster | Add-NlbClusterPortRule -StartPort 443 -EndPort 443 -Protocol Tcp -Mode Multiple -Affinity Single
Add-NlbClusterNode -InterfaceName "NLB-Cluster" -NewNodeName "WEB02" -NewNodeInterface "NLB-Cluster"
Add-NlbClusterNode -InterfaceName "NLB-Cluster" -NewNodeName "WEB03" -NewNodeInterface "NLB-Cluster"</pre>

  <p>Figures 11, 12, and 13 show the live <b>Network Load Balancing Manager (<code>nlbmgr.exe</code>)</b> console on <code>WEB01</code> confirming Multicast mode with cluster MAC <code>03-bf-c0-a8-83-64</code>, the two explicit port rules (80 <code>None</code> and 443 <code>Single</code>), and all three nodes operating in the green <code>Converged</code> state with zero WMI or configuration errors.</p>

  <figure>
    <img src="{s07}" alt="NLB Manager Cluster Parameters" class="shot">
    <figcaption>Figure 11: NLB Manager Cluster Parameters Confirming Multicast Mode (03-bf-c0-a8-83-64) and Cluster VIP 192.168.131.100</figcaption>
  </figure>

  <figure>
    <img src="{s08}" alt="NLB Manager Port Rules" class="shot">
    <figcaption>Figure 12: NLB Manager Port Rules Dialog Showing TCP Port 80 (Multiple, None) and TCP Port 443 (Multiple, Single)</figcaption>
  </figure>

  <figure>
    <img src="{s09}" alt="NLB Manager 3 Nodes Converged" class="shot">
    <figcaption>Figure 13: NLB Manager Main Console Confirming Three-Node Converged State Across WEB01, WEB02, and WEB03</figcaption>
  </figure>

  <p>Finally, host-based Windows Defender Firewall hardening was deployed identically across all three servers to enforce least-privilege exposure on the Cluster VIP. Four explicit inbound rules were configured: (1) <code>NLB-Allow-HTTP-HTTPS</code> permitting TCP 80 and 443, (2) <code>NLB-Allow-ICMPv4</code> enabling operational diagnostics, (3) <code>NLB-Internal-Cluster-Mgmt</code> permitting WMI/RPC management strictly from the management subnet (<code>192.168.145.0/24</code>) and peer cluster IPs (<code>.11, .12, .13, .100</code>), and (4) <code>NLB-VIP-Block-NonWeb</code> explicitly blocking all external inbound TCP traffic on ports <code>1&ndash;79, 81&ndash;442, 444&ndash;65535</code> destined for VIP <code>192.168.131.100</code>. Figure 14 shows these rules active in <code>wf.msc</code> alongside PowerShell verification on <code>WEB01</code>.</p>

  <pre class="cmd">New-NetFirewallRule -DisplayName "NLB-Allow-HTTP-HTTPS" -Direction Inbound -Protocol TCP -LocalPort 80,443 -Action Allow
New-NetFirewallRule -DisplayName "NLB-VIP-Block-NonWeb" -Direction Inbound -Protocol TCP `
  -LocalAddress 192.168.131.100 -LocalPort 1-79,81-442,444-65535 `
  -RemoteAddress 192.168.131.1-192.168.131.10,192.168.131.14-192.168.131.99,192.168.131.101-192.168.131.254 -Action Block</pre>

  <figure>
    <img src="{s10}" alt="Windows Firewall VIP Hardening" class="shot">
    <figcaption>Figure 14: Windows Defender Firewall (wf.msc) Inbound Rules Enforcing VIP Non-Web Port Isolation on WEB01</figcaption>
  </figure>

<!-- ==================== SECTION V: EXPERIMENTS & SECURITY EVALUATION ==================== -->
  <h1 class="page-break">V. Experimental Demonstration and Web Security Evaluation</h1>

  <h2>5.1 External Browser Verification Over HTTP and Trusted HTTPS</h2>
  <p>All client-facing experiments were executed from the isolated external VM <code>CLIENT01</code> (<code>192.168.131.50/24</code> on <code>VMnet1</code>) with <code>192.168.131.100 www.seccluster.local</code> configured in its hosts file. To reflect enterprise PKI practice rather than bypassing browser certificate warnings, the public certificate of the cluster (<code>seccluster.cer</code>) was imported into <code>CLIENT01</code>'s <code>LocalMachine\Root</code> Trusted Root Certification Authorities store.</p>
  <p>Figures 15 and 16 capture Microsoft Edge running live on <code>CLIENT01</code> accessing the shared cluster domain over HTTP (port 80) and HTTPS (port 443) at <code>www.seccluster.local</code>. In Figure 16, Edge displays a valid closed TLS padlock with zero certificate errors, verifying that the SAN attributes (<code>DNS=www.seccluster.local</code> and <code>IP=192.168.131.100</code>) match the browser request and that IIS serves the verification table cleanly over encrypted TCP port 443.</p>

  <figure>
    <img src="{s11}" alt="Microsoft Edge HTTP VIP" class="shot">
    <figcaption>Figure 15: Live HTTP Verification (http://www.seccluster.local/) in Microsoft Edge on External Client CLIENT01</figcaption>
  </figure>

  <figure>
    <img src="{s12}" alt="Microsoft Edge HTTPS VIP Trusted Padlock" class="shot">
    <figcaption>Figure 16: Live HTTPS Verification (https://www.seccluster.local/) with Trusted TLS Padlock in Microsoft Edge on CLIENT01</figcaption>
  </figure>

  <h2>5.2 Experiment 1: Client Affinity Comparison (None vs. Single)</h2>
  <p>Experiment 1 validates both Layer-2 Multicast ARP resolution and the deterministic behavioral difference between <code>Affinity = None</code> and <code>Affinity = Single</code> on TCP port 80. First, <code>arp -a 192.168.131.100</code> on <code>CLIENT01</code> confirms that the Cluster VIP resolves dynamically to Multicast MAC <code>03-bf-c0-a8-83-64</code>. Next, 300 sequential HTTP requests with <code>Connection: close</code> (forcing a fresh TCP 3-way handshake and ephemeral source port per request) were dispatched under <code>Affinity = None</code>. Port 80 was then switched atomically to <code>Affinity = Single</code> via <code>Set-NlbClusterPortRule -NewAffinity Single</code>, and 100 additional requests were dispatched from the same client IP (<code>192.168.131.50</code>).</p>

  <table>
    <thead>
      <tr>
        <th style="width:26%;">Test Scenario</th>
        <th style="width:14%;">Total Reqs</th>
        <th style="width:15%;">WEB01</th>
        <th style="width:15%;">WEB02</th>
        <th style="width:15%;">WEB03</th>
        <th style="width:15%;">Failed</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>Exp 1A:</b> Port 80, <code>Affinity = None</code></td>
        <td>300</td>
        <td>97 (32.3%)</td>
        <td>103 (34.3%)</td>
        <td>100 (33.3%)</td>
        <td>0 (0.0%)</td>
      </tr>
      <tr>
        <td><b>Exp 1B:</b> Port 80, <code>Affinity = Single</code></td>
        <td>100</td>
        <td>0 (0.0%)</td>
        <td>0 (0.0%)</td>
        <td>100 (100.0%)</td>
        <td>0 (0.0%)</td>
      </tr>
    </tbody>
  </table>
  <div class="tbl-caption">Table 5: Experiment 1 Observed Request Distribution Under Equal Load (Affinity=None vs. Affinity=Single)</div>

  <p>As recorded in Table 5 and evidenced live in Figure 17, <code>Affinity = None</code> distributed 300 connections nearly uniformly across all three servers (32.3%, 34.3%, and 33.3%, within 1.0 percentage point of the ideal 33.3% theoretical split). Under <code>Affinity = Single</code>, 100% of requests (100/100) from <code>192.168.131.50</code> hashed deterministically to <code>WEB03</code> because the source port was excluded from the hash input. This proves both the session-stickiness guarantee and the NAT-skew risk of Single Affinity.</p>

  <figure>
    <img src="{s13}" alt="Experiment 1 Affinity Comparison" class="shot">
    <figcaption>Figure 17: Experiment 1 Console Proof on CLIENT01 Comparing Port 80 Affinity=None (300 Requests) vs. Affinity=Single (100 Requests)</figcaption>
  </figure>

  <h2>5.3 Experiment 2: Weighted Load Distribution (50 / 30 / 20)</h2>
  <p>To verify heterogeneous capacity allocation, Port 80 was restored to <code>Affinity = None</code> and per-node load weights were configured to 50 on <code>WEB01</code>, 30 on <code>WEB02</code>, and 20 on <code>WEB03</code> (corresponding to 30, 18, and 12 bins out of NLB's 60-bin hash space). After confirming via <code>nlb.exe params</code> that all three nodes converged with weights <code>50 / 30 / 20</code>, 300 HTTP requests (<code>Connection: close</code>) were executed from <code>CLIENT01</code>.</p>

  <pre class="cmd"># Configure per-node Port 80 weights (executed on WEB01=50, WEB02=30, WEB03=20)
Get-NlbClusterPortRule -HostName $env:COMPUTERNAME | Where-Object StartPort -eq 80 |
  Set-NlbClusterPortRuleNodeWeight -LoadWeight 50</pre>

  <table>
    <thead>
      <tr>
        <th style="width:18%;">Cluster Node</th>
        <th style="width:16%;">Weight Setting</th>
        <th style="width:18%;">60-Bin Allocation</th>
        <th style="width:16%;">Theoretical %</th>
        <th style="width:16%;">Observed Count</th>
        <th style="width:16%;">Observed %</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>WEB01</b></td>
        <td>50</td>
        <td>30 / 60 bins</td>
        <td>50.0%</td>
        <td>163 / 300</td>
        <td>54.3%</td>
      </tr>
      <tr>
        <td><b>WEB02</b></td>
        <td>30</td>
        <td>18 / 60 bins</td>
        <td>30.0%</td>
        <td>73 / 300</td>
        <td>24.3%</td>
      </tr>
      <tr>
        <td><b>WEB03</b></td>
        <td>20</td>
        <td>12 / 60 bins</td>
        <td>20.0%</td>
        <td>64 / 300</td>
        <td>21.3%</td>
      </tr>
    </tbody>
  </table>
  <div class="tbl-caption">Table 6: Experiment 2 Observed vs. Theoretical Distribution Under 50 / 30 / 20 Node Load Weights</div>

  <p>Figure 18 confirms that traffic shifted proportionally to the configured weights: <code>WEB01</code> absorbed 163 requests (54.3%), <code>WEB02</code> handled 73 requests (24.3%), and <code>WEB03</code> handled 64 requests (21.3%). Minor statistical variance (&plusmn;4&ndash;5% over 300 samples) is expected from pseudorandom ephemeral source-port hashing across discrete 60-bin intervals (standard error &radic;[p(1&minus;p)/300] &approx; 2.9%). Following the test, all three nodes were immediately restored to <code>Equal</code> weight (<code>-Equal:$true</code>).</p>

  <figure>
    <img src="{s14}" alt="Experiment 2 Weighted 50/30/20" class="shot">
    <figcaption>Figure 18: Experiment 2 Console Proof on CLIENT01 Demonstrating Weighted Load Distribution (50 / 30 / 20) Across 300 Requests</figcaption>
  </figure>

  <h2>5.4 Experiments 3 and 4: Graceful Drainstop Failover and Convergence Rejoin</h2>
  <p>Experiment 3 simulates scheduled security patching on the Default Host (<code>WEB01</code>) using <code>Stop-NlbClusterNode -HostName WEB01 -Drain</code>. Once drained, NLB immediately re-converged the surviving two nodes (<code>WEB02</code> and <code>WEB03</code>), automatically promoting Host Priority 2 (<code>WEB02</code>) to Default Host. Sending 120 live HTTP requests from <code>CLIENT01</code> during the outage yielded <b>0 failed requests (100% availability)</b>, split 58 requests (48.3%) to <code>WEB02</code> and 62 requests (51.7%) to <code>WEB03</code>, as captured alongside NLB Manager in Figure 19.</p>

  <figure>
    <img src="{s15}" alt="Experiment 3 Drainstop Failover" class="shot">
    <figcaption>Figure 19: Experiment 3 Live Drainstop Maintenance on WEB01 in NLB Manager and Zero-Error Failover Across WEB02 and WEB03</figcaption>
  </figure>

  <p>In Experiment 4, <code>WEB01</code> was returned to production via <code>Start-NlbClusterNode -HostName WEB01</code>. Within five seconds, all three hosts completed convergence and <code>WEB01</code> reclaimed the Default Host role. As shown in Figure 20, the Windows System Event Log (<code>Microsoft-Windows-NLB</code>) recorded the exact lifecycle sequence: <code>Event ID 63</code> (initiating convergence), <code>Event ID 5</code> (active cluster member), <code>Event ID 75</code> (registry state persisted), and <code>Event ID 29</code> (<code>Host 0x1 converged with host(s): 1,2,3</code>). An immediate 120-request check from <code>CLIENT01</code> confirmed balanced three-node service restoration (<code>WEB01 = 51</code>, <code>WEB02 = 42</code>, <code>WEB03 = 27</code>).</p>

  <figure>
    <img src="{s16}" alt="Experiment 4 Event Viewer Rejoin Convergence" class="shot">
    <figcaption>Figure 20: Experiment 4 WEB01 Cluster Rejoin, Event Viewer System Log (Microsoft-Windows-NLB Event ID 29), and Restored Three-Node Distribution</figcaption>
  </figure>

  <h2>5.5 Experiments 5 and 6: TLS 1.3, VIP Filtering, Throughput, and Layer-4 Blind Spot</h2>
  <p>Experiments 5 and 6 evaluate the cluster from a web security perspective across four concrete tests summarized in Table 7:</p>
  <ul>
    <li><b>Experiment 5 (TLS 1.3 Protocol &amp; Shared Certificate Consistency):</b> A direct <code>.NET SslStream</code> handshake and <code>curl.exe -sI</code> request from <code>CLIENT01</code> against <code>https://www.seccluster.local/whoami.txt</code> negotiated <b>TLS 1.3</b> with <code>AES-256-GCM</code> (<code>TLS_AES_256_GCM_SHA384</code>) and presented <code>CN=www.seccluster.local</code> with SHA-1 thumbprint <code>F9E575FB73300F06969A1AC67E1748AE737D8A89</code>, matching all three nodes identically.</li>
    <li><b>Experiment 6A (VIP Attack Surface Verification):</b> TCP socket probes from <code>CLIENT01</code> to VIP <code>192.168.131.100</code> confirmed that only web service ports <code>80</code> and <code>443</code> accept connections (<code>OPEN</code>), while administrative ports <code>135</code> (RPC), <code>445</code> (SMB), <code>3389</code> (RDP), and <code>5985</code> (WinRM) are cleanly dropped (<code>BLOCKED / FILTERED</code>) by <code>NLB-VIP-Block-NonWeb</code> (Figure 21).</li>
    <li><b>Experiment 6B (Concurrent Connection Offload):</b> Dispatching 240 concurrent HTTP requests across 24 parallel client threads demonstrated horizontal request absorption at <b>2,856.2 requests/second</b> (0.084 s total duration), distributed smoothly across <code>WEB01 = 80</code>, <code>WEB02 = 83</code>, and <code>WEB03 = 77</code> with zero errors, reducing per-node CPU and socket load to one-third of a standalone server.</li>
    <li><b>Experiment 6C (Layer-4 Application Health-Check Blind Spot):</b> To empirically expose NLB's primary security and reliability weakness, the IIS service on <code>WEB01</code> was stopped (<code>Stop-Service W3SVC -Force</code>) while leaving the Windows kernel and <code>wlbs.sys</code> running. As shown in Figure 22, NLB Manager continued reporting all three hosts as green <code>Converged</code> because kernel heartbeats never stopped. Consequently, 27 out of 90 client requests (<b>30.0%</b>) routed to <code>WEB01</code> failed with <code>CONN_FAILED</code> while <code>WEB02</code> (36) and <code>WEB03</code> (27) served normally. Starting <code>W3SVC</code> immediately restored 90/90 (100%) HTTP <code>200 OK</code> responses (<code>WEB01 = 31</code>, <code>WEB02 = 31</code>, <code>WEB03 = 28</code>).</li>
  </ul>

  <table>
    <thead>
      <tr>
        <th style="width:17%;">Experiment</th>
        <th style="width:29%;">Security / Availability Property Tested</th>
        <th style="width:36%;">Measured Empirical Result</th>
        <th style="width:18%;">Assessment</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>Exp 5</b></td>
        <td>HTTPS Encryption &amp; Cert Sync (VIP :443)</td>
        <td><code>TLSv1.3</code>, <code>Aes256</code>; identical SAN thumbprint <code>F9E575FB...8A89</code> across 3 nodes</td>
        <td>Pass</td>
      </tr>
      <tr>
        <td><b>Exp 6A</b></td>
        <td>VIP Port Surface Hardening</td>
        <td>TCP <code>80, 443</code> OPEN; TCP <code>135, 445, 3389, 5985</code> BLOCKED / FILTERED</td>
        <td>Pass</td>
      </tr>
      <tr>
        <td><b>Exp 6B</b></td>
        <td>Concurrent Load Offload (240 reqs, c=24)</td>
        <td><code>2,856.2 RPS</code>; 0 errors; balanced <code>WEB01=80</code>, <code>WEB02=83</code>, <code>WEB03=77</code></td>
        <td>Pass</td>
      </tr>
      <tr>
        <td><b>Exp 6C</b></td>
        <td>IIS Crash (<code>W3SVC</code> Stopped on WEB01)</td>
        <td>NLB stayed <code>Converged (1,2,3)</code>; <code>27/90 (30.0%)</code> client requests failed</td>
        <td>Known L4 Blind Spot</td>
      </tr>
    </tbody>
  </table>
  <div class="tbl-caption">Table 7: Summary of Security Surface Verification, Throughput Offload, and Layer-4 Application Blind-Spot Experiments</div>

  <figure>
    <img src="{s17}" alt="Experiment 5 TLS 1.3 and Exp 6A Port Filter" class="shot">
    <figcaption>Figure 21: Experiments 5 and 6A on CLIENT01 Verifying TLS 1.3 (Aes256) Handshake, Shared Certificate Thumbprint, and VIP TCP Port Surface</figcaption>
  </figure>

  <figure>
    <img src="{s18}" alt="Experiment 6C Layer-4 Blind Spot" class="shot">
    <figcaption>Figure 22: Experiment 6C Proof of the Layer-4 Health-Check Blind Spot (W3SVC Stopped on WEB01 While NLB Manager Still Reports Converged)</figcaption>
  </figure>

<!-- ==================== SECTION VI: HARDENING & CONCLUSION ==================== -->
  <h1 class="page-break">VI. Limitations, Production Hardening, and Conclusion</h1>
  <div style="font-size: 10.6pt; line-height: 1.32;">

  <h2>6.1 Defense-in-Depth Hardening Recommendations</h2>
  <p>The empirical results in Section V demonstrate that Microsoft Windows Server NLB is effective as a transport-layer availability mechanism but should not serve as the sole perimeter defense for internet-facing web applications. Production deployments running Windows NLB should enforce five concrete hardening controls:</p>
  <ol>
    <li><b>Deploy a Two-Tier Hybrid Architecture (Layer-7 Reverse Proxy / WAF + NLB):</b> Place a pair of Layer-7 reverse proxies or Web Application Firewalls (such as NGINX, HAProxy, or IIS ARR with ModSecurity/Cloudflare WAF) in front of the IIS pool, or use NLB specifically to make the reverse-proxy tier itself highly available. The Layer-7 tier terminates TLS, filters OWASP Top 10 payloads, enforces per-IP HTTP rate limits, and performs active HTTP <code>GET /health</code> probes every few seconds so any backend node returning HTTP 5xx or connection refused is removed automatically.</li>
    <li><b>Automate Application-Level Watchdog Scripts on NLB Nodes:</b> Where direct NLB-to-IIS deployment is retained (for example, on internal enterprise intranets), run a local scheduled health watchdog on each node that probes <code>http://127.0.0.1/whoami.txt</code> every 5 seconds. Upon three consecutive HTTP failures, the watchdog invokes <code>Stop-NlbClusterNode -Local</code> to force immediate cluster convergence and eliminate the Layer-4 blackhole demonstrated in Experiment 6C.</li>
    <li><b>Enforce Strict VLAN Segmentation and Static Switch ARP/CAM Entries:</b> Isolate NLB cluster NICs on a dedicated VLAN carrying no unrelated hosts. Prefer <b>IGMP Multicast mode</b> on IGMP-snooping switches, or configure static MAC/ARP bindings on upstream routers so Multicast MAC <code>03-BF-xx-xx-xx-xx</code> frames are forwarded exclusively to cluster switch ports.</li>
    <li><b>Harden TLS Configuration and HTTP Security Headers:</b> Disable legacy SSL 3.0, TLS 1.0, and TLS 1.1 via Schannel registry policies, retain TLS 1.2 and TLS 1.3 with AEAD cipher suites, and add <code>Strict-Transport-Security</code> (HSTS), <code>X-Content-Type-Options: nosniff</code>, <code>X-Frame-Options: DENY</code>, and <code>Content-Security-Policy</code> headers in IIS <code>web.config</code>. Remove identifying headers such as <code>Server</code> and lab-only <code>X-Cluster-Node</code> headers in production to minimize server fingerprinting.</li>
    <li><b>Centralize Logging and Monitor Convergence Events:</b> Forward Windows System logs (specifically <code>Microsoft-Windows-NLB</code> Event IDs <code>5, 6, 29, 63, 75</code>) and IIS W3C access logs from all nodes to a centralized SIEM. Unexpected convergence storms or repeated heartbeat losses often signal network saturation, ARP spoofing, or volumetric DoS activity targeting the cluster VLAN.</li>
  </ol>

  <h2>6.2 Conclusion</h2>
  <p>This project investigated load balancing algorithms, compared web server clustering architectures, and built a fully operational three-node Microsoft Windows Server 2022 IIS 10.0 NLB cluster in VMware Workstation Pro. Through Dual-NIC network segmentation, Multicast mode operation (<code>03-bf-c0-a8-83-64</code>), synchronized SAN TLS 1.3 certificates, and strict VIP firewall isolation, the cluster achieved balanced multi-node request distribution (32.3% / 34.3% / 33.3% under <code>Affinity = None</code>), deterministic session pinning (100% under <code>Affinity = Single</code>), proportional weighted dispatch under <code>50 / 30 / 20</code> load weights, zero-downtime maintenance failover via <code>Drainstop</code>, automatic 5-second convergence on rejoin, and complete filtering of non-web administrative ports on the VIP.</p>
  <p>Equally important, the controlled failure experiment confirmed the architectural boundary of Layer-4 load balancing: because NLB monitors host-level kernel heartbeats rather than HTTP status codes, stopping IIS on one node left the cluster converged and caused 30.0% of client requests to fail. Pairing Windows NLB's decentralized transport-layer resilience with application-level health checks, Layer-7 WAF inspection, and strict network segmentation provides a disciplined, defense-in-depth blueprint for highly available and secure web services.</p>
  </div>

<!-- ==================== REFERENCES ==================== -->
  <h1 class="page-break">References</h1>
  <ol class="ref-list">
    <li>Microsoft Learn, "Network Load Balancing (NLB) Technical Overview," Windows Server Networking Documentation, 2024. Available: https://learn.microsoft.com/en-us/windows-server/networking/technologies/network-load-balancing</li>
    <li>Microsoft Learn, "NetworkLoadBalancingClusters PowerShell Module Reference," Windows Server 2022 Documentation, 2024. Available: https://learn.microsoft.com/en-us/powershell/module/networkloadbalancingclusters/</li>
    <li>Microsoft Learn, "Network Load Balancing Deployment Guide," Windows Server Technical Library, 2023. Available: https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc725691(v=ws.11)</li>
    <li>Microsoft Learn, "IIS 10.0 Web Server Overview and HTTP.sys Request Pipeline," Internet Information Services Documentation, 2024. Available: https://learn.microsoft.com/en-us/iis/get-started/introduction-to-iis/introduction-to-iis-architecture</li>
    <li>Microsoft Learn, "Transport Layer Security (TLS) Best Practices with the .NET Framework and Windows Server Schannel," 2024. Available: https://learn.microsoft.com/en-us/windows-server/security/tls/tls-registry-settings</li>
    <li>E. Rescorla, "The Transport Layer Security (TLS) Protocol Version 1.3," IETF RFC 8446, Aug. 2018. Available: https://datatracker.ietf.org/doc/html/rfc8446</li>
    <li>R. Fielding, M. Nottingham, and J. Reschke, "HTTP Semantics," IETF RFC 9110, June 2022. Available: https://datatracker.ietf.org/doc/html/rfc9110</li>
    <li>F. Baker, "Requirements for IP Version 4 Routers," IETF RFC 1812, June 1995. Available: https://datatracker.ietf.org/doc/html/rfc1812</li>
    <li>B. Cain, S. Deering, I. Kouvelas, B. Fenner, and A. Thyagarajan, "Internet Group Management Protocol, Version 3," IETF RFC 3376, Oct. 2002. Available: https://datatracker.ietf.org/doc/html/rfc3376</li>
    <li>Cisco Systems, "Catalyst Switches for Microsoft Network Load Balancing Configuration Example," Cisco Technical Support Document ID 100578, 2023. Available: https://www.cisco.com/c/en/us/support/docs/switches/catalyst-6500-series-switches/107995-configure-nlb-00.html</li>
    <li>VMware by Broadcom, "Microsoft NLB Not Working Properly in Unicast Mode (KB 1556) and Multicast Mode Guidelines," VMware Knowledge Base, 2024. Available: https://knowledge.broadcom.com/external/article/318868/</li>
    <li>NIST, "Guide to General Server Security (SP 800-123)," National Institute of Standards and Technology, 2008. Available: https://csrc.nist.gov/publications/detail/sp/800-123/final</li>
    <li>OWASP Foundation, "OWASP Top Ten Web Application Security Risks," 2021. Available: https://owasp.org/www-project-top-ten/</li>
    <li>V. Cardellini, E. Casalicchio, M. Colajanni, and P. S. Yu, "The State of the Art in Locally Distributed Web-Server Systems," ACM Computing Surveys, vol. 34, no. 2, pp. 263&ndash;311, June 2002.</li>
    <li>W. Tarreau, "Making Applications Scalable with Load Balancing," HAProxy Technologies Architecture Guide, 2023. Available: https://www.haproxy.org/</li>
    <li>NGINX Inc., "HTTP Load Balancing and Active Health Checks," NGINX Administration Guide, 2024. Available: https://docs.nginx.com/nginx/admin-guide/load-balancer/http-load-balancer/</li>
  </ol>
</div>

</body>
</html>
"""


def render_pdf(html_str, out_pdf):
    os.makedirs(os.path.dirname(out_pdf), exist_ok=True)
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html_str)
    url = "file:///" + HTML_PATH.replace("\\", "/")
    cmd = [
        CHROME_EXE,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={out_pdf}",
        url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0 or not os.path.exists(out_pdf):
        raise RuntimeError(f"Chrome PDF failed ({res.returncode}): {res.stderr}")


def extract_toc_pages(pdf_path):
    reader = PdfReader(pdf_path)
    total_pages = len(reader.pages)
    page_texts = []
    for idx, page in enumerate(reader.pages):
        txt = page.extract_text() or ""
        norm = re.sub(r"\s+", " ", txt)
        page_texts.append((idx + 1, norm))

    page_map = {}
    # Search starting from page 3 (skip Cover page 1 and ToC page 2)
    for num, title, lvl in TOC_ITEMS:
        key = f"{num} {title}".strip()
        found = None
        for pg_no, norm in page_texts[2:]:
            if key in norm:
                found = pg_no
                break
        if found is None:
            # Fallback: search by title alone
            for pg_no, norm in page_texts[2:]:
                if title in norm:
                    found = pg_no
                    break
        page_map[key] = str(found if found is not None else "?")
    return total_pages, page_map


def main():
    print("[Pass 1] Rendering initial PDF to compute exact ToC page numbers...", flush=True)
    html1 = render_html({})
    render_pdf(html1, OUT_MAIN)
    total1, pmap = extract_toc_pages(OUT_MAIN)
    print(f"  Pass 1 page count: {total1}", flush=True)
    for k, v in pmap.items():
        print(f"    {k:<72} -> p.{v}", flush=True)

    print("[Pass 2] Injecting exact page numbers into ToC and compiling final PDF...", flush=True)
    html2 = render_html(pmap)
    render_pdf(html2, OUT_MAIN)
    total2, pmap2 = extract_toc_pages(OUT_MAIN)
    print(f"  Pass 2 FINAL page count: {total2} ({os.path.getsize(OUT_MAIN):,} bytes)", flush=True)

    shutil.copy2(OUT_MAIN, OUT_COPY)
    print(f"  Copied to: {OUT_COPY}", flush=True)
    if total2 < 25 or total2 > 30:
        print(f"  [WARN] Page count {total2} is outside 25-30 target!", flush=True)
    else:
        print(f"  [OK] Page count {total2} is strictly inside 25-30 pages!", flush=True)


if __name__ == "__main__":
    main()
