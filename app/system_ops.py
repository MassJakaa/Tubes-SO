"""Core OS inspection, log parsing, network discovery, and attack/defense helpers."""

import ipaddress
import json
import os
import re
import socket
import subprocess
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NODE_CONFIG_PATH = os.path.join(BASE_DIR, "node_config.json")
PEERS_PATH = os.path.join(BASE_DIR, "peers.json")
WORDLIST_PATH = os.path.join(BASE_DIR, "wordlist.txt")

ROLE_META = {
    1: {
        "role": 1,
        "name": "Laptop 1: Penyerang (Red Team)",
        "short": "Penyerang",
        "color": "red",
        "description": "Menjalankan uji Ping, pemindaian port Nmap, dan serangan password Hydra SSH ke Laptop 2 & 3.",
    },
    2: {
        "role": 2,
        "name": "Laptop 2: Target Aman (Hardened)",
        "short": "Target Aman",
        "color": "emerald",
        "description": "Server yang diamankan dengan Firewall UFW, Fail2ban Auto-Ban, Auditd, Kernel Sysctl, dan SSH ketat.",
    },
    3: {
        "role": 3,
        "name": "Laptop 3: Target Rentan (Unhardened)",
        "short": "Target Rentan",
        "color": "amber",
        "description": "Server standar tanpa Firewall dan tanpa Fail2ban sebagai pembanding kerentanan sistem default.",
    },
    4: {
        "role": 4,
        "name": "Laptop 4: Monitor Log Pusat (SIEM)",
        "short": "Monitor SIEM",
        "color": "blue",
        "description": "Memantau status 4 laptop, membandingkan skor audit Lynis, dan menampilkan jejak serangan real-time.",
    },
}


def validate_ip(ip_str: str) -> str:
    """Validate and normalize an IPv4 address; raises ValueError if invalid."""
    addr = ipaddress.IPv4Address((ip_str or "").strip())
    return str(addr)


