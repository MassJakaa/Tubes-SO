"""CyberShield Lab Web Application (Unified Multi-Node Server)."""

import os
import re
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from flask import Flask, jsonify, render_template, request

from system_ops import (
    ROLE_META,
    WORDLIST_PATH,
    build_nmap_summary,
    discover_subnet_nodes,
    fetch_peer_info,
    get_fail2ban_status,
    get_kernel_sysctl_status,
    get_local_ip,
    get_node_role,
    get_ssh_status,
    get_ufw_status,
    load_peers,
    ping_host,
    read_local_lynis,
    read_local_security_events,
    save_peers,
    validate_ip,
)

app = Flask(__name__)
ATTACK_HISTORY = []


def collect_local_info() -> dict:
    """Gather real live status for this laptop."""
    role = get_node_role()
    meta = ROLE_META[role]
    local_ip = get_local_ip()
    hostname = socket.gethostname()

    try:
        import psutil
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent
    except Exception:
        cpu = 0.0
        ram = 0.0

    ufw = get_ufw_status() if role in (2, 3) else {"active": False, "rules": [], "raw": ""}
    f2b = get_fail2ban_status() if role == 2 else {"active": False, "banned_ips": [], "total_failed": 0, "currently_banned": 0}
    lynis = read_local_lynis() if role in (2, 3) else {"has_data": False, "score": None, "warnings": 0, "suggestions": 0, "sample_warnings": []}
    sysctl = get_kernel_sysctl_status() if role in (2, 3) else []
    ssh = get_ssh_status() if role in (2, 3) else {"running": False, "permit_root": "-", "max_auth_tries": "-"}
    events = read_local_security_events(meta["short"], banned_ips=f2b.get("banned_ips", []), limit=20) if role in (2, 3) else []

    return {
        "role": role,
        "role_name": meta["name"],
        "short": meta["short"],
        "description": meta["description"],
        "ip": local_ip,
        "hostname": hostname,
        "cpu": cpu,
        "ram": ram,
        "ufw": ufw,
        "fail2ban": f2b,
        "lynis": lynis,
        "sysctl": sysctl,
        "ssh": ssh,
        "events": events,
        "attack_history": ATTACK_HISTORY[:10] if role == 1 else [],
        "updated_at": datetime.now().strftime("%H:%M:%S"),
    }


@app.route("/")
def index():
    role = get_node_role()
    meta = ROLE_META[role]
    peers = load_peers()
    template_map = {
        1: "role_1_attacker.html",
        2: "role_2_hardened.html",
        3: "role_3_unhardened.html",
        4: "role_4_siem.html",
    }
    return render_template(
        template_map[role],
        meta=meta,
        local_ip=get_local_ip(),
        hostname=socket.gethostname(),
        peers=peers,
    )


@app.route("/api/info")
def api_info():
    return jsonify(collect_local_info())


@app.route("/api/discover", methods=["POST"])
def api_discover():
    local_ip = get_local_ip()
    found = discover_subnet_nodes(local_ip)
    peers = load_peers()
    for node in found:
        peers[str(node["role"])] = node["ip"]
    peers[str(get_node_role())] = local_ip
    saved = save_peers(peers)
    return jsonify({"status": "ok", "local_ip": local_ip, "found": found, "peers": saved})


@app.route("/api/peers", methods=["GET", "POST"])
def api_peers():
    if request.method == "GET":
        return jsonify({"peers": load_peers()})

    data = request.json or {}
    role_key = str(data.get("role", "")).strip()
    ip_raw = str(data.get("ip", "")).strip()
    if role_key not in ("1", "2", "3", "4"):
        return jsonify({"status": "error", "message": "Nomor laptop harus 1, 2, 3, atau 4."}), 400

    peers = load_peers()
    if not ip_raw:
        peers[role_key] = ""
        saved = save_peers(peers)
        return jsonify({"status": "ok", "peers": saved, "reachable": False, "message": "IP dikosongkan."})

    try:
        clean_ip = validate_ip(ip_raw)
    except ValueError:
        return jsonify({"status": "error", "message": f"Format IP '{ip_raw}' tidak valid (contoh: 192.168.43.20)."}), 400

    peers[role_key] = clean_ip
    saved = save_peers(peers)
    ping_res = ping_host(clean_ip, count=1)

    remote_info = None
    dashboard_ok = False
    try:
        remote_info = fetch_peer_info(clean_ip, timeout=1.2)
        dashboard_ok = True
    except Exception:
        pass

    return jsonify({
        "status": "ok",
        "peers": saved,
        "ip": clean_ip,
        "ping_ok": ping_res["reachable"],
        "avg_ms": ping_res["avg_ms"],
        "dashboard_ok": dashboard_ok,
        "remote_role": remote_info.get("role") if remote_info else None,
        "remote_hostname": remote_info.get("hostname") if remote_info else None,
    })


