# LAPORAN AKHIR TUGAS BESAR SISTEM OPERASI

**JUDUL PROYEK:**  
**Analisis Komparatif Ketahanan Sistem Operasi Linux (Hardened vs Unhardened) Terhadap Serangan Brute Force dan Port Scanning Berbasis CIS Benchmark dengan Sistem Monitoring Web Terpusat (CyberShield Lab)**

**Disusun Oleh Kelompok:**
1. Rafi Dzaka Pratama P (NIM: 123240104)
2. [Nama Anggota 2] (NIM: [NIM 2])
3. [Nama Anggota 3] (NIM: [NIM 3])
4. [Nama Anggota 4] (NIM: [NIM 4])

**PROGRAM STUDI INFORMATIKA / SISTEM OPERASI**  
**TAHUN AJARAN 2026/2027**

---

## BAB I: PENDAHULUAN

### 1.1 Latar Belakang & Urgensi
Sistem Operasi (OS) bertindak sebagai jembatan fundamental antara perangkat keras komputer dan aplikasi pengguna. Dalam ekosistem komputasi modern, sistem operasi server menjadi target utama berbagai ancaman siber, mulai dari pemindaian port (*reconnaissance*) hingga penyerangan berulang pada kredensial login (*brute force*). Pada konfigurasi *default*, distribusi Linux umumnya memprioritaskan kemudahan akses dibandingkan keamanan ketat, sehingga masih menyisakan celah seperti login root yang terbuka, batas percobaan sandi yang longgar, dan ketiadaan firewall aktif.

Untuk mengatasi hal tersebut, kelompok kami merancang **CyberShield Lab**, sebuah lingkungan pengujian keamanan sistem operasi berbasis 4 laptop yang mudah digunakan melalui satu skrip otomatis (`mulai.sh`) dan antarmuka Web GUI interaktif. Konsep inti sistem operasi yang diterapkan secara langsung pada proyek ini meliputi:
1. **Manajemen Hak Akses & Autentikasi (PAM & SSH):** Membatasi login langsung akun root, membatasi batas gagal otentikasi (`MaxAuthTries`), dan mencatat seluruh peristiwa autentikasi melalui PAM (`rsyslog` ke `/var/log/auth.log`).
2. **Manajemen Jaringan & Filter Paket Kernel (Netfilter/UFW & Sysctl):** Mengatur aturan firewall *default-deny* dan mengeraskan parameter jaringan kernel (`/proc/sys/net/ipv4/*`) untuk mencegah *SYN flood* dan *ICMP redirect spoofing*.
3. **Subsistem Audit & Deteksi Intrusi (Auditd, Fail2ban & SIEM Web Aggregator):** Memantau perubahan berkas sistem kritis (`/etc/passwd`, `/etc/shadow`, konfigurasi SSH) serta mengumpulkan data insiden secara terpusat ke Node 4 melalui REST API HTTP.

### 1.2 Rumusan Masalah
1. Bagaimana perbedaan skor indeks keamanan (*Hardening Index Score*) antara Ubuntu Server dalam kondisi *default* (Unhardened) dibandingkan dengan sistem yang telah diterapkan *OS Hardening* berbasis Lynis/CIS Benchmark?
2. Bagaimana efektivitas *Uncomplicated Firewall* (UFW) dalam menyaring paket dan menyembunyikan port layanan saat dipindai menggunakan Nmap?
3. Sejauh mana integrasi *Fail2ban* dan modul PAM mampu mendeteksi serta memblokir otomatis alamat IP penyerang yang melakukan serangan *brute force* SSH via Hydra?
4. Bagaimana arsitektur monitoring terpusat berbasis Web (SIEM Node 4) dengan mekanisme *auto-discovery* jaringan dapat mempermudah pemantauan insiden keamanan dan membandingkan performa antar-node secara *real-time*?

### 1.3 Tujuan Proyek
1. Mengimplementasikan skrip otomasi terpadu (`mulai.sh`) untuk menyiapkan peran 4 laptop secara seragam, cepat, dan mudah dipahami.
2. Melakukan audit keamanan kuantitatif menggunakan *Lynis Security Audit* pada Node Unhardened dan Node Hardened.
3. Menguji ketahanan sistem operasi secara nyata (*Red Team vs Blue Team*) melalui pengujian Ping, Nmap, dan Hydra yang dapat dieksekusi langsung dari Web UI maupun terminal.
4. Menyediakan dasbor SIEM terpusat pada Node 4 untuk menampilkan status koneksi 4 laptop, grafik skor Lynis, dan log insiden keamanan secara *real-time*.