def get_local_ip() -> str:
    """Return the primary local LAN/Wi-Fi IPv4 address of this machine."""
    for probe in ("8.8.8.8", "192.168.1.1", "10.0.0.1"):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.settimeout(0.2)
            sock.connect((probe, 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            pass
        finally:
            sock.close()
    try:
        res = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=2)
        for token in res.stdout.split():
            if re.match(r"^\d+\.\d+\.\d+\.\d+$", token) and not token.startswith("127."):
                return token
    except Exception:
        pass
    return "127.0.0.1"


def get_node_role() -> int:
    """Load configured role (1-4) from env or node_config.json."""
    env_role = os.environ.get("CYBERSHIELD_ROLE", "").strip()
    if env_role.isdigit() and int(env_role) in ROLE_META:
        return int(env_role)
    if os.path.exists(NODE_CONFIG_PATH):
        try:
            with open(NODE_CONFIG_PATH, "r", encoding="utf-8") as f:
                role = int(json.load(f).get("role", 2))
                if role in ROLE_META:
                    return role
        except Exception:
            pass
    return 2


def load_peers() -> dict:
    """Load known peer IPs keyed by role string ('1'..'4')."""
    peers = {"1": "", "2": "", "3": "", "4": ""}
    if os.path.exists(PEERS_PATH):
        try:
            with open(PEERS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                for k in peers:
                    if k in data and isinstance(data[k], str):
                        peers[k] = data[k].strip()
        except Exception:
            pass
    my_role = str(get_node_role())
    my_ip = get_local_ip()
    if my_ip and my_ip != "127.0.0.1":
        peers[my_role] = my_ip
    return peers


def save_peers(peers: dict) -> dict:
    """Persist known peer IPs to peers.json."""
    clean = {"1": "", "2": "", "3": "", "4": ""}
    for k in clean:
        val = str(peers.get(k, "")).strip()
        if val:
            try:
                clean[k] = validate_ip(val)
            except ValueError:
                clean[k] = ""
    with open(PEERS_PATH, "w", encoding="utf-8") as f:
        json.dump(clean, f, indent=2)
    return clean


def parse_lynis_report(dat_text: str = "", summary_text: str = "") -> dict:
    """Parse real Lynis report output (.dat and/or CLI summary) into structured metrics."""
    score = None
    warnings = 0
    suggestions = 0
    sample_warnings = []

    if dat_text:
        m = re.search(r"^hardening_index=(\d+)", dat_text, re.MULTILINE)
        if m:
            score = int(m.group(1))
        warn_lines = re.findall(r"^warning\[\]=(.+)$", dat_text, re.MULTILINE)
        sugg_lines = re.findall(r"^suggestion\[\]=(.+)$", dat_text, re.MULTILINE)
        warnings = len(warn_lines)
        suggestions = len(sugg_lines)
        for line in warn_lines[:5]:
            parts = line.split("|")
            sample_warnings.append(parts[1] if len(parts) > 1 and parts[1] else parts[0])

    if summary_text:
        if score is None:
            m = re.search(r"Hardening index\s*:\s*\[?(\d+)\]?", summary_text)
            if m:
                score = int(m.group(1))
        if warnings == 0:
            m_w = re.search(r"Warnings\s*\((\d+)\)", summary_text)
            if m_w:
                warnings = int(m_w.group(1))
        if suggestions == 0:
            m_s = re.search(r"Suggestions\s*\((\d+)\)", summary_text)
            if m_s:
                suggestions = int(m_s.group(1))

    return {
        "has_data": score is not None,
        "score": score,
        "warnings": warnings,
        "suggestions": suggestions,
        "sample_warnings": sample_warnings,
    }


def read_local_lynis() -> dict:
    """Read local Lynis report files from /var/log if present."""
    dat_text = ""
    summary_text = ""
    for path in ("/var/log/lynis-report.dat",):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    dat_text = f.read()
            except OSError:
                pass
    for path in ("/var/log/audit-results/lynis_latest.txt", "/var/log/lynis.log"):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    summary_text += "\n" + f.read()
            except OSError:
                pass
    return parse_lynis_report(dat_text, summary_text)


def _extract_timestamp(line: str) -> str:
    """Extract and normalize syslog/fail2ban timestamp to YYYY-MM-DD HH:MM:SS for chronological sorting."""
    iso_m = re.match(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})", line)
    if iso_m:
        return iso_m.group(1).replace("T", " ")
    f2b_m = re.match(r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})", line)
    if f2b_m:
        return f2b_m.group(1)
    rfc_m = re.match(r"^([A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})", line)
    if rfc_m:
        raw_ts = " ".join(rfc_m.group(1).split())
        try:
            dt = datetime.strptime(f"{datetime.now().year} {raw_ts}", "%Y %b %d %H:%M:%S")
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            return raw_ts
    return line[:19].strip()


def parse_auth_log_lines(lines: list, node_label: str = "Node", banned_ips=None) -> list:
    """Parse auth.log and fail2ban.log lines into structured Indonesian security events."""
    banned_set = set(banned_ips or [])
    events = []
    relevant_tokens = (
        "Failed password",
        "Accepted password",
        "authentication failure",
        "Invalid user",
        "Ban ",
        "Unban ",
        "maximum authentication attempts exceeded",
    )

    for line in reversed(lines):
        if not any(tok in line for tok in relevant_tokens):
            continue
        ts = _extract_timestamp(line)

        if "[sshd]" in line and (" Ban " in line or " Unban " in line):
            m_ban = re.search(r"\b(Ban|Unban)\s+([\d\.]+)", line)
            if m_ban:
                act = m_ban.group(1)
                ip = m_ban.group(2)
                events.append({
                    "timestamp": ts,
                    "node": node_label,
                    "ip": ip,
                    "user": "korban",
                    "event": "IP Diblokir Otomatis (Fail2ban)" if act == "Ban" else "Blokir IP Dibuka",
                    "severity": "blocked" if act == "Ban" else "info",
                    "raw": line.strip(),
                })
                continue

        ip_m = re.search(r"rhost=([\d\.]+)", line) or re.search(r"from\s+([\d\.]+)", line)
        user_m = re.search(r"user=([^\s]+)", line) or re.search(r"for\s+(?:invalid user\s+)?([^\s]+)", line)
        ip = ip_m.group(1) if ip_m else "-"
        user = user_m.group(1) if user_m else "-"

        if "Accepted password" in line:
            if user not in ("korban", "root"):
                continue
            events.append({
                "timestamp": ts,
                "node": node_label,
                "ip": ip,
                "user": user,
                "event": "BERHASIL LOGIN (Password Tembus!)",
                "severity": "critical",
                "raw": line.strip(),
            })
        elif "maximum authentication attempts exceeded" in line:
            events.append({
                "timestamp": ts,
                "node": node_label,
                "ip": ip,
                "user": user,
                "event": "Batas Gagal Login Tercapai",
                "severity": "blocked" if ip in banned_set else "warning",
                "raw": line.strip(),
            })
        else:
            events.append({
                "timestamp": ts,
                "node": node_label,
                "ip": ip,
                "user": user,
                "event": "Percobaan Login SSH Gagal",
                "severity": "blocked" if ip in banned_set else "warning",
                "raw": line.strip(),
            })

    return events


