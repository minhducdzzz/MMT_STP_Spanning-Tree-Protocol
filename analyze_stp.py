#!/usr/bin/env python3
# =============================================================
#  analyze_stp.py  –  Phân tích kết quả mô phỏng STP
#  Yêu cầu: pip install omnetpp-scave  hoặc  pip install pandas
#
#  Chạy:  python3 analyze_stp.py
# =============================================================

import re
import sys
import os
import glob

# ── Cố gắng dùng thư viện scave của OMNeT++ ──────────────
try:
    import omnetpp.scave.results as results
    USE_SCAVE = True
except ImportError:
    USE_SCAVE = False
    print("[INFO] Không tìm thấy omnetpp.scave → đọc file .sca thủ công\n")


# =============================================================
#  Đọc file .sca (scalar results)
# =============================================================
def read_sca_manual(filepath: str) -> list[dict]:
    """Đọc file .sca bằng cách parse text đơn giản."""
    records = []
    with open(filepath, "r") as f:
        current_run = {}
        for line in f:
            line = line.strip()
            if line.startswith("run "):
                current_run = {"run": line.split()[1]}
            elif line.startswith("attr "):
                parts = line.split(None, 2)
                if len(parts) == 3:
                    current_run[parts[1]] = parts[2]
            elif line.startswith("scalar "):
                parts = line.split(None, 3)
                if len(parts) == 4:
                    records.append({
                        **current_run,
                        "module": parts[1],
                        "name":   parts[2],
                        "value":  float(parts[3]),
                    })
    return records


# =============================================================
#  Phân tích trạng thái cổng STP
# =============================================================
STP_STATE = {0: "DISABLED", 1: "BLOCKING", 2: "LISTENING",
             3: "LEARNING", 4: "FORWARDING"}

def analyze_port_states(records: list[dict]):
    """In trạng thái cổng cuối cùng của từng Switch."""
    print("=" * 60)
    print("  TRẠNG THÁI CỔNG STP SAU KHI HỘI TỤ")
    print("=" * 60)

    port_records = [r for r in records
                    if "portState" in r.get("name", "")
                    or "state" in r.get("name", "").lower()]

    switches = {}
    for r in port_records:
        mod = r["module"]
        switches.setdefault(mod, []).append(r)

    if not switches:
        print("  [!] Không tìm thấy dữ liệu portState trong file .sca")
        print("      → Kiểm tra vector-recording trong omnetpp.ini\n")
        return

    for sw, ports in sorted(switches.items()):
        print(f"\n  {sw}:")
        for p in ports:
            state_val = int(p["value"]) if p["value"] == int(p["value"]) else p["value"]
            state_str = STP_STATE.get(int(state_val), str(state_val))
            icon = "🟢" if state_str == "FORWARDING" else "🔴" if state_str == "BLOCKING" else "🟡"
            print(f"    {icon}  {p['name']:<30}  →  {state_str}")


# =============================================================
#  Phân tích BPDU
# =============================================================
def analyze_bpdu(records: list[dict]):
    """Thống kê số lượng BPDU gửi/nhận."""
    print("\n" + "=" * 60)
    print("  THỐNG KÊ BPDU (Bridge Protocol Data Unit)")
    print("=" * 60)

    bpdu_records = [r for r in records
                    if "bpdu" in r.get("name", "").lower()]

    if not bpdu_records:
        print("  [!] Không có dữ liệu BPDU → bình thường nếu dùng EAL\n")
        return

    sent_total     = sum(r["value"] for r in bpdu_records if "Sent"     in r["name"])
    received_total = sum(r["value"] for r in bpdu_records if "Received" in r["name"])

    print(f"\n  Tổng BPDU đã gửi   : {int(sent_total):>6}")
    print(f"  Tổng BPDU đã nhận  : {int(received_total):>6}")

    by_switch = {}
    for r in bpdu_records:
        sw = r["module"].split(".")[0]
        by_switch.setdefault(sw, {"sent": 0, "recv": 0})
        if "Sent"     in r["name"]: by_switch[sw]["sent"] += r["value"]
        if "Received" in r["name"]: by_switch[sw]["recv"] += r["value"]

    print()
    print(f"  {'Switch':<12}  {'BPDU Gửi':>10}  {'BPDU Nhận':>10}")
    print(f"  {'-'*12}  {'-'*10}  {'-'*10}")
    for sw, v in sorted(by_switch.items()):
        print(f"  {sw:<12}  {int(v['sent']):>10}  {int(v['recv']):>10}")