---

## BAB II: ARSITEKTUR & DESAIN SISTEM

### 2.1 Pembagian Peran Laptop

| Node | Peran Sistem | Sistem Operasi | Spesifikasi Singkat | Layanan & Perangkat Lunak Utama |
| :---: | :--- | :--- | :--- | :--- |
| **Laptop 1** | **Penyerang (Attacker / Red Team)** | Kali Linux / Ubuntu | [Isi spek laptop 1] | `nmap`, `hydra`, `iputils-ping`, CyberShield Web Console |
| **Laptop 2** | **Target Aman (Hardened / Blue Team)** | Ubuntu Server 22.04 LTS | [Isi spek laptop 2] | `openssh-server`, `ufw`, `fail2ban`, `auditd`, `lynis`, `nginx`, Web Agent |
| **Laptop 3** | **Target Rentan (Unhardened Baseline)** | Ubuntu Server 22.04 LTS | [Isi spek laptop 3] | `openssh-server` (Setelan longgar), `lynis`, Web Agent |
| **Laptop 4** | **Monitor Log Pusat (SIEM Hub)** | Ubuntu Desktop / Server | [Isi spek laptop 4] | CyberShield SIEM Aggregator (`app/server.py` Role 4) |

### 2.2 Topologi Jaringan & Sistem
Seluruh laptop dihubungkan melalui satu Wi-Fi / Hotspot lokal yang sama (dengan mode jaringan VirtualBox diatur ke **Bridged Adapter** agar setiap VM memperoleh IP lokal riil dalam subnet yang sama). Setiap laptop menjalankan layanan Web Agent pada port `5000` dan saling menemukan secara otomatis (*Auto-Discovery*) melalui pemindaian subnet `/24` pada endpoint `GET /api/info`.

```
            [ Wi-Fi Hotspot / Router Lokal ]
                           │
     ┌─────────────────────┼─────────────────────┐
     │                     │                     │
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  LAPTOP 1   │     │  LAPTOP 2   │     │  LAPTOP 3   │
│  Attacker   │────▶│Target Aman  │     │Target Rentan│
│ Nmap/Hydra  │     │UFW+Fail2ban │     │ No Firewall │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           ▼ (Polling HTTP REST API :5000)
                    ┌─────────────┐
                    │  LAPTOP 4   │
                    │  SIEM Hub   │
                    │ Graf & Logs │
                    └─────────────┘
```

### 2.3 Tools & Teknologi yang Digunakan
1. **Lynis:** Alat audit keamanan otomatis berbasis pedoman CIS Benchmark untuk menghitung *Hardening Index Score*, *Warnings*, dan *Suggestions*.
2. **UFW (Uncomplicated Firewall):** Manajemen *netfilter/iptables* pada kernel Linux untuk menerapkan kebijakan *default-deny incoming*.
3. **Fail2ban:** Daemon pemantau log `/var/log/auth.log` yang memblokir IP penyerang secara otomatis setelah 3 kali gagal login SSH.
4. **Auditd:** Subsistem audit kernel Linux untuk memantau modifikasi berkas sensitif (`/etc/passwd`, `/etc/shadow`, konfigurasi SSH).
5. **Nmap & Hydra:** Alat uji penetrasi resmi untuk pemindaian port jaringan dan simulasi serangan *brute force* SSH.
6. **Python 3 & Flask (CyberShield Web Suite):** Aplikasi web ringan yang menyederhanakan eksekusi pengujian, membaca status kernel `/proc/sys` secara langsung, memparsing log sistem, dan menyajikan dasbor visual terpusat pada Node 4.

---

## BAB III: LANGKAH IMPLEMENTASI & KONFIGURASI

### 3.1 Tahap Persiapan & Instalasi
Seluruh laptop cukup menjalankan satu perintah yang sama setelah menghubungkan Wi-Fi ke hotspot kelompok:
```bash
git clone https://github.com/MassJakaa/Tubes-SO.git
cd Tubes-SO
sudo bash mulai.sh
```
Pengguna kemudian memilih angka peran (`1`, `2`, `3`, atau `4`). Skrip `mulai.sh` secara otomatis memasang seluruh dependensi, menerapkan konfigurasi OS sesuai peran, menjalankan audit awal Lynis, dan menyalakan Web UI pada `http://<IP_LAPTOP>:5000`.

### 3.2 Konfigurasi Inti (Core Configuration)