def read_local_security_events(node_label: str, banned_ips=None, limit: int = 20) -> list:
    """Read tail of /var/log/auth.log and /var/log/fail2ban.log into recent event list."""
    lines = []
    for path in ("/var/log/auth.log", "/var/log/fail2ban.log"):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    lines.extend(f.readlines()[-120:])
            except OSError:
                pass
    events = parse_auth_log_lines(lines, node_label=node_label, banned_ips=banned_ips)
    events.sort(key=lambda item: item["timestamp"], reverse=True)
    return events[:limit]


def get_ufw_status() -> dict:
    """Return real UFW active flag, allowed rules, and raw status text."""
    try:
        res = subprocess.run(["ufw", "status"], capture_output=True, text=True, timeout=3)
        out = res.stdout.strip()
        active = "Status: active" in out
        rules = [ln.strip() for ln in out.splitlines() if "ALLOW" in ln or "LIMIT" in ln]
        return {"active": active, "rules": rules, "raw": out or res.stderr.strip()}
    except Exception as exc:
        return {"active": False, "rules": [], "raw": f"UFW tidak tersedia ({exc})"}


def get_fail2ban_status() -> dict:
    """Return real Fail2ban sshd jail statistics."""
    data = {
        "active": False,
        "currently_failed": 0,
        "total_failed": 0,
        "currently_banned": 0,
        "total_banned": 0,
        "banned_ips": [],
        "raw": "",
    }
    try:
        res = subprocess.run(["fail2ban-client", "status", "sshd"], capture_output=True, text=True, timeout=3)
        out = res.stdout.strip()
        data["raw"] = out
        if res.returncode == 0 and "Status for the jail: sshd" in out:
            data["active"] = True
            for line in out.splitlines():
                if "Currently failed:" in line:
                    data["currently_failed"] = int(line.split(":")[-1].strip() or 0)
                elif "Total failed:" in line:
                    data["total_failed"] = int(line.split(":")[-1].strip() or 0)
                elif "Currently banned:" in line:
                    data["currently_banned"] = int(line.split(":")[-1].strip() or 0)
                elif "Total banned:" in line:
                    data["total_banned"] = int(line.split(":")[-1].strip() or 0)
                elif "Banned IP list:" in line:
                    raw_ips = line.split("Banned IP list:")[-1].strip()
                    data["banned_ips"] = raw_ips.split() if raw_ips else []
    except Exception as exc:
        data["raw"] = f"Fail2ban tidak aktif ({exc})"
    return data


def get_kernel_sysctl_status() -> list:
    """Inspect real Linux kernel security parameters from /proc/sys."""
    checks = [
        ("SYN Flood Protection (tcp_syncookies)", "/proc/sys/net/ipv4/tcp_syncookies", "1"),
        ("IP Forwarding Nonaktif (ip_forward)", "/proc/sys/net/ipv4/ip_forward", "0"),
        ("Tolak ICMP Redirect (accept_redirects)", "/proc/sys/net/ipv4/conf/all/accept_redirects", "0"),
        ("Memory ASLR (randomize_va_space)", "/proc/sys/kernel/randomize_va_space", "2"),
    ]
    results = []
    for label, path, expected in checks:
        actual = "-"
        ok = False
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    actual = f.read().strip()
                    ok = actual == expected
            except OSError:
                pass
        results.append({"label": label, "value": actual, "expected": expected, "ok": ok})
    return results


