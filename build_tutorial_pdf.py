import asyncio
import os
from playwright.async_api import async_playwright

HTML_CONTENT = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<title>Panduan Praktis CyberShield Lab - Tugas Besar Sistem Operasi</title>
<style>
  @page {
    size: A4 portrait;
    margin: 16mm 15mm 16mm 15mm;
    @bottom-right {
      content: "Halaman " counter(page) " dari " counter(pages);
      font-size: 8.5pt;
      font-family: 'Segoe UI', Arial, sans-serif;
      color: #64748b;
    }
    @bottom-left {
      content: "CyberShield Lab - Tugas Besar Sistem Operasi (Tema D)";
      font-size: 8.5pt;
      font-family: 'Segoe UI', Arial, sans-serif;
      color: #64748b;
    }
  }

  body {
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
    color: #1e293b;
    line-height: 1.5;
    font-size: 10pt;
    margin: 0;
    padding: 0;
  }

  .cover {
    page-break-after: always;
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-height: 90vh;
    padding: 25px 15px;
    box-sizing: border-box;
  }

  .badge-topic {
    display: inline-block;
    background: #0284c7;
    color: white;
    font-weight: 700;
    font-size: 9pt;
    padding: 4px 14px;
    border-radius: 20px;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    margin-bottom: 16px;
  }

  h1.main-title {
    font-size: 23pt;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.25;
    margin: 0 0 10px 0;
  }

  .subtitle {
    font-size: 12.5pt;
    color: #475569;
    line-height: 1.45;
    margin-bottom: 24px;
  }

  .card-summary {
    background: #f8fafc;
    border: 1.5px solid #e2e8f0;
    border-left: 5px solid #0284c7;
    border-radius: 10px;
    padding: 14px 18px;
    margin-bottom: 22px;
  }

  .card-summary h4 {
    margin: 0 0 6px 0;
    font-size: 11pt;
    color: #0f172a;
  }

  .card-summary p {
    margin: 0;
    color: #334155;
    font-size: 9.5pt;
  }

  .meta-box {
    margin-top: auto;
    border-top: 1px solid #cbd5e1;
    padding-top: 14px;
    font-size: 9pt;
    color: #64748b;
  }

  h2 {
    font-size: 13.5pt;
    font-weight: 700;
    color: #0f172a;
    border-bottom: 2px solid #0284c7;
    padding-bottom: 5px;
    margin-top: 20px;
    margin-bottom: 10px;
    page-break-after: avoid;
  }

  h3 {
    font-size: 11pt;
    font-weight: 600;
    color: #1e3a8a;
    margin-top: 14px;
    margin-bottom: 6px;
    page-break-after: avoid;
  }

  p {
    margin: 0 0 8px 0;
    color: #334155;
  }

  .step-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 11px 14px;
    margin-bottom: 10px;
    page-break-inside: avoid;
  }

  .step-header {
    display: flex;
    align-items: center;
    margin-bottom: 6px;
  }

  .step-num {
    background: #0284c7;
    color: white;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: bold;
    font-size: 9pt;
    margin-right: 9px;
    flex-shrink: 0;
  }

  .step-title {
    font-weight: 700;
    font-size: 10.5pt;
    color: #0f172a;
  }

  .callout-important {
    background: #fef2f2;
    border: 1.5px solid #fecaca;
    border-left: 4px solid #ef4444;
    border-radius: 8px;
    padding: 10px 14px;
    margin: 10px 0;
    page-break-inside: avoid;
  }

  .callout-important strong {
    color: #991b1b;
    display: block;
    margin-bottom: 4px;
    font-size: 9.5pt;
  }

  .callout-tip {
    background: #f0fdf4;
    border: 1.5px solid #bbf7d0;
    border-left: 4px solid #22c55e;
    border-radius: 8px;
    padding: 10px 14px;
    margin: 10px 0;
    page-break-inside: avoid;
  }

  .callout-tip strong {
    color: #166534;
    display: block;
    margin-bottom: 4px;
    font-size: 9.5pt;
  }

  code {
    background: #f1f5f9;
    color: #0f172a;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 8.8pt;
    padding: 1.5px 5px;
    border-radius: 4px;
    border: 1px solid #e2e8f0;
  }

  pre {
    background: #0f172a;
    color: #f8fafc;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 8.8pt;
    padding: 10px 12px;
    border-radius: 6px;
    overflow-x: auto;
    margin: 6px 0 8px 0;
    line-height: 1.45;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0;
    font-size: 8.8pt;
    page-break-inside: avoid;
  }

  th {
    background: #1e293b;
    color: white;
    text-align: left;
    padding: 7px 9px;
    font-weight: 600;
  }

  td {
    border: 1px solid #cbd5e1;
    padding: 6px 9px;
    color: #334155;
    vertical-align: top;
  }

  tr:nth-child(even) td {
    background: #f8fafc;
  }

  ul, ol {
    margin: 4px 0 8px 18px;
    padding: 0;
    color: #334155;
  }

  li {
    margin-bottom: 3px;
  }

  .page-break {
    page-break-after: always;
  }
