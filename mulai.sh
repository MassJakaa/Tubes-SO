#!/bin/bash
# ==============================================================================
# CYBERSHIELD LAB - SATU PERINTAH UNTUK SEMUA LAPTOP (TEMA D)
# Mata Kuliah: Sistem Operasi
# Cara pakai: sudo bash mulai.sh
# ==============================================================================

set -e

# Pastikan skrip berjalan sebagai root (sudo) agar tidak ada error izin
if [ "$EUID" -ne 0 ]; then
  echo "[*] Meminta izin administrator (sudo)..."
  exec sudo bash "$0" "$@"
fi

export DEBIAN_FRONTEND=noninteractive
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$SCRIPT_DIR/app"

get_local_ip() {
  local ip
  ip=$(ip route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i=="src") {print $(i+1); exit}}')
  if [ -z "$ip" ]; then
    ip=$(hostname -I 2>/dev/null | awk '{print $1}')
  fi
  echo "${ip:-127.0.0.1}"
}

LOCAL_IP=$(get_local_ip)
HOSTNAME_NOW=$(hostname)
ROLE="${1:-}"

if [ -z "$ROLE" ]; then
  clear
  echo "=============================================================="
  echo "   CYBERSHIELD LAB - TUGAS BESAR SISTEM OPERASI (TEMA D)      "
  echo "=============================================================="
  echo " IP Laptop Ini : $LOCAL_IP"
  echo " Hostname      : $HOSTNAME_NOW"
  echo "--------------------------------------------------------------"
  echo " Pilih peran untuk laptop ini:"
  echo ""
  echo "   [1] Laptop 1 - PENYERANG     (Attacker: Ping, Nmap, Hydra)"
  echo "   [2] Laptop 2 - TARGET AMAN   (Hardened: UFW, Fail2ban, Lynis)"
  echo "   [3] Laptop 3 - TARGET RENTAN (Unhardened: Default SSH, Lynis)"
  echo "   [4] Laptop 4 - MONITOR LOG   (SIEM: Pantau Semua Laptop)"
  echo ""
  echo "=============================================================="
  while true; do
    read -p " Ketik angka [1 / 2 / 3 / 4] lalu tekan Enter: " ROLE
    case "$ROLE" in
      1|2|3|4) break ;;
      *) echo " [!] Pilihan tidak valid. Ketik angka 1, 2, 3, atau 4." ;;
    esac
  done
fi

if [[ ! "$ROLE" =~ ^[1-4]$ ]]; then
  echo "[!] Role harus angka 1, 2, 3, atau 4."
  exit 1
fi

SKIP_SETUP=false
if [ -f "$APP_DIR/node_config.json" ] && grep -q "\"role\": $ROLE" "$APP_DIR/node_config.json"; then
  echo ""
  read -p " [i] Laptop ini sudah pernah disiapkan untuk peran $ROLE. Langsung nyalakan web? [Y/n]: " FAST_ANS
  FAST_ANS="${FAST_ANS:-Y}"
  if [[ "$FAST_ANS" =~ ^[Yy]$ ]]; then
    SKIP_SETUP=true
  fi
fi

APT_UPDATED=0

wait_for_apt_lock() {
  local waited=0
  while fuser /var/lib/apt/lists/lock /var/lib/dpkg/lock /var/lib/dpkg/lock-frontend >/dev/null 2>&1 || pgrep -x apt-get >/dev/null 2>&1 || pgrep -x dpkg >/dev/null 2>&1; do
    if [ "$waited" -eq 0 ]; then
      echo "[*] Ubuntu sedang menjalankan update otomatis di background, menunggu sebentar..."
    fi
    sleep 3
    waited=$((waited + 3))
    if [ "$waited" -ge 90 ]; then
      echo "[!] Update background memakan waktu lama; tetap mencoba melanjutkan dengan Lock Timeout..."
      break
    fi
  done
}

install_packages() {
  local missing=()
  local pkg
  for pkg in "$@"; do
    if ! dpkg -s "$pkg" >/dev/null 2>&1; then
      missing+=("$pkg")
    fi
  done

  if [ "${#missing[@]}" -eq 0 ]; then
    echo "[+] Paket (${*}) sudah terpasang, lanjut..."
    return 0
  fi

  wait_for_apt_lock
  if [ "$APT_UPDATED" -eq 0 ]; then
    echo "[*] Memperbarui daftar paket apt..."
    apt-get -o DPkg::Lock::Timeout=120 update -y -qq
    APT_UPDATED=1
  fi
  echo "[*] Menginstal paket: ${missing[*]}..."
  apt-get -o DPkg::Lock::Timeout=120 install -y -qq "${missing[@]}"
}

