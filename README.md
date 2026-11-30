# CyberShield Lab — Tugas Besar Sistem Operasi (Tema D)

Sistem laboratorium **Keamanan Sistem Operasi (OS Hardening & Security Audit)** berbasis **4 Laptop** yang dirancang agar **sangat mudah dijalankan dan dipahami**: cukup **1 perintah** di setiap laptop, dilengkapi **deteksi IP otomatis di Wi-Fi**, **pengujian serangan nyata lewat Web UI**, dan **monitoring SIEM terpusat tanpa konfigurasi manual**.

---

## 👥 Anggota Kelompok
1. **Rafi Dzaka Pratama P** (NIM: 123240104) &ndash; *Project Lead & Target Hardening*
2. [Nama Anggota 2] (NIM: [NIM 2]) &ndash; *Red Team Attacker*
3. [Nama Anggota 3] (NIM: [NIM 3]) &ndash; *Baseline Engineer*
4. [Nama Anggota 4] (NIM: [NIM 4]) &ndash; *SIEM & Log Monitoring*

---

## 🖥️ Pembagian Peran 4 Laptop

Semua laptop cukup terhubung ke **1 Wi-Fi / Hotspot HP yang sama**:

| Laptop | Peran | Fungsi Utama | Tampilan Web Dashboard |
| :---: | :--- | :--- | :--- |
| **Laptop 1** | **Penyerang (Attacker)** | Menjalankan uji Ping, scan port Nmap, dan brute force SSH Hydra | Tombol 4 uji nyata + hasil terminal asli |
| **Laptop 2** | **Target Aman (Hardened)** | Server dengan SSH ketat, UFW Firewall, Fail2ban Auto-Ban, Auditd, Kernel Sysctl, Lynis | Status blokir IP, skor Lynis, parameter kernel, log masuk |
| **Laptop 3** | **Target Rentan (Baseline)** | Server default tanpa firewall & tanpa Fail2ban sebagai pembanding | Peringatan celah, skor Lynis awal, log pembobolan |
| **Laptop 4** | **Monitor Log (SIEM)** | Memantau status 4 laptop, grafik perbandingan Lynis, dan log gabungan | Radar 4 node, checklist 4 uji, grafik & log real-time |

---

## 🚀 Cara Menjalankan (Hanya 1 Perintah di Semua Laptop!)

Di terminal Ubuntu/Kali Linux masing-masing laptop, ketik:

```bash
git clone https://github.com/MassJakaa/Tubes-SO.git
cd Tubes-SO
sudo bash mulai.sh
```

*(Jika folder sudah ada sebelumnya, cukup jalankan `cd Tubes-SO && git pull && sudo bash mulai.sh`).*

Setelah menu muncul:
1. Ketik angka peran laptop Anda (`1`, `2`, `3`, atau `4`), lalu tekan **Enter**.
2. Skrip otomatis memasang seluruh kebutuhan, mengatur sistem operasi, dan menyalakan Web UI.
3. Buka Google Chrome / Edge dan kunjungi alamat **`http://<IP_LAPTOP>:5000`** yang tercetak di layar terminal!
4. Di **Laptop 1** dan **Laptop 4**, klik tombol **"🔍 Cari Laptop Teman Otomatis di Wi-Fi"** — semua laptop langsung terhubung otomatis tanpa perlu setup Rsyslog atau edit file konfigurasi manual.

---

## 📂 Struktur Direktori Baru yang Rapi

```text
Tugas_Besar_Keamanan_OS/
├── mulai.sh                                      <-- 1 skrip utama untuk semua 4 laptop
├── app/
│   ├── server.py                                 <-- Web server & API multi-node terpadu
│   ├── system_ops.py                             <-- Inspeksi kernel, Lynis, UFW, Fail2ban, & parser log
│   ├── wordlist.txt                              <-- Kamus password pengujian Hydra
│   └── templates/                                <-- Antarmuka Web khusus untuk masing-masing peran (1-4)
├── Panduan_Lengkap_Tugas_Besar_Keamanan_OS.pdf   <-- Panduan langkah demi langkah untuk semua anggota
├── Laporan_Akhir_Tugas_Besar_Keamanan_OS.docx    <-- Draf Laporan Akhir format Microsoft Word
├── Laporan_Akhir_Tugas_Besar_Keamanan_OS.md      <-- Naskah Laporan Akhir format Markdown
├── generate_report_docx.py                       <-- Generator Laporan Word (.docx)
└── build_tutorial_pdf.py                         <-- Generator Panduan PDF
```