</style>
</head>
<body>

<div class="cover">
  <div>
    <span class="badge-topic">Panduan Versi Terbaru &bull; Sangat Mudah</span>
    <h1 class="main-title">PANDUAN PRAKTIS CYBERSHIELD LAB</h1>
    <div class="subtitle">
      Tugas Besar Sistem Operasi (Tema D: Keamanan Sistem Operasi)<br>
      Cukup <strong>1 Perintah</strong> di Setiap Laptop &bull; Deteksi IP Otomatis di Wi-Fi &bull; Uji Serangan Nyata Lewat Browser
    </div>
  </div>

  <div class="card-summary">
    <h4>Kenapa Sistem Baru Ini Jauh Lebih Mudah?</h4>
    <p>
      Tidak perlu lagi mengirim banyak file lewat flashdisk/SCP, tidak perlu mengetik nama skrip yang panjang, dan tidak perlu mengatur Rsyslog manual. Setiap anggota cukup mengetik <strong>1 perintah yang sama</strong>, memilih nomor laptopnya (1, 2, 3, atau 4), lalu membuka Google Chrome!
    </p>
  </div>

  <div style="background: #e0f2fe; border: 1px solid #bae6fd; border-radius: 8px; padding: 14px 16px;">
    <strong style="color: #0369a1; display: block; margin-bottom: 6px;">Ringkasan Peran 4 Laptop:</strong>
    <ul style="margin: 0 0 0 18px; font-size: 9.5pt; color: #0c4a6e;">
      <li><strong>Laptop 1 (Penyerang):</strong> Menekan tombol Ping, Nmap, dan Hydra langsung dari browser Chrome.</li>
      <li><strong>Laptop 2 (Target Aman):</strong> Otomatis memasang Firewall UFW, Fail2ban, Auditd, Kernel Sysctl, dan Lynis.</li>
      <li><strong>Laptop 3 (Target Rentan):</strong> Pembanding polos (tanpa firewall & tanpa Fail2ban) untuk membuktikan mudah dibobol.</li>
      <li><strong>Laptop 4 (Monitor SIEM):</strong> Otomatis menarik data, grafik Lynis asli, dan log serangan dari semua laptop.</li>
    </ul>
  </div>

  <div class="meta-box">
    <strong>Repositori Resmi:</strong> https://github.com/MassJakaa/Tubes-SO<br>
    <strong>Disusun oleh:</strong> Rafi Dzaka Pratama P (123240104) &amp; Rekan Kelompok &bull; Sistem Operasi 2026/2027
  </div>
</div>

<h2>BAB 1: PERSIAPAN AWAL (UNTUK YANG PAKAI WINDOWS)</h2>
<p>
  Agar sistem Windows asli di laptop anggota tidak terganggu, kita menjalankan Ubuntu di dalam <strong>VirtualBox</strong> (sudah tersedia file <code>VirtualBox-Installer.exe</code>).
</p>

<div class="step-card">
  <div class="step-header">
    <div class="step-num">1</div>
    <div class="step-title">Instal VirtualBox &amp; Buat VM Ubuntu</div>
  </div>
  <ol>
    <li>Instal <code>VirtualBox-Installer.exe</code> (klik Next terus sampai Finish).</li>
    <li>Buka VirtualBox &rarr; klik <strong>New</strong> &rarr; beri nama <code>Ubuntu-SisOp</code> &rarr; pilih file ISO Ubuntu 22.04/24.04 &rarr; atur RAM minimal <strong>2048 MB (2 GB)</strong> dan CPU <strong>2 Core</strong>.</li>
  </ol>
</div>

<div class="callout-important">
  <strong>ATURAN WAJIB VIRTUALBOX (BRIDGED ADAPTER):</strong>
  Di menu <strong>Settings &rarr; Network &rarr; Adapter 1</strong> pada VirtualBox, ubah pilihan <em>"Attached to"</em> dari <strong>NAT</strong> menjadi <strong>Bridged Adapter</strong>, lalu pilih nama kartu Wi-Fi laptop Anda. Tanpa langkah ini, 4 laptop tidak akan bisa saling terhubung!