def get_ssh_status() -> dict:
    """Inspect active SSH daemon settings via sshd -T or config drop-in."""
    info = {"running": False, "permit_root": "unknown", "max_auth_tries": "unknown"}
    try:
        svc = subprocess.run(["systemctl", "is-active", "ssh"], capture_output=True, text=True, timeout=2)
        if svc.stdout.strip() != "active":
            svc = subprocess.run(["systemctl", "is-active", "sshd"], capture_output=True, text=True, timeout=2)
        info["running"] = svc.stdout.strip() == "active"
        cfg = subprocess.run(["sshd", "-T"], capture_output=True, text=True, timeout=3)
        if cfg.returncode == 0:
            for line in cfg.stdout.splitlines():
                if line.startswith("permitrootlogin "):
                    info["permit_root"] = line.split()[1]
                elif line.startswith("maxauthtries "):
                    info["max_auth_tries"] = line.split()[1]
    except Exception:
        pass
    return info


def fetch_peer_info(ip: str, timeout: float = 1.2) -> dict:
    """Query another CyberShield node's /api/info endpoint over HTTP."""
    clean_ip = validate_ip(ip)
    url = f"http://{clean_ip}:5000/api/info"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def ping_host(ip: str, count: int = 2) -> dict:
    """Run a real ICMP ping check and parse latency in milliseconds."""
    clean_ip = validate_ip(ip)
    is_win = os.name == "nt"
    cmd = ["ping", "-n", str(count), "-w", "1000", clean_ip] if is_win else ["ping", "-c", str(count), "-W", "1", clean_ip]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        out = res.stdout.strip()
        avg_ms = None
        if not is_win:
            m = re.search(r"=\s*[\d\.]+/([\d\.]+)/", out)
            if m:
                avg_ms = float(m.group(1))
        else:
            m = re.search(r"Average\s*=\s*(\d+)ms", out)
            if m:
                avg_ms = float(m.group(1))
        return {
            "reachable": res.returncode == 0,
            "avg_ms": avg_ms,
            "output": out or res.stderr.strip(),
        }
    except Exception as exc:
        return {"reachable": False, "avg_ms": None, "output": str(exc)}


def discover_subnet_nodes(local_ip: str = None, port: int = 5000) -> list:
    """Scan local /24 subnet concurrently on port 5000 to auto-discover CyberShield laptops."""
    ip = local_ip or get_local_ip()
    parts = ip.split(".")
    if len(parts) != 4 or ip.startswith("127."):
        return []
    prefix = ".".join(parts[:3])
    candidates = [f"{prefix}.{i}" for i in range(1, 255)]

    def probe(target_ip: str):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.35)
        try:
            if sock.connect_ex((target_ip, port)) == 0:
                info = fetch_peer_info(target_ip, timeout=1.0)
                return {
                    "ip": target_ip,
                    "role": info.get("role"),
                    "role_name": info.get("role_name", f"Node {info.get('role')}"),
                    "hostname": info.get("hostname", target_ip),
                }
        except Exception:
            pass
        finally:
            sock.close()
        return None

    found = []
    with ThreadPoolExecutor(max_workers=64) as pool:
        futures = [pool.submit(probe, candidate) for candidate in candidates]
        for fut in as_completed(futures):
            res = fut.result()
            if res and res.get("role") in ROLE_META:
                found.append(res)

    found.sort(key=lambda x: int(x["role"]))
    return found


def build_nmap_summary(nmap_output: str) -> dict:
    """Extract open and filtered port counts from real nmap text output."""
    open_ports = []
    for line in nmap_output.splitlines():
        if re.match(r"^\d+/(tcp|udp)\s+open", line.strip()):
            open_ports.append(line.strip())
    filtered_m = re.search(r"Not shown:\s*(\d+)\s+(filtered|closed)", nmap_output)
    hidden_count = int(filtered_m.group(1)) if filtered_m else 0
    hidden_state = filtered_m.group(2) if filtered_m else "none"
    return {
        "open_ports": open_ports,
        "hidden_count": hidden_count,
        "hidden_state": hidden_state,
    }