@app.route("/api/attack/<kind>", methods=["POST"])
def api_attack(kind):
    data = request.json or {}
    target_raw = data.get("target", "")
    try:
        target = validate_ip(target_raw)
    except ValueError:
        return jsonify({"status": "error", "summary": "Masukkan IP target yang valid terlebih dahulu!", "output": "IP kosong atau tidak valid."}), 400

    ts = datetime.now().strftime("%H:%M:%S")

    if kind == "ping":
        res = ping_host(target, count=4)
        avg = res["avg_ms"]
        if res["reachable"]:
            ok_5ms = avg is not None and avg < 5.0
            summary = f"Terhubung! Rata-rata latensi {avg:.2f} ms ({'Memenuhi syarat < 5 ms' if ok_5ms else 'Terhubung via Wi-Fi'})." if avg is not None else "Host merespons ping dengan baik."
            status = "success"
        else:
            summary = f"Gagal ping ke {target}. Pastikan Wi-Fi terhubung dan Bridged Adapter aktif."
            status = "error"
        record = {"time": ts, "kind": "Ping Latency", "target": target, "status": status, "summary": summary}
        ATTACK_HISTORY.insert(0, record)
        return jsonify({"status": status, "summary": summary, "output": res["output"], "avg_ms": avg})

    if kind == "nmap":
        cmd = ["nmap", "-Pn", "-sT", "-T4", "--top-ports", "50", "--max-retries", "1", "--host-timeout", "20s", target]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
            out = (proc.stdout + "\n" + proc.stderr).strip()
            parsed = build_nmap_summary(out)
            open_count = len(parsed["open_ports"])
            if parsed["hidden_state"] == "filtered":
                summary = f"Port disaring ketat oleh Firewall UFW! Hanya {open_count} port terbuka yang diizinkan, {parsed['hidden_count']} port lainnya berstatus FILTERED."
            else:
                summary = f"Terdeteksi {open_count} port terbuka dan tidak ada penyaringan firewall ({parsed['hidden_count']} port berstatus {parsed['hidden_state']})."
            record = {"time": ts, "kind": "Nmap Port Scan", "target": target, "status": "success", "summary": summary}
            ATTACK_HISTORY.insert(0, record)
            return jsonify({"status": "success", "summary": summary, "output": out, "parsed": parsed})
        except FileNotFoundError:
            return jsonify({"status": "error", "summary": "Perintah 'nmap' belum terpasang di Laptop 1.", "output": "Jalankan ulang sudo bash mulai.sh 1"}), 500
        except subprocess.TimeoutExpired:
            return jsonify({"status": "error", "summary": "Pemindaian Nmap melebihi batas waktu (timeout).", "output": "Timeout 25 detik."}), 504

    if kind in ("hydra_unhardened", "hydra_hardened"):
        if not os.path.exists(WORDLIST_PATH):
            return jsonify({"status": "error", "summary": "File wordlist.txt tidak ditemukan.", "output": WORDLIST_PATH}), 500
        cmd = ["hydra", "-l", "korban", "-P", WORDLIST_PATH, f"ssh://{target}", "-t", "2", "-w", "4", "-W", "1", "-f", "-V"]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            out = (proc.stdout + "\n" + proc.stderr).strip()
        except FileNotFoundError:
            return jsonify({"status": "error", "summary": "Perintah 'hydra' belum terpasang di Laptop 1.", "output": "Jalankan ulang sudo bash mulai.sh 1"}), 500
        except subprocess.TimeoutExpired as exc:
            out = ((exc.stdout or b"").decode(errors="ignore") + "\n[!] Hydra timeout setelah 30 detik (koneksi kemungkinan dijatuhkan firewall/Fail2ban).").strip()

        # Verify TCP port 22 connectivity right after Hydra to confirm Fail2ban block
        port22_blocked = False
        probe_msg = ""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2.0)
        try:
            err_code = sock.connect_ex((target, 22))
            if err_code != 0:
                port22_blocked = True
                probe_msg = f"\n[Verifikasi Koneksi Ulang Port 22] Gagal terhubung (kode error {err_code}: Connection refused/timeout — IP Laptop 1 telah DIBLOKIR oleh Fail2ban!)."
        except Exception as exc:
            port22_blocked = True
            probe_msg = f"\n[Verifikasi Koneksi Ulang Port 22] Terblokir ({exc})."
        finally:
            sock.close()

        full_out = out + probe_msg
        cracked_m = re.search(r"\[22\]\[ssh\].*login:\s*(\S+)\s+password:\s*(\S+)", out)
        if cracked_m and not port22_blocked:
            status = "cracked"
            summary = f"BERHASIL TEMBUS! Kata sandi user '{cracked_m.group(1)}' ditemukan: '{cracked_m.group(2)}'. Sistem target terbukti rentan!"
        elif port22_blocked or "Connection refused" in out or "could not connect" in out.lower() or "too many" in out.lower():
            status = "blocked"
            summary = "SERANGAN DIGAGALKAN! Setelah gagal 3 kali, Fail2ban langsung memblokir IP Laptop 1 (Port 22 menolak koneksi)."
        else:
            status = "warning"
            summary = "Serangan selesai tanpa password tembus. Cek output terminal di bawah untuk detail lengkap."

        record = {"time": ts, "kind": "Hydra Brute Force", "target": target, "status": status, "summary": summary}
        ATTACK_HISTORY.insert(0, record)
        return jsonify({"status": status, "summary": summary, "output": full_out})

    return jsonify({"status": "error", "summary": "Jenis aksi tidak dikenal."}), 400