</div>

<h2>BAB 2: MENJALANKAN SISTEM DI SEMUA LAPTOP (1 PERINTAH SAJA!)</h2>
<p>
  Sambungkan ke-4 laptop ke <strong>1 Wi-Fi / Hotspot HP yang sama</strong> (pastikan fitur <em>AP/Client Isolation</em> di HP mati). Lalu di terminal Linux masing-masing laptop, jalankan perintah ini:
</p>

<pre>git clone https://github.com/MassJakaa/Tubes-SO.git
cd Tubes-SO
sudo bash mulai.sh</pre>

<p><em>(Jika folder <code>Tubes-SO</code> sudah pernah di-clone sebelumnya, cukup ketik: <code>cd Tubes-SO && git pull && sudo bash mulai.sh</code>).</em></p>

<div class="step-card">
  <div class="step-header">
    <div class="step-num">2</div>
    <div class="step-title">Pilih Nomor Peran Laptop Anda</div>
  </div>
  <p>Di layar terminal akan muncul menu pilihan angka <code>1</code> sampai <code>4</code>:</p>
  <ul>
    <li>Di <strong>Laptop 1</strong>, ketik angka <code>1</code> lalu Enter (Penyerang).</li>
    <li>Di <strong>Laptop 2</strong>, ketik angka <code>2</code> lalu Enter (Target Aman / Hardened).</li>
    <li>Di <strong>Laptop 3</strong>, ketik angka <code>3</code> lalu Enter (Target Rentan / Unhardened).</li>
    <li>Di <strong>Laptop 4</strong>, ketik angka <code>4</code> lalu Enter (Monitor Log SIEM).</li>
  </ul>
  <p>Tunggu proses otomatis selesai (~30 detik untuk Laptop 2 &amp; 3 karena menjalankan audit keamanan <strong>Lynis</strong> asli). Setelah selesai, terminal akan memunculkan alamat seperti <code>http://192.168.1.31:5000</code>.</p>
</div>

<div class="callout-tip">
  <strong>BUKA DI BROWSER:</strong>
  Buka Google Chrome / Microsoft Edge di laptop masing-masing dan kunjungi alamat <code>http://&lt;IP_LAPTOP&gt;:5000</code> yang muncul di terminal. Biarkan jendela terminal tetap menyala!
</div>

<div class="page-break"></div>

<h2>BAB 3: URUTAN PENGUJIAN BERSAMA DI BROWSER (HARI-H)</h2>
<p>Setelah ke-4 laptop sudah menyala dan membuka browser masing-masing, ikuti urutan demo ini:</p>

<div class="step-card">
  <div class="step-header">
    <div class="step-num">1</div>
    <div class="step-title">Hubungkan Semua Laptop Otomatis (1 Klik!)</div>
  </div>
  <p>
    Di browser <strong>Laptop 1</strong> dan <strong>Laptop 4</strong>, klik tombol biru <strong>"Cari Laptop Teman Otomatis di Wi-Fi"</strong>. Dalam ~1 detik, sistem otomatis menemukan IP Laptop 1, 2, 3, dan 4.
    <em>(Jika Wi-Fi kampus memblokir scan otomatis, cukup ketik IP masing-masing laptop secara manual di kotak yang tersedia lalu klik OK/Cek).</em>
  </p>
</div>

<div class="step-card">
  <div class="step-header">
    <div class="step-num">2</div>
    <div class="step-title">Uji 1 &mdash; Cek Koneksi &amp; Latensi Ping (&lt; 5 ms)</div>
  </div>
  <p>
    Di browser <strong>Laptop 1</strong>, klik tombol <strong>Ping Laptop 3</strong> dan <strong>Ping Laptop 2</strong>. Pastikan di kotak output terminal muncul rata-rata latensi &lt; 5 ms. <strong>Screenshot hasilnya!</strong>
  </p>
</div>

<div class="step-card">
  <div class="step-header">
    <div class="step-num">3</div>
    <div class="step-title">Uji 2 &mdash; Scan Port dengan Nmap (Uji Firewall UFW)</div>
  </div>
  <p>
    Di browser <strong>Laptop 1</strong>, klik <strong>Scan Laptop 3</strong> lalu klik <strong>Scan Laptop 2</strong>.
    Pada Laptop 3 (tanpa UFW), port tertutup langsung membalas <em>closed</em>; sedangkan pada Laptop 2 (UFW aktif), hanya port resmi (22, 80, 5000) yang terbuka dan puluhan port lainnya berstatus <strong>FILTERED</strong>. <strong>Screenshot perbandingannya!</strong>
  </p>