if [ "$SKIP_SETUP" = false ]; then
echo ""
echo "=============================================================="
echo " [1/4] Memeriksa & menginstal komponen dasar..."
echo "=============================================================="
install_packages python3 python3-flask python3-psutil iputils-ping curl net-tools

setup_test_user() {
  local USER_TEST="korban"
  local PASS_TEST="password123"
  if id "$USER_TEST" &>/dev/null; then
    echo "$USER_TEST:$PASS_TEST" | chpasswd
  else
    useradd -m -s /bin/bash "$USER_TEST"
    echo "$USER_TEST:$PASS_TEST" | chpasswd
  fi
  echo "[+] Akun uji coba '$USER_TEST' (password: '$PASS_TEST') siap."
}

case "$ROLE" in
  1)
    ROLE_NAME="Laptop 1: Penyerang (Red Team)"
    echo "=============================================================="
    echo " [2/4] Menyiapkan Laptop 1: PENYERANG (Nmap & Hydra)..."
    echo "=============================================================="
    install_packages nmap hydra openssh-client
    if command -v ufw &>/dev/null && ufw status | grep -q "Status: active"; then
      ufw allow 5000/tcp comment 'CyberShield Lab Web UI' >/dev/null 2>&1 || true
    fi
    echo "=============================================================="
    echo " [3/4] Semua tools penyerang (nmap, hydra, ping) siap!"
    echo "=============================================================="
    ;;

  2)
    ROLE_NAME="Laptop 2: Target Aman (Hardened)"
    echo "=============================================================="
    echo " [2/4] Memasang paket keamanan (UFW, Fail2ban, Auditd, Lynis)..."
    echo "=============================================================="
    install_packages openssh-server ufw fail2ban python3-systemd auditd audispd-plugins lynis nginx rsyslog libpam-tmpdir libpam-pwquality debsums apt-show-versions
    systemctl enable --now rsyslog >/dev/null 2>&1 || true
    systemctl enable --now nginx >/dev/null 2>&1 || true
    setup_test_user

    echo "[*] Menerapkan SSH Hardening..."
    mkdir -p /etc/ssh/sshd_config.d
    cat << 'EOF' > /etc/ssh/sshd_config.d/00-cybershield.conf
PermitRootLogin no
MaxAuthTries 3
MaxSessions 2
LoginGraceTime 30
PermitEmptyPasswords no
X11Forwarding no
AllowTcpForwarding no
AllowAgentForwarding no
TCPKeepAlive no
ClientAliveInterval 300
ClientAliveCountMax 2
LogLevel VERBOSE
PasswordAuthentication yes
KbdInteractiveAuthentication yes
EOF
    systemctl restart ssh 2>/dev/null || systemctl restart sshd

    echo "[*] Mengaktifkan Fail2ban Auto-Ban (maks 3x gagal -> ban 10 menit)..."
    touch /var/log/auth.log
    cat << 'EOF' > /etc/fail2ban/jail.local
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
EOF
    systemctl enable --now fail2ban >/dev/null 2>&1
    systemctl restart fail2ban

    echo "[*] Mengaktifkan Firewall UFW (Default Deny Incoming)..."
    ufw --force reset >/dev/null 2>&1
    ufw default deny incoming >/dev/null 2>&1
    ufw default allow outgoing >/dev/null 2>&1
    ufw allow 22/tcp comment 'SSH (Fail2ban Protected)' >/dev/null 2>&1
    ufw allow 80/tcp comment 'Nginx HTTP Web' >/dev/null 2>&1
    ufw allow 5000/tcp comment 'CyberShield Lab Web UI' >/dev/null 2>&1
    ufw --force enable >/dev/null 2>&1

    echo "[*] Menerapkan Kernel Hardening (sysctl), CIS Login Policy, Banner & Auditd..."
    cat << 'EOF' > /etc/sysctl.d/99-security-hardening.conf