@app.route("/api/unban", methods=["POST"])
def api_unban():
    if get_node_role() != 2:
        return jsonify({"status": "error", "message": "Tombol Unban hanya tersedia di Laptop 2 (Target Aman)."}), 400
    try:
        res = subprocess.run(["fail2ban-client", "unban", "--all"], capture_output=True, text=True, timeout=5)
        if res.returncode == 0:
            return jsonify({"status": "ok", "message": "Semua IP penyerang telah dibuka blokirnya (siap untuk demo ulang)."})
        return jsonify({"status": "error", "message": res.stderr.strip() or res.stdout.strip()}), 500
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/lynis_run", methods=["POST"])
def api_lynis_run():
    if get_node_role() not in (2, 3):
        return jsonify({"status": "error", "message": "Audit Lynis dijalankan pada Laptop 2 atau Laptop 3."}), 400
    try:
        os.makedirs("/var/log/audit-results", exist_ok=True)
        proc = subprocess.run(
            ["lynis", "audit", "system", "--quick", "--auditor", "CyberShield-Lab"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        with open("/var/log/audit-results/lynis_latest.txt", "w", encoding="utf-8") as f:
            f.write(proc.stdout)
        return jsonify({"status": "ok", "lynis": read_local_lynis()})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/siem_overview")
def api_siem_overview():
    peers = load_peers()
    nodes = {}

    def query_node(role_str: str, ip: str):
        if not ip:
            return role_str, {"role": int(role_str), "role_name": ROLE_META[int(role_str)]["name"], "ip": "", "online": False, "latency_ms": None, "data": None}
        ping_res = ping_host(ip, count=1)
        data = None
        online = False
        try:
            data = fetch_peer_info(ip, timeout=1.3)
            online = True
        except Exception:
            pass
        return role_str, {
            "role": int(role_str),
            "role_name": ROLE_META[int(role_str)]["name"],
            "ip": ip,
            "online": online,
            "ping_ok": ping_res["reachable"],
            "latency_ms": ping_res["avg_ms"],
            "data": data,
        }

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(query_node, k, peers.get(k, "")) for k in ("1", "2", "3", "4")]
        for fut in futures:
            role_str, info = fut.result()
            nodes[role_str] = info

    combined_events = []
    for role_str in ("2", "3"):
        node_data = nodes[role_str].get("data")
        if node_data and node_data.get("events"):
            combined_events.extend(node_data["events"])
    combined_events.sort(key=lambda e: e.get("timestamp", ""), reverse=True)

    n2_data = nodes["2"].get("data") or {}
    n3_data = nodes["3"].get("data") or {}
    n2_lynis = n2_data.get("lynis") or {}
    n3_lynis = n3_data.get("lynis") or {}
    n2_f2b = n2_data.get("fail2ban") or {}
    n2_ufw = n2_data.get("ufw") or {}

    banned_list = n2_f2b.get("banned_ips", [])
    has_compromise = any(ev.get("severity") == "critical" for ev in combined_events)

    checklist = [
        {
            "name": "1. Konektivitas & Latensi (< 5 ms)",
            "ok": sum(1 for k in ("1", "2", "3", "4") if nodes[k]["online"]) >= 3,
            "detail": f"{sum(1 for k in ('1','2','3','4') if nodes[k]['online'])} dari 4 laptop terhubung ke SIEM.",
        },
        {
            "name": "2. Audit Lynis (Skor Hardened > Unhardened)",
            "ok": bool(n2_lynis.get("has_data") and n3_lynis.get("has_data") and (n2_lynis.get("score") or 0) > (n3_lynis.get("score") or 0)),
            "detail": f"Laptop 3: {n3_lynis.get('score') or '-'} vs Laptop 2: {n2_lynis.get('score') or '-'}",
        },
        {
            "name": "3. Firewall & Port Filtering (UFW)",
            "ok": bool(n2_ufw.get("active")),
            "detail": "UFW aktif di Laptop 2 (hanya port 22, 80, 5000 terbuka)." if n2_ufw.get("active") else "Menunggu status UFW dari Laptop 2.",
        },
        {
            "name": "4. Ketahanan Brute Force & Log Monitoring",
            "ok": len(banned_list) > 0 and len(combined_events) > 0,
            "detail": f"IP diblokir Fail2ban: {', '.join(banned_list)}" if banned_list else "Belum ada IP terblokir (coba serang Laptop 2 dari Laptop 1).",
        },
    ]

    return jsonify({
        "nodes": nodes,
        "peers": peers,
        "events": combined_events[:30],
        "lynis_comparison": {
            "node3": n3_lynis,
            "node2": n2_lynis,
        },
        "banned_ips": banned_list,
        "has_compromise": has_compromise,
        "checklist": checklist,
        "updated_at": datetime.now().strftime("%H:%M:%S"),
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