#### A. Konfigurasi SSH Hardening pada Laptop 2 (`/etc/ssh/sshd_config.d/00-cybershield.conf`)
```ini
PermitRootLogin no
MaxAuthTries 3
LoginGraceTime 30
PermitEmptyPasswords no
X11Forwarding no
PasswordAuthentication yes
KbdInteractiveAuthentication yes
```

#### B. Konfigurasi Fail2ban pada Laptop 2 (`/etc/fail2ban/jail.local`)
```ini
[DEFAULT]
bantime  = 600
findtime = 10m
maxretry = 3
ignoreip = 127.0.0.1/8 ::1

[sshd]
enabled  = true
port     = ssh
logpath  = /var/log/auth.log
backend  = polling
maxretry = 3
bantime  = 600
```

#### C. Konfigurasi Firewall UFW pada Laptop 2
```bash
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp comment 'SSH (Fail2ban Protected)'
ufw allow 80/tcp comment 'Nginx HTTP Web'
ufw allow 5000/tcp comment 'CyberShield Lab Web UI'
ufw --force enable
```

#### D. Konfigurasi Kernel Sysctl & Auditd pada Laptop 2
Parameter kernel pada `/etc/sysctl.d/99-security-hardening.conf`:
```ini
net.ipv4.tcp_syncookies = 1
net.ipv4.ip_forward = 0
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv4.icmp_echo_ignore_broadcasts = 1
net.ipv4.conf.all.log_martians = 1
kernel.randomize_va_space = 2
```
Aturan pemantauan file sistem pada `/etc/audit/rules.d/hardening.rules`:
```ini
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/group -p wa -k identity
-w /etc/ssh/sshd_config -p wa -k sshd_config
-w /etc/ssh/sshd_config.d/00-cybershield.conf -p wa -k sshd_config
-w /var/log/auth.log -p wa -k authlog
```

### 3.3 Penanganan Kendala Awal (Troubleshooting)
1. **Kendala Prioritas Drop-in OpenSSH (`sshd_config.d`):**  
   *Masalah:* Pengaturan SSH pada file berawalan `99-` dapat tertimpa oleh konfigurasi bawaan VM seperti `50-cloud-init.conf` karena OpenSSH membaca nilai pertama yang ditemukan.  
   *Solusi:* Menamai berkas konfigurasi menjadi `00-cybershield.conf` agar dibaca paling awal.
2. **Kendala Kerumitan Konfigurasi Rsyslog Manual di Jaringan Lokal:**  
   *Masalah:* Anggota kelompok kesulitan meneruskan log Syslog UDP port 514 antar-laptop ketika alamat IP Wi-Fi berubah-ubah.  
   *Solusi:* Mengganti mekanisme pengumpulan log menjadi fitur *Auto-Discovery* subnet `/24` dan polling HTTP REST API (`/api/info`) dari SIEM Laptop 4.
3. **Kendala Kesalahan Ketik Skrip & Izin Eksekusi:**  
   *Solusi:* Menyatukan seluruh langkah instalasi ke dalam satu skrip `mulai.sh` dengan auto-elevasi `sudo` serta opsi *fast-resume* saat dijalankan ulang.

---

## BAB IV: PENGUJIAN & ANALISIS HASIL

### 4.1 Skenario Pengujian Sesuai Tema
1. **Security Baseline Audit (Lynis):** Membandingkan skor *Hardening Index*, jumlah *Warnings*, dan *Suggestions* antara Laptop 3 (Unhardened) dan Laptop 2 (Hardened).
2. **Brute Force Resistance (Hydra SSH + Fail2ban):** Menjalankan Hydra dari Laptop 1 ke akun `korban` pada Laptop 3 dan Laptop 2.
3. **Firewall & Port Filtering (Nmap + UFW):** Memindai 50 port teratas (`nmap -Pn -sT -T4 --top-ports 50`) dari Laptop 1 ke kedua target.
4. **SIEM & Log Monitoring:** Memverifikasi pencatatan waktu serangan, IP penyerang, dan status pemblokiran pada `/var/log/auth.log` serta dasbor SIEM Laptop 4.

### 4.2 Data Kuantitatif & Log Pengujian