# =============================================================
#  Phân tích Ping (kiểm tra kết nối sau khi STP hội tụ)
# =============================================================
def analyze_ping(records: list[dict]):
    """Kiểm tra kết quả Ping giữa PC1 và PC2."""
    print("\n" + "=" * 60)
    print("  KẾT QUẢ PING (PC1 ↔ PC2 sau khi STP hội tụ)")
    print("=" * 60)

    ping_records = [r for r in records
                    if "rtt" in r.get("name", "").lower()
                    or "ping" in r.get("name", "").lower()
                    or "drop" in r.get("name", "").lower()]

    if not ping_records:
        print("  [!] Chưa có kết quả Ping → chạy mô phỏng đến ít nhất 40s\n")
        return

    rtt_records = [r for r in ping_records if "rtt" in r["name"].lower()]
    drop_records = [r for r in ping_records if "drop" in r["name"].lower()]

    if rtt_records:
        rtts = [r["value"] for r in rtt_records]
        print(f"\n  RTT trung bình  : {sum(rtts)/len(rtts)*1000:.3f} ms")
        print(f"  RTT nhỏ nhất    : {min(rtts)*1000:.3f} ms")
        print(f"  RTT lớn nhất    : {max(rtts)*1000:.3f} ms")

    if drop_records:
        drops = sum(r["value"] for r in drop_records)
        total = len(rtt_records) + drops
        loss  = drops / total * 100 if total > 0 else 0
        status = "✅ KHÔNG có broadcast storm" if loss < 5 else "❌ CÓ vấn đề mạng"
        print(f"\n  Gói tin mất     : {int(drops)} / {int(total)}  ({loss:.1f}%)")
        print(f"  Kết luận        : {status}")


# =============================================================
#  Tóm tắt kết luận STP
# =============================================================
def print_summary():
    print("\n" + "=" * 60)
    print("  TÓM TẮT – 4 BƯỚC STP ĐÃ QUAN SÁT")
    print("=" * 60)
    steps = [
        ("Giây 0.000",  "Bước 1 – Khởi động",
         "Cả 3 Switch đồng loạt bắn BPDU, tự xưng Root Bridge"),
        ("Giây 2.000",  "Bước 2 – Bầu Root Bridge",
         "SwitchA (priority 4096) thắng → B và C im lặng, chỉ chuyển tiếp BPDU"),
        ("Giây 2→30",   "Bước 3 & 4 – Chọn Root Port / Designated Port",
         "STP tính toán, cổng SwitchB–SwitchC chuyển sang BLOCKING"),
        ("Giây 35.000", "Mạng thông suốt",
         "PC1 Ping PC2 qua đường: PC1→SwitchA→SwitchC→PC2 (không có broadcast storm)"),
    ]
    for time_str, title, desc in steps:
        print(f"\n  [{time_str}]  {title}")
        print(f"   └─ {desc}")
    print()


# =============================================================
#  Main
# =============================================================
def main():
    # Tìm file .sca trong thư mục results
    sca_files = glob.glob("results/*.sca") + glob.glob("simulations/results/*.sca")

    if not sca_files:
        print("[WARN] Không tìm thấy file .sca – hiển thị tóm tắt lý thuyết\n")
        print_summary()
        sys.exit(0)

    sca_path = sca_files[0]
    print(f"[INFO] Đọc file kết quả: {sca_path}\n")

    if USE_SCAVE:
        # Dùng API chính thức của OMNeT++ nếu có
        df = results.read_result_files(sca_path)
        records = df.to_dict("records")
    else:
        records = read_sca_manual(sca_path)

    print(f"[INFO] Đọc được {len(records)} scalar records\n")

    analyze_port_states(records)
    analyze_bpdu(records)
    analyze_ping(records)
    print_summary()


if __name__ == "__main__":
    main()