net.ipv4.tcp_syncookies = 1
net.ipv4.ip_forward = 0
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv4.icmp_echo_ignore_broadcasts = 1
net.ipv4.conf.all.log_martians = 1
kernel.randomize_va_space = 2
kernel.kptr_restrict = 2
kernel.dmesg_restrict = 1
fs.suid_dumpable = 0
EOF
    sysctl --system >/dev/null 2>&1

    mkdir -p /etc/security/limits.d /etc/modprobe.d
    echo "* hard core 0" > /etc/security/limits.d/99-hardening.conf
    for proto in dccp sctp rds tipc; do
      echo "install $proto /bin/true"
    done > /etc/modprobe.d/hardening-net.conf

    sed -i 's/^UMASK.*/UMASK           027/' /etc/login.defs
    sed -i 's/^PASS_MAX_DAYS.*/PASS_MAX_DAYS   90/' /etc/login.defs
    sed -i 's/^PASS_MIN_DAYS.*/PASS_MIN_DAYS   1/' /etc/login.defs
    grep -q '^SHA_CRYPT_MIN_ROUNDS' /etc/login.defs || echo 'SHA_CRYPT_MIN_ROUNDS 5000' >> /etc/login.defs
    grep -q '^SHA_CRYPT_MAX_ROUNDS' /etc/login.defs || echo 'SHA_CRYPT_MAX_ROUNDS 5000' >> /etc/login.defs

    echo "Authorized access only. All activity is monitored and logged." > /etc/issue
    echo "Authorized access only. All activity is monitored and logged." > /etc/issue.net

    mkdir -p /etc/audit/rules.d
    cat << 'EOF' > /etc/audit/rules.d/hardening.rules
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/group -p wa -k identity
-w /etc/ssh/sshd_config -p wa -k sshd_config
-w /etc/ssh/sshd_config.d/00-cybershield.conf -p wa -k sshd_config
-w /var/log/auth.log -p wa -k authlog
EOF
    augenrules --load >/dev/null 2>&1 || true
    systemctl enable --now auditd >/dev/null 2>&1 || true
    systemctl restart auditd >/dev/null 2>&1 || true

    echo "=============================================================="
    echo " [3/4] Menjalankan Audit Keamanan Lynis (~20-40 detik)..."
    echo "=============================================================="
    mkdir -p /var/log/audit-results
    lynis audit system --quick --auditor "CyberShield-Lab" > /var/log/audit-results/lynis_latest.txt 2>&1 || true
    echo "[+] Audit Lynis selesai!"
    ;;

  3)
    ROLE_NAME="Laptop 3: Target Rentan (Unhardened)"
    echo "=============================================================="
    echo " [2/4] Menyiapkan Laptop 3: TARGET RENTAN (Baseline)..."
    echo "=============================================================="
    install_packages openssh-server lynis ufw rsyslog
    systemctl enable --now rsyslog >/dev/null 2>&1 || true
    systemctl stop fail2ban 2>/dev/null || true
    systemctl disable fail2ban 2>/dev/null || true
    ufw --force disable >/dev/null 2>&1 || true
    setup_test_user

    echo "[*] Mengatur OpenSSH dalam kondisi default/longgar (pembanding)..."
    mkdir -p /etc/ssh/sshd_config.d
    cat << 'EOF' > /etc/ssh/sshd_config.d/00-cybershield.conf
PermitRootLogin yes
PasswordAuthentication yes
KbdInteractiveAuthentication yes
MaxAuthTries 10
PermitEmptyPasswords no
EOF
    systemctl restart ssh 2>/dev/null || systemctl restart sshd

    echo "=============================================================="
    echo " [3/4] Menjalankan Audit Keamanan Lynis (~20-40 detik)..."
    echo "=============================================================="
    mkdir -p /var/log/audit-results
    lynis audit system --quick --auditor "CyberShield-Lab" > /var/log/audit-results/lynis_latest.txt 2>&1 || true
    echo "[+] Audit Lynis selesai!"
    ;;

  4)
    ROLE_NAME="Laptop 4: Monitor Log Pusat (SIEM)"
    echo "=============================================================="
    echo " [2/4] Menyiapkan Laptop 4: PUSAT MONITORING (SIEM)..."
    echo "=============================================================="
    if command -v ufw &>/dev/null && ufw status | grep -q "Status: active"; then
      ufw allow 5000/tcp comment 'CyberShield Lab Web UI' >/dev/null 2>&1 || true
    fi
    echo "=============================================================="
    echo " [3/4] SIEM Web Collector siap menarik data dari Laptop 1-3!"
    echo "=============================================================="
    ;;
esac

# Simpan konfigurasi role node
cat << EOF > "$APP_DIR/node_config.json"
{
  "role": $ROLE,
  "role_name": "$ROLE_NAME"
}
EOF
else
  ROLE_NAME="Laptop $ROLE"
  echo "[*] Melompati instalasi ulang, langsung menyalakan Dashboard Web..."
fi

echo "=============================================================="
echo " [4/4] Menyalakan Dashboard Web di Port 5000..."
echo "=============================================================="
echo ""
echo "  SUKSES! $ROLE_NAME SIAP DIGUNAKAN!"
echo ""
echo "  Buka Google Chrome / Edge di laptop Anda dan kunjungi:"
echo ""
echo "      http://$LOCAL_IP:5000"
echo ""
echo "  (Jangan tutup jendela terminal ini selama praktikum)"
echo "=============================================================="
echo ""

export CYBERSHIELD_ROLE="$ROLE"
cd "$APP_DIR"
exec python3 server.py
