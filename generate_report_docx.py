import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def add_styled_table(doc, headers, rows):
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        set_cell_background(cell, "1F497D")
        set_cell_margins(cell, 90, 90, 100, 100)
        run = cell.paragraphs[0].runs[0]
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.size = Pt(10)

    for row_idx, r_data in enumerate(rows, start=1):
        for col_idx, text in enumerate(r_data):
            cell = table.cell(row_idx, col_idx)
            cell.text = text
            cell.paragraphs[0].runs[0].font.size = Pt(9.5)
            set_cell_margins(cell, 75, 75, 100, 100)
            if row_idx % 2 == 0:
                set_cell_background(cell, "F2F2F2")
    return table


def create_report():
    doc = docx.Document()

    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(6)

    # COVER
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(36)
    title_p.paragraph_format.space_after = Pt(12)
    run_t = title_p.add_run("LAPORAN AKHIR TUGAS BESAR SISTEM OPERASI")
    run_t.bold = True
    run_t.font.size = Pt(16)
    run_t.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p.paragraph_format.space_after = Pt(28)
    run_sub = sub_p.add_run(
        "Analisis Komparatif Ketahanan Sistem Operasi Linux (Hardened vs Unhardened)\n"
        "Terhadap Serangan Brute Force dan Port Scanning Berbasis CIS Benchmark\n"
        "dengan Sistem Monitoring Web Terpusat (CyberShield Lab)"
    )
    run_sub.bold = True
    run_sub.font.size = Pt(13)

    meta_p = doc.add_paragraph()
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_p.paragraph_format.space_after = Pt(36)
    r_meta = meta_p.add_run(
        "Disusun Oleh:\n"
        "1. Rafi Dzaka Pratama P (NIM: 123240104)\n"
        "2. [Nama Anggota 2] (NIM: [NIM 2])\n"
        "3. [Nama Anggota 3] (NIM: [NIM 3])\n"
        "4. [Nama Anggota 4] (NIM: [NIM 4])\n\n"
        "PROGRAM STUDI INFORMATIKA\n"
        "MATA KULIAH SISTEM OPERASI\n"
        "2026/2027"
    )
    r_meta.font.size = Pt(11)

    doc.add_page_break()

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0x1F, 0x49, 0x7D)

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(12.5)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    def add_code(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.left_indent = Inches(0.2)
        run = p.add_run(text)
        run.font.name = 'Consolas'
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    # BAB I
    add_h1("BAB I: PENDAHULUAN")
    add_h2("1.1 Latar Belakang & Urgensi")
    doc.add_paragraph(
        "Sistem Operasi (OS) bertindak sebagai jembatan fundamental antara perangkat keras komputer dan aplikasi pengguna. "
        "Dalam ekosistem komputasi modern, sistem operasi server menjadi target utama berbagai ancaman siber, mulai dari "
        "pemindaian port (reconnaissance) hingga penyerangan berulang pada kredensial login (brute force). "
        "Pada konfigurasi default, distribusi Linux memprioritaskan kemudahan akses dibandingkan keamanan ketat, "
        "sehingga masih menyisakan celah seperti login root yang terbuka, batas percobaan sandi yang longgar, dan ketiadaan firewall aktif."
    )
    doc.add_paragraph(
        "Untuk mengatasi hal tersebut, kelompok kami merancang CyberShield Lab, sebuah lingkungan pengujian keamanan sistem "
        "operasi berbasis 4 laptop yang mudah dijalankan melalui satu skrip otomatis (mulai.sh) dan antarmuka Web GUI interaktif:\n"
        "1. Manajemen Hak Akses & Autentikasi (PAM & SSH): Membatasi login root, membatasi batas gagal autentikasi (MaxAuthTries), serta mencatat event login via rsyslog ke /var/log/auth.log.\n"
        "2. Manajemen Jaringan & Filter Paket Kernel (Netfilter/UFW & Sysctl): Menerapkan aturan firewall default-deny dan mengeraskan parameter /proc/sys/net/ipv4/* untuk menangkal SYN flood.\n"
        "3. Subsistem Audit & Deteksi Intrusi (Auditd, Fail2ban & SIEM Web Aggregator): Memantau file sensitif (/etc/passwd, /etc/shadow, sshd_config) dan memantau insiden secara terpusat di Node 4."
    )

    add_h2("1.2 Rumusan Masalah")
    doc.add_paragraph(
        "1. Bagaimana perbedaan skor indeks keamanan (Hardening Index Score) antara Ubuntu Server kondisi default (Unhardened) dibandingkan dengan sistem yang telah diterapkan OS Hardening berbasis Lynis/CIS Benchmark?\n"
        "2. Bagaimana efektivitas Uncomplicated Firewall (UFW) dalam menyaring paket saat dipindai menggunakan Nmap?\n"
        "3. Sejauh mana integrasi Fail2ban dan modul PAM mampu mendeteksi serta memblokir otomatis IP penyerang pada serangan brute force SSH via Hydra?\n"
        "4. Bagaimana arsitektur monitoring terpusat berbasis Web (SIEM Node 4) dengan mekanisme auto-discovery jaringan dapat mempermudah pemantauan insiden keamanan secara real-time?"
    )

    add_h2("1.3 Tujuan Proyek")
    doc.add_paragraph(
        "1. Mengimplementasikan skrip otomasi terpadu (mulai.sh) untuk menyiapkan peran 4 laptop secara seragam, cepat, dan mudah dipahami.\n"
        "2. Melakukan audit keamanan kuantitatif menggunakan Lynis Security Audit pada Node Unhardened dan Node Hardened.\n"
        "3. Menguji ketahanan sistem operasi secara nyata (Red Team vs Blue Team) melalui Ping, Nmap, dan Hydra dari Web UI maupun terminal.\n"
        "4. Menyediakan dasbor SIEM terpusat pada Node 4 untuk menampilkan status 4 laptop, grafik skor Lynis, dan log insiden real-time."
    )

    # BAB II
    add_h1("BAB II: ARSITEKTUR & DESAIN SISTEM")
    add_h2("2.1 Pembagian Peran Laptop")
    doc.add_paragraph("Proyek ini mengintegrasikan 4 unit laptop yang saling terhubung pada satu jaringan Wi-Fi lokal:")
    add_styled_table(
        doc,
        ["Node", "Peran Sistem", "Sistem Operasi", "Spesifikasi", "Layanan & Tools Utama"],
        [
            ("Laptop 1", "Penyerang (Attacker / Red Team)", "Kali Linux / Ubuntu", "[Isi spek laptop 1]", "nmap, hydra, iputils-ping, Web Console"),
            ("Laptop 2", "Target Aman (Hardened / Blue Team)", "Ubuntu Server 22.04 LTS", "[Isi spek laptop 2]", "openssh-server, ufw, fail2ban, auditd, lynis, nginx"),
            ("Laptop 3", "Target Rentan (Unhardened Baseline)", "Ubuntu Server 22.04 LTS", "[Isi spek laptop 3]", "openssh-server (setelan longgar), lynis, Web Agent"),
            ("Laptop 4", "Monitor Log Pusat (SIEM Hub)", "Ubuntu Desktop / Server", "[Isi spek laptop 4]", "CyberShield SIEM Aggregator (app/server.py Role 4)"),
        ],
    )

    add_h2("2.2 Topologi Jaringan & Sistem")
    doc.add_paragraph(
        "Seluruh laptop dihubungkan ke satu Wi-Fi / Hotspot lokal yang sama (dengan mode VirtualBox Bridged Adapter). "
        "Setiap node menjalankan agen Web CyberShield pada port 5000, dan mendukung Auto-Discovery subnet /24 pada endpoint GET /api/info. "
        "Laptop 1 mengirimkan paket uji Ping, Nmap, dan Hydra ke Laptop 2 dan 3, sedangkan Laptop 4 menarik telemetri dan log gabungan secara berkala."
    )

    add_h2("2.3 Tools & Teknologi yang Digunakan")
    doc.add_paragraph(
        "1. Lynis: Alat audit keamanan otomatis berbasis pedoman CIS Benchmark.\n"
        "2. UFW (Uncomplicated Firewall): Manajemen netfilter/iptables kernel Linux untuk kebijakan default-deny incoming.\n"
        "3. Fail2ban: Daemon pemantau /var/log/auth.log untuk memblokir otomatis IP penyerang setelah 3 kali gagal login.\n"
        "4. Auditd: Subsistem audit kernel Linux untuk melacak modifikasi berkas sensitif.\n"
        "5. Nmap & Hydra: Alat uji penetrasi resmi untuk pemindaian port dan serangan brute force SSH.\n"
        "6. Python 3 & Flask: Backend REST API dan Web UI per-peran untuk mengeksekusi pengujian nyata dan monitoring terpusat."
    )

    # BAB III
    add_h1("BAB III: LANGKAH IMPLEMENTASI & KONFIGURASI")
    add_h2("3.1 Tahap Persiapan & Instalasi")
    doc.add_paragraph("Di setiap laptop, kelompok cukup menjalankan satu perintah yang sama:")
    add_code("git clone https://github.com/MassJakaa/Tubes-SO.git\ncd Tubes-SO\nsudo bash mulai.sh")
    doc.add_paragraph("Setelah memilih peran (1, 2, 3, atau 4), mulai.sh otomatis menginstal dependensi, menerapkan konfigurasi OS, menjalankan Lynis, dan menyalakan Web UI pada http://<IP_LAPTOP>:5000.")

    add_h2("3.2 Konfigurasi Inti (Core Configuration)")
    doc.add_paragraph("A. Konfigurasi SSH Hardening pada Laptop 2 (/etc/ssh/sshd_config.d/00-cybershield.conf):")
    add_code("PermitRootLogin no\nMaxAuthTries 3\nLoginGraceTime 30\nPermitEmptyPasswords no\nX11Forwarding no\nPasswordAuthentication yes")

    doc.add_paragraph("B. Konfigurasi Fail2ban pada Laptop 2 (/etc/fail2ban/jail.local):")
    add_code("[sshd]\nenabled  = true\nport     = ssh\nlogpath  = /var/log/auth.log\nbackend  = polling\nmaxretry = 3\nbantime  = 600")

    doc.add_paragraph("C. Konfigurasi UFW & Sysctl pada Laptop 2:")
    add_code("ufw default deny incoming && ufw default allow outgoing\nufw allow 22/tcp && ufw allow 80/tcp && ufw allow 5000/tcp\nufw --force enable")
    add_code("net.ipv4.tcp_syncookies = 1\nnet.ipv4.ip_forward = 0\nnet.ipv4.conf.all.accept_redirects = 0\nnet.ipv4.icmp_echo_ignore_broadcasts = 1\nkernel.randomize_va_space = 2")

    add_h2("3.3 Penanganan Kendala Awal (Troubleshooting)")
    doc.add_paragraph(
        "1. Prioritas Drop-in OpenSSH (sshd_config.d): Berkas 99- dapat tertimpa oleh 50-cloud-init.conf. Solusi: memberi nama file 00-cybershield.conf agar dibaca paling awal.\n"
        "2. Kerumitan Rsyslog Manual: Anggota kesulitan mengonfigurasi syslog UDP 514 secara manual saat IP Wi-Fi berubah. Solusi: mengganti dengan Auto-Discovery subnet dan HTTP REST API SIEM.\n"
        "3. Kesalahan Ketik & Izin Eksekusi: Diselesaikan dengan menyatukan setup ke satu skrip mulai.sh yang melakukan auto-elevasi sudo."
    )

    # BAB IV
    add_h1("BAB IV: PENGUJIAN & ANALISIS HASIL")
    add_h2("4.1 Skenario Pengujian Sesuai Tema")
    doc.add_paragraph(
        "1. Security Baseline Audit: Perbandingan skor Hardening Index, Warnings, dan Suggestions Lynis antara Laptop 3 dan Laptop 2.\n"
        "2. Brute Force Resistance: Serangan Hydra SSH dari Laptop 1 terhadap user 'korban' pada Laptop 3 dan Laptop 2.\n"
        "3. Firewall & Port Filtering: Pemindaian Nmap (--top-ports 50) dari Laptop 1 ke Laptop 3 dan Laptop 2.\n"
        "4. SIEM & Log Monitoring: Verifikasi pencatatan waktu, IP penyerang, dan status blokir di /var/log/auth.log serta dasbor SIEM Laptop 4."
    )

    add_h2("4.2 Data Kuantitatif & Log Pengujian")
    add_styled_table(
        doc,
        ["Parameter Pengujian", "Laptop 3 (Unhardened)", "Laptop 2 (Hardened)", "Evaluasi"],
        [
            ("Latensi Jaringan (Ping)", "< 5 ms [Isi nilai riil]", "< 5 ms [Isi nilai riil]", "Konektivitas lokal stabil"),
            ("Hardening Index (Lynis)", "55 / 100 (Observed baseline)", "[Isi hasil uji Laptop 2]", "Peningkatan keamanan signifikan"),
            ("Status Port (Nmap)", "Port closed tanpa filter (RST)", "Port 22, 80, 5000 open; lainnya FILTERED", "UFW menyaring paket tak berizin"),
            ("Brute Force SSH (Hydra)", "TEMBUS (korban:password123)", "DIBLOKIR (Fail2ban Auto-Ban)", "IP Laptop 1 ditolak setelah 3x gagal"),
            ("SIEM & Log Monitoring", "Tercatat di auth.log", "Tercatat & tampil di SIEM Laptop 4", "Alert dan timestamp akurat"),
        ],
    )
    doc.add_paragraph("Bukti log otentikasi asli yang teramati pada uji awal Laptop 3 (192.168.1.31):")
    add_code("Nov 24 07:26:21 jaka sshd[146337]: PAM 1 more authentication failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=192.168.1.34  user=korban")
    doc.add_paragraph("[Tempelkan tangkapan layar asli dari browser Laptop 1, Laptop 2, Laptop 3, dan Laptop 4 di sini].")

    add_h2("4.3 Analisis & Evaluasi Kinerja")
    doc.add_paragraph(
        "Pengaturan drop-in SSH 00-cybershield.conf, pembatasan port UFW, serta parameter sysctl menutup vektor serangan yang "
        "teridentifikasi oleh audit Lynis pada kondisi default. Tanpa Fail2ban (Laptop 3), layanan sshd terus melayani percobaan kata sandi "
        "hingga berhasil ditembus. Sebaliknya pada Laptop 2, Fail2ban membaca kegagalan pada /var/log/auth.log dan langsung memblokir IP penyerang "
        "pada level firewall kernel. Penyatuan setup melalui mulai.sh dan dasbor SIEM HTTP membuat pengujian jauh lebih mudah dijalankan dan dipahami."
    )

    # BAB V
    add_h1("BAB V: PENUTUP")
    add_h2("5.1 Kesimpulan")
    doc.add_paragraph(
        "1. Implementasi OS Hardening (SSH hardening, UFW, Fail2ban, sysctl, dan auditd) secara nyata meningkatkan ketahanan sistem operasi Linux dibandingkan konfigurasi default.\n"
        "2. Integrasi Fail2ban berhasil memitigasi serangan brute force SSH secara otomatis dengan memblokir IP penyerang setelah 3 kali percobaan gagal.\n"
        "3. Desain ulang CyberShield Lab berbasis satu skrip mulai.sh dan pemantauan SIEM Web REST API terbukti membuat pengujian 4 laptop lebih mudah digunakan, dipahami, dan didemonstrasikan."
    )

    add_h2("5.2 Saran & Pengembangan Lanjutan")
    doc.add_paragraph(
        "1. Menggunakan otentikasi berbasis kunci (SSH Key-based Authentication) dan menonaktifkan login kata sandi sepenuhnya pada server produksi.\n"
        "2. Menambahkan autentikasi dan enkripsi HTTPS pada dasbor pemantauan apabila diakses di jaringan publik."
    )

    # LAMPIRAN
    add_h1("LAMPIRAN")
    add_h2("6.1 Pembagian Tugas Anggota")
    add_styled_table(
        doc,
        ["Nama Mahasiswa", "NIM", "Peran", "Rincian Tugas"],
        [
            ("Rafi Dzaka Pratama P", "123240104", "Project Lead & Hardening", "Pengembangan mulai.sh, hardening Laptop 2, & laporan"),
            ("[Nama Anggota 2]", "[NIM 2]", "Red Team Attacker", "Pengujian Ping, Nmap, dan Hydra pada Laptop 1"),
            ("[Nama Anggota 3]", "[NIM 3]", "Baseline Engineer", "Konfigurasi Laptop 3 (Unhardened) & skor Lynis awal"),
            ("[Nama Anggota 4]", "[NIM 4]", "SIEM & Monitoring", "Pengoperasian Laptop 4 SIEM & dokumentasi kelompok"),
        ],
    )

    add_h2("6.2 Lampiran Pendukung")
    doc.add_paragraph(
        "• Repositori Kode & Dokumentasi Resmi: https://github.com/MassJakaa/Tubes-SO\n"
        "• Berkas Utama Sistem: mulai.sh, app/server.py, app/system_ops.py, app/templates/*.html\n"
        "• Dokumentasi Foto Kelompok: [Lampirkan foto uji coba bersama di sini]"
    )

    output_path = r"d:\.KULIAH\Semester 5\Sistem Operasi\Tugas_Besar_Keamanan_OS\Laporan_Akhir_Tugas_Besar_Keamanan_OS.docx"
    doc.save(output_path)
    print(f"[+] Laporan Word berhasil diperbarui di: {output_path}")


if __name__ == "__main__":
    create_report()