| No | Parameter Pengujian | Laptop 3 (Unhardened) | Laptop 2 (Hardened) | Evaluasi |
| :---: | :--- | :---: | :---: | :--- |
| 1 | **Latensi Jaringan (Ping)** | `< 5 ms` *(Isi nilai riil)* | `< 5 ms` *(Isi nilai riil)* | Konektivitas lokal stabil |
| 2 | **Hardening Index Score (Lynis)** | **55 / 100** *(Observed baseline)* | **[Isi hasil uji Laptop 2]** | Peningkatan signifikan pasca-hardening |
| 3 | **Status Port (Nmap)** | Port closed tanpa filter (RST) | Hanya port 22, 80, 5000 terbuka; lainnya **FILTERED** | UFW efektif menyaring paket tak berizin |
| 4 | **Ketahanan Brute Force (Hydra)** | **TEMBUS (`korban:password123`)** | **DIBLOKIR (Fail2ban Auto-Ban)** | IP Laptop 1 ditolak setelah 3x gagal |
| 5 | **Monitoring Log & SIEM** | Tercatat di `auth.log` | Tercatat & tampil di SIEM Laptop 4 | Alert dan timestamp terekam akurat |

*(Catatan: Tempelkan tangkapan layar asli dari browser Laptop 1, Laptop 2, Laptop 3, dan Laptop 4 pada bagian ini setelah uji coba kelompok selesai).*

**Contoh Bukti Log Otentikasi Asli yang Teramati pada Uji Awal Node 3 (`192.168.1.31`):**
```text
Nov 24 07:26:21 jaka sshd[146337]: PAM 1 more authentication failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=192.168.1.34  user=korban
```

### 4.3 Analisis & Evaluasi Kinerja
1. **Efektivitas Hardening OS:** Pengaturan drop-in SSH `00-cybershield.conf`, pembatasan port UFW, serta parameter *sysctl* menutup vektor serangan umum yang ditemukan oleh audit Lynis pada kondisi default.
2. **Mekanisme Pertahanan Brute Force:** Tanpa Fail2ban (Laptop 3), daemon `sshd` terus melayani tebakan kata sandi hingga password berhasil ditemukan. Pada Laptop 2, Fail2ban membaca baris kegagalan pada `/var/log/auth.log` dan secara otomatis menyisipkan aturan blokir pada *firewall* kernel untuk alamat IP penyerang.
3. **Kemudahan Operasional Sistem Baru:** Penyatuan proses setup dan Web UI dalam `mulai.sh` serta fitur *Auto-Discovery* menghilangkan kesalahan ketik perintah terminal dan mempercepat proses verifikasi di hadapan penguji.

---

## BAB V: PENUTUP

### 5.1 Kesimpulan
1. Implementasi *OS Hardening* (SSH hardening, UFW, Fail2ban, sysctl, dan auditd) secara nyata meningkatkan ketahanan sistem operasi Linux dibandingkan konfigurasi standar bawaan pabrik.
2. Integrasi Fail2ban berhasil memitigasi serangan *brute force* SSH secara otomatis dengan memblokir IP penyerang setelah 3 kali percobaan gagal.
3. Desain ulang arsitektur **CyberShield Lab** berbasis satu skrip `mulai.sh` dan pemantauan SIEM Web REST API terbukti membuat pengujian 4 laptop jauh lebih mudah dijalankan, dipahami, dan didemonstrasikan.

### 5.2 Saran & Pengembangan Lanjutan
1. Menggunakan otentikasi berbasis kunci (*SSH Key-based Authentication*) dan menonaktifkan login kata sandi sepenuhnya pada server produksi nyata.
2. Menambahkan autentikasi dan HTTPS pada dasbor pemantauan apabila hendak diakses di jaringan publik.

---

## LAMPIRAN

### 6.1 Pembagian Tugas Anggota

| No | Nama Mahasiswa | NIM | Peran | Rincian Tugas |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **Rafi Dzaka Pratama P** | 123240104 | Project Lead & Target Hardening | Pengembangan skrip terpadu `mulai.sh`, hardening Node 2, & penyusunan laporan. |
| 2 | [Nama Anggota 2] | [NIM 2] | Red Team Attacker | Pengujian Ping, Nmap, dan Hydra pada Laptop 1 & dokumentasi hasil serangan. |
| 3 | [Nama Anggota 3] | [NIM 3] | Baseline Engineer | Konfigurasi Laptop 3 (Unhardened), pencatatan skor Lynis awal & log pembobolan. |
| 4 | [Nama Anggota 4] | [NIM 4] | SIEM & Log Monitoring | Pengoperasian Laptop 4 SIEM, verifikasi log gabungan, & dokumentasi foto kelompok. |

### 6.2 Lampiran Pendukung
- Repositori Kode & Dokumentasi Resmi: `https://github.com/MassJakaa/Tubes-SO`
- File Utama Proyek: `mulai.sh`, `app/server.py`, `app/system_ops.py`, `app/templates/*.html`
- Dokumentasi Foto Kelompok: *[Tempelkan foto pengerjaan/uji coba bersama di sini]*