</div>

<div class="step-card">
  <div class="step-header">
    <div class="step-num">4</div>
    <div class="step-title">Uji 3 &mdash; Serang Password SSH ke Laptop 3 (Target Rentan)</div>
  </div>
  <p>
    Di browser <strong>Laptop 1</strong>, klik tombol <strong>Serang Laptop 3 (Hydra)</strong>. Dalam hitungan detik muncul hasil: <strong>BERHASIL TEMBUS!</strong> password user <code>korban</code> adalah <code>password123</code>. Di layar browser <strong>Laptop 3</strong> dan <strong>Laptop 4</strong> juga langsung muncul peringatan merah bahwa sistem dibobol! <strong>Screenshot!</strong>
  </p>
</div>

<div class="step-card">
  <div class="step-header">
    <div class="step-num">5</div>
    <div class="step-title">Uji 4 &mdash; Serang Password SSH ke Laptop 2 (Target Aman &amp; Fail2ban)</div>
  </div>
  <p>
    Di browser <strong>Laptop 1</strong>, klik tombol <strong>Serang Laptop 2 (Hydra)</strong>. Setelah 3x salah password, Fail2ban otomatis memblokir IP Laptop 1 dan verifikasi port 22 langsung ditolak!
    Di layar browser <strong>Laptop 2</strong> dan <strong>Laptop 4</strong>, lencana merah <strong>IP DIBLOKIR FAIL2BAN</strong> langsung menyala lengkap dengan jam serangan dan tabel lognya! <strong>Screenshot!</strong>
  </p>
</div>

<h2>BAB 4: CHECKLIST BUKTI SCREENSHOT &amp; RESET DEMO</h2>
<table>
  <tr>
    <th style="width: 8%;">No</th>
    <th style="width: 52%;">Bukti Tangkapan Layar (untuk Bab IV Laporan Word)</th>
    <th style="width: 28%;">Diambil dari Layar</th>
    <th style="width: 12%; text-align: center;">Cek</th>
  </tr>
  <tr><td>1</td><td>Hasil uji Ping &lt; 5 ms dan Scan Port Nmap (Laptop 3 vs Laptop 2)</td><td>Browser Laptop 1</td><td style="text-align:center;">[ ]</td></tr>
  <tr><td>2</td><td>Hasil Hydra berhasil menembus Laptop 3 (<code>korban:password123</code>)</td><td>Browser Laptop 1 &amp; 3</td><td style="text-align:center;">[ ]</td></tr>
  <tr><td>3</td><td>Hasil Hydra ditolak &amp; IP diblokir oleh Fail2ban pada Laptop 2</td><td>Browser Laptop 1 &amp; 2</td><td style="text-align:center;">[ ]</td></tr>
  <tr><td>4</td><td>Grafik perbandingan skor audit Lynis asli &amp; Checklist 4 Uji hijau</td><td>Browser Laptop 4 (SIEM)</td><td style="text-align:center;">[ ]</td></tr>
  <tr><td>5</td><td>Tabel log gabungan real-time (timestamp, IP penyerang, status)</td><td>Browser Laptop 4 (SIEM)</td><td style="text-align:center;">[ ]</td></tr>
  <tr><td>6</td><td>Foto dokumentasi kelompok saat praktikum bersama (Lampiran)</td><td>Kamera HP</td><td style="text-align:center;">[ ]</td></tr>
</table>

<div class="callout-tip">
  <strong>CARA DEMO ULANG DI DEPAN DOSEN:</strong>
  Jika IP Laptop 1 sudah terlanjur diblokir saat latihan sebelum maju demo, cukup klik tombol <strong>"Buka Blokir IP (Reset Demo)"</strong> di halaman browser <strong>Laptop 2</strong>! Tidak perlu mengetik perintah apa pun di terminal.
</div>

</body>
</html>
"""

async def generate_pdf():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    html_path = os.path.join(script_dir, "tutorial_tugas_besar.html")
    pdf_path = os.path.join(script_dir, "Panduan_Lengkap_Tugas_Besar_Keamanan_OS.pdf")

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(HTML_CONTENT)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(f"file:///{html_path.replace(os.sep, '/')}")
        await page.wait_for_load_state("networkidle")
        await page.pdf(
            path=pdf_path,
            format="A4",
            print_background=True,
            display_header_footer=False,
            margin={"top": "8mm", "bottom": "8mm", "left": "8mm", "right": "8mm"},
        )
        print(f"[+] PDF Berhasil Diperbarui di: {pdf_path}")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(generate_pdf())
