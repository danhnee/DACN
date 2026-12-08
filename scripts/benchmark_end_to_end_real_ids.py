#!/usr/bin/env python3
"""
benchmark_end_to_end_real_ids.py
================================
Yêu cầu 3 của GVHD: Đo thời gian trích xuất đặc trưng (t_extract), thời gian suy luận (t_pred)
và tổng độ trễ xử lý End-to-End của hệ thống IDS (t_total = t_extract + t_pred) trên dữ liệu
thô THẬT (.pcap + .json cảm biến đồng bộ thời gian) từ thư mục data/raw_files/ của DataSense IIoT 2025.

Thực thi trong môi trường giới hạn tài nguyên thật Linux Cgroups v2 + CPU Affinity:
  - E1: taskset -c 0   systemd-run --user --scope -p MemoryMax=512M -p MemorySwapMax=0
  - E2: taskset -c 0,1 systemd-run --user --scope -p MemoryMax=1G   -p MemorySwapMax=0

So sánh 4 cấu hình mô hình (LightGBM 150 cây cố định, Seed 42):
  1. Full (k = 71)                   — trích xuất toàn bộ 64 đặc trưng mạng + 7 đặc trưng log JSON
  2. NSGA2_Delta (k = 17, δ = 0.01)  — cấu hình chính, chỉ bật nhánh giải mã & tính toán cho đúng 17 cột
  3. NSGA2_Knee  (k = 13)            — phương án đối chứng, chỉ bật đúng 13 cột
  4. LGBM_Imp    (k = 17)            — Baseline đối chứng cùng mức k = 17

Đầu ra:
  - results/v4_end_to_end_ids/end_to_end_real_pcap_summary.csv
  - results/v4_end_to_end_ids/end_to_end_real_pcap_per_window.csv
  - results/v4_end_to_end_ids/fig_end_to_end_t_total.png

Cách chạy:
  /home/danh/venv-dacn/bin/python scripts/benchmark_end_to_end_real_ids.py
Thời gian chạy ước tính: ~5-8 phút trên CPU Core i3.
"""

import argparse
import datetime
import json
import math
import os
import pickle
import resource
import struct
import subprocess
import sys
import tempfile
import time
import numpy as np

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw_files")
RESULTS_DIR = os.path.join(ROOT_DIR, "results")
OUT_DIR = os.path.join(RESULTS_DIR, "v4_end_to_end_ids")

# 5 kịch bản thực tế từ data/raw_files/ phủ đủ từ tải thấp -> trung bình -> tải lũ DoS
SCENARIOS = [
    {
        "name": "benign",
        "label": "Benign (Nền + JSON lớn)",
        "pcap": os.path.join(RAW_DIR, "benign", "benign_whole-network3.pcap"),
        "json": os.path.join(RAW_DIR, "benign", "benign_whole-network3.json"),
        "max_windows": 10,
        "skip_windows": 1,
    },
    {
        "name": "web",
        "label": "Web Command-Injection",
        "pcap": os.path.join(RAW_DIR, "web", "attack_web_command-injection_edge1.pcap"),
        "json": os.path.join(RAW_DIR, "web", "attack_web_command-injection_edge1.json"),
        "max_windows": 10,
        "skip_windows": 1,
    },
    {
        "name": "bruteforce",
        "label": "Bruteforce SSH",
        "pcap": os.path.join(RAW_DIR, "bruteforce", "attack_bruteforce_dictionary-ssh_ap.pcap"),
        "json": os.path.join(RAW_DIR, "bruteforce", "attack_bruteforce_dictionary-ssh_ap.json"),
        "max_windows": 10,
        "skip_windows": 1,
    },
    {
        "name": "recon",
        "label": "Recon ARP/Host-Scan",
        "pcap": os.path.join(RAW_DIR, "recon", "attack_recon_host-disc-arp-ping_ap.pcap"),
        "json": os.path.join(RAW_DIR, "recon", "attack_recon_host-disc-arp-ping_ap.json"),
        "max_windows": 6,
        "skip_windows": 0,
    },
    {
        "name": "dos",
        "label": "DoS ACK-Frag Flood",
        "pcap": os.path.join(RAW_DIR, "dos", "attack_dos_ack-frag-flood-port-80_ap.pcap"),
        "json": os.path.join(RAW_DIR, "dos", "attack_dos_ack-frag-flood-port-80_ap.json"),
        "max_windows": 4,
        "skip_windows": 1,
    },
]


# =============================================================================
# 1. BỘ ĐỌC CỬA SỔ 10 GIÂY THẬT TỪ PCAP / PCAPNG + JSON CẢM BIẾN
# =============================================================================
def iter_pcap_packets(pcap_path):
    """Đọc tuần tự (timestamp_sec, orig_len, raw_frame_bytes) từ cả libpcap và PCAPNG."""
    with open(pcap_path, "rb") as f:
        magic = f.read(4)
        f.seek(0)
        if magic in (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4"):
            endian = "<" if magic == b"\xd4\xc3\xb2\xa1" else ">"
            f.read(24)
            pkt_hdr = struct.Struct(endian + "IIII")
            while True:
                b = f.read(16)
                if len(b) < 16:
                    break
                ts_sec, ts_usec, incl_len, orig_len = pkt_hdr.unpack(b)
                raw = f.read(incl_len)
                if len(raw) < incl_len:
                    break
                # Chỉ giữ tối đa 96 byte đầu mỗi gói (đủ Ethernet + IPv4 + TCP + TCP Options)
                yield (ts_sec + ts_usec * 1e-6, orig_len, raw[:96])
        elif magic == b"\x0a\x0d\x0d\x0a":
            ts_resols = {}
            iface_idx = 0
            while True:
                bh = f.read(8)
                if len(bh) < 8:
                    break
                btype, blen = struct.unpack("<II", bh)
                if blen < 12:
                    break
                body_len = blen - 12
                if btype == 0x00000001:  # Interface Description Block
                    body = f.read(body_len)
                    f.read(4)
                    ts_r = 1e-6
                    pos = 8
                    while pos + 4 <= len(body):
                        ocode, olen = struct.unpack("<HH", body[pos:pos + 4])
                        pos += 4
                        if ocode == 0:
                            break
                        oval = body[pos:pos + olen]
                        pos += (olen + 3) & ~3
                        if ocode == 9 and len(oval) >= 1:
                            b0 = oval[0]
                            ts_r = 2.0 ** (-(b0 & 0x7F)) if (b0 & 0x80) else 10.0 ** (-b0)
                    ts_resols[iface_idx] = ts_r
                    iface_idx += 1
                elif btype == 0x00000006:  # Enhanced Packet Block
                    epb_hdr = f.read(20)
                    if len(epb_hdr) < 20:
                        break
                    iface_id, ts_hi, ts_lo, cap_len, orig_len = struct.unpack("<IIIII", epb_hdr)
                    keep = min(cap_len, 96)
                    raw = f.read(keep)
                    rem = body_len - 20 - keep + 4
                    if rem > 0:
                        f.seek(rem, 1)
                    ts = ((ts_hi << 32) | ts_lo) * ts_resols.get(iface_id, 1e-6)
                    yield (ts, orig_len, raw)
                else:
                    f.seek(body_len + 4, 1)


def parse_iso_ts(ts_str):
    return datetime.datetime.fromisoformat(ts_str.replace("Z", "+00:00")).timestamp()


def slice_real_windows(pcap_path, json_path, skip_windows=1, max_windows=10):
    """Cắt chính xác các cửa sổ 10 giây đồng bộ thời gian giữa .pcap và .json."""
    target_end_idx = skip_windows + max_windows
    pkt_windows = {}
    t0 = None
    for ts, orig_len, raw in iter_pcap_packets(pcap_path):
        if t0 is None:
            t0 = ts
        widx = int((ts - t0) // 10.0)
        if widx >= target_end_idx:
            break
        if widx >= skip_windows:
            pkt_windows.setdefault(widx, []).append((ts, orig_len, raw))

    if not pkt_windows:
        return []

    win_indices = sorted(pkt_windows.keys())
    win_start_ts = t0 + win_indices[0] * 10.0
    win_end_ts = t0 + (win_indices[-1] + 1) * 10.0

    # Đọc các dòng JSON tương ứng theo timestamp trong khoảng cửa sổ
    json_windows = {w: [] for w in win_indices}
    matched_any = False
    with open(json_path, "r", encoding="utf-8", errors="ignore") as jf:
        for line in jf:
            s = line.strip()
            if not s:
                continue
            # Trích nhanh @timestamp để định vị cửa sổ
            idx_ts = s.find('"@timestamp"')
            if idx_ts < 0:
                continue
            q1 = s.find('"', idx_ts + 12)
            q2 = s.find('"', q1 + 1)
            if q1 < 0 or q2 < 0:
                continue
            try:
                jts = parse_iso_ts(s[q1 + 1:q2])
            except Exception:
                continue
            if jts < win_start_ts:
                continue
            if jts >= win_end_ts:
                if matched_any:
                    break
                continue
            widx = int((jts - t0) // 10.0)
            if widx in json_windows:
                json_windows[widx].append(s)
                matched_any = True

    # Nếu .json bị lệch múi giờ cố định so với .pcap, căn theo mốc đầu file json
    if not matched_any:
        jt0 = None
        with open(json_path, "r", encoding="utf-8", errors="ignore") as jf:
            for line in jf:
                s = line.strip()
                if not s:
                    continue
                idx_ts = s.find('"@timestamp"')
                if idx_ts < 0:
                    continue
                q1 = s.find('"', idx_ts + 12)
                q2 = s.find('"', q1 + 1)
                if q1 < 0 or q2 < 0:
                    continue
                try:
                    jts = parse_iso_ts(s[q1 + 1:q2])
                except Exception:
                    continue
                if jt0 is None:
                    jt0 = jts
                widx = int((jts - jt0) // 10.0)
                if widx >= target_end_idx:
                    break
                if widx in json_windows:
                    json_windows[widx].append(s)

    windows = []
    for w in win_indices:
        windows.append({
            "window_idx": w,
            "packets": pkt_windows[w],
            "json_lines": json_windows[w],
        })
    return windows


# =============================================================================
# 2. BỘ TRÍCH XUẤT ĐẶC TRƯNG CHỌN LỌC (SELECTIVE FEATURE EXTRACTOR)
# =============================================================================
def _finalize_stats(cnt, s_sum, s_sq, s_min, s_max, want_avg, want_std, want_min, want_max):
    if cnt == 0:
        return (0.0, 0.0, 0.0, 0.0)
    avg = (s_sum / cnt) if (want_avg or want_std) else 0.0
    std = 0.0
    if want_std:
        var = max(0.0, (s_sq / cnt) - avg * avg)
        std = math.sqrt(var)
    return (
        avg if want_avg else 0.0,
        std if want_std else 0.0,
        s_min if want_min else 0.0,
        s_max if want_max else 0.0,
    )


class SelectiveDataSenseExtractor:
    """
    Chỉ kích hoạt đúng các nhánh giải mã gói tin (L2/L3/L4/TCP Options),
    tập băm đếm duy nhất (hash sets), bộ tích lũy phương sai (std) và
    bộ phân tích JSON cảm biến cho tập đặc trưng được chọn `selected_features`.
    """

    def __init__(self, selected_features):
        self.selected_features = list(selected_features)
        self.s = set(selected_features)
        s = self.s

        # Cờ kích hoạt từng nhóm đặc trưng mạng
        self.need_pkt_size = any(f.startswith("network_packet-size_") for f in s)
        self.need_pkt_size_std = "network_packet-size_std_deviation" in s
        self.need_time_delta = any(f.startswith("network_time-delta_") for f in s) or ("network_interval-packets" in s)
        self.need_time_delta_std = "network_time-delta_std_deviation" in s

        self.need_mac_src = ("network_macs_src_count" in s) or ("network_macs_all_count" in s)
        self.need_mac_dst = ("network_macs_dst_count" in s) or ("network_macs_all_count" in s)
        self.need_mac_all = "network_macs_all_count" in s

        self.need_ip_src = ("network_ips_src_count" in s) or ("network_ips_all_count" in s)
        self.need_ip_dst = ("network_ips_dst_count" in s) or ("network_ips_all_count" in s)
        self.need_ip_all = "network_ips_all_count" in s

        self.need_proto_src = "network_protocols_src_count" in s
        self.need_proto_dst = "network_protocols_dst_count" in s
        self.need_proto_all = "network_protocols_all_count" in s
        self.need_proto = self.need_proto_src or self.need_proto_dst or self.need_proto_all

        self.need_hdr_len = any(f.startswith("network_header-length_") for f in s)
        self.need_hdr_len_std = "network_header-length_std_deviation" in s
        self.need_ip_len = any(f.startswith("network_ip-length_") for f in s)
        self.need_ip_len_std = "network_ip-length_std_deviation" in s
        self.need_ip_flags = any(f.startswith("network_ip-flags_") for f in s)
        self.need_ip_flags_std = "network_ip-flags_std_deviation" in s
        self.need_frag = ("network_fragmentation-score" in s) or ("network_fragmented-packets" in s)
        self.need_ttl = any(f.startswith("network_ttl_") for f in s)
        self.need_ttl_std = "network_ttl_std_deviation" in s
        self.need_payload = any(f.startswith("network_payload-length_") for f in s)
        self.need_payload_std = "network_payload-length_std_deviation" in s

        self.need_port_src = ("network_ports_src_count" in s) or ("network_ports_all_count" in s)
        self.need_port_dst = ("network_ports_dst_count" in s) or ("network_ports_all_count" in s)
        self.need_port_all = "network_ports_all_count" in s
        self.need_ports = self.need_port_src or self.need_port_dst or self.need_port_all

        self.need_tcp_flags_stat = any(f.startswith("network_tcp-flags_") for f in s)
        self.need_tcp_flags_std = "network_tcp-flags_std_deviation" in s
        self.need_tcp_flag_ack = "network_tcp-flags-ack_count" in s
        self.need_tcp_flag_fin = "network_tcp-flags-fin_count" in s
        self.need_tcp_flag_psh = "network_tcp-flags-psh_count" in s
        self.need_tcp_flag_rst = "network_tcp-flags-rst_count" in s
        self.need_tcp_flag_syn = "network_tcp-flags-syn_count" in s
        self.need_tcp_flag_urg = "network_tcp-flags-urg_count" in s
        self.need_tcp_flags_any = (
            self.need_tcp_flags_stat or self.need_tcp_flag_ack or self.need_tcp_flag_fin
            or self.need_tcp_flag_psh or self.need_tcp_flag_rst or self.need_tcp_flag_syn or self.need_tcp_flag_urg
        )

        self.need_win_size = any(f.startswith("network_window-size_") for f in s)
        self.need_win_size_std = "network_window-size_std_deviation" in s
        self.need_mss = any(f.startswith("network_mss_") for f in s)
        self.need_mss_std = "network_mss_std_deviation" in s

        self.need_tcp_layer = (
            self.need_ports or self.need_tcp_flags_any or self.need_win_size or self.need_mss or self.need_payload or self.need_hdr_len
        )
        self.need_ip_layer = (
            self.need_ip_src or self.need_ip_dst or self.need_proto or self.need_hdr_len
            or self.need_ip_len or self.need_ip_flags or self.need_frag or self.need_ttl
            or self.need_payload or self.need_tcp_layer
        )
        self.need_pkt_dir = ("network_packets_src_count" in s) or ("network_packets_dst_count" in s)
        if self.need_pkt_dir:
            self.need_ip_layer = True

        # Cờ kích hoạt nhánh JSON cảm biến
        self.need_log_any = any(f.startswith("log_") for f in s)
        self.need_log_ranges = any(f.startswith("log_data-ranges_") for f in s)
        self.need_log_ranges_std = "log_data-ranges_std_deviation" in s
        self.need_log_types = "log_data-types_count" in s
        self.need_log_interval = "log_interval-messages" in s
        self.need_log_count = "log_messages_count" in s

    def extract_network(self, packets):
        """Giải mã và trích xuất có chọn lọc các đặc trưng network_* từ danh sách gói tin thật."""
        out = {}
        n_pkts = len(packets)
        out["network_packets_all_count"] = float(n_pkts)

        # Khởi tạo biến chỉ khi cần
        ps_sum = ps_sq = 0.0
        ps_min = 1e18
        ps_max = 0.0

        td_cnt = 0
        td_sum = td_sq = 0.0
        td_min = 1e18
        td_max = 0.0
        prev_ts = None

        macs_src = set() if self.need_mac_src else None
        macs_dst = set() if self.need_mac_dst else None
        macs_all = set() if self.need_mac_all else None

        ips_src = set() if self.need_ip_src else None
        ips_dst = set() if self.need_ip_dst else None
        ips_all = set() if self.need_ip_all else None

        protos_all = set() if self.need_proto_all else None
        protos_src = set() if self.need_proto_src else None
        protos_dst = set() if self.need_proto_dst else None

        ports_src = set() if self.need_port_src else None
        ports_dst = set() if self.need_port_dst else None
        ports_all = set() if self.need_port_all else None

        hl_cnt = 0; hl_sum = hl_sq = 0.0; hl_min = 1e18; hl_max = 0.0
        il_cnt = 0; il_sum = il_sq = 0.0; il_min = 1e18; il_max = 0.0
        if_cnt = 0; if_sum = if_sq = 0.0; if_min = 1e18; if_max = 0.0
        ttl_cnt = 0; ttl_sum = ttl_sq = 0.0; ttl_min = 1e18; ttl_max = 0.0
        pl_cnt = 0; pl_sum = pl_sq = 0.0; pl_min = 1e18; pl_max = 0.0
        tf_cnt = 0; tf_sum = tf_sq = 0.0; tf_min = 1e18; tf_max = 0.0
        ws_cnt = 0; ws_sum = ws_sq = 0.0; ws_min = 1e18; ws_max = 0.0
        mss_cnt = 0; mss_sum = mss_sq = 0.0; mss_min = 1e18; mss_max = 0.0

        frag_pkts = 0
        c_ack = c_fin = c_psh = c_rst = c_syn = c_urg = 0
        pkt_src_cnt = pkt_dst_cnt = 0

        need_pkt_size = self.need_pkt_size
        need_pkt_size_std = self.need_pkt_size_std
        need_time_delta = self.need_time_delta
        need_time_delta_std = self.need_time_delta_std
        need_mac_src = self.need_mac_src
        need_mac_dst = self.need_mac_dst
        need_mac_all = self.need_mac_all
        need_ip_layer = self.need_ip_layer
        need_ip_src = self.need_ip_src
        need_ip_dst = self.need_ip_dst
        need_ip_all = self.need_ip_all
        need_proto = self.need_proto
        need_ip_len = self.need_ip_len
        need_ip_len_std = self.need_ip_len_std
        need_ip_flags = self.need_ip_flags
        need_ip_flags_std = self.need_ip_flags_std
        need_frag = self.need_frag
        need_ttl = self.need_ttl
        need_ttl_std = self.need_ttl_std
        need_hdr_len = self.need_hdr_len
        need_hdr_len_std = self.need_hdr_len_std
        need_payload = self.need_payload
        need_payload_std = self.need_payload_std
        need_tcp_layer = self.need_tcp_layer
        need_port_src = self.need_port_src
        need_port_dst = self.need_port_dst
        need_port_all = self.need_port_all
        need_tcp_flags_any = self.need_tcp_flags_any
        need_tcp_flags_stat = self.need_tcp_flags_stat
        need_tcp_flags_std = self.need_tcp_flags_std
        need_win_size = self.need_win_size
        need_win_size_std = self.need_win_size_std
        need_mss = self.need_mss
        need_mss_std = self.need_mss_std
        need_pkt_dir = self.need_pkt_dir

        for ts, orig_len, raw in packets:
            if need_pkt_size:
                ps_sum += orig_len
                if need_pkt_size_std:
                    ps_sq += orig_len * orig_len
                if orig_len < ps_min:
                    ps_min = orig_len
                if orig_len > ps_max:
                    ps_max = orig_len

            if need_time_delta:
                if prev_ts is not None:
                    dt = ts - prev_ts
                    if dt < 0.0:
                        dt = 0.0
                    td_cnt += 1
                    td_sum += dt
                    if need_time_delta_std:
                        td_sq += dt * dt
                    if dt < td_min:
                        td_min = dt
                    if dt > td_max:
                        td_max = dt
                prev_ts = ts

            rlen = len(raw)
            if rlen < 14:
                continue

            if need_mac_dst:
                mdst = raw[0:6]
                macs_dst.add(mdst)
                if need_mac_all:
                    macs_all.add(mdst)
            if need_mac_src:
                msrc = raw[6:12]
                macs_src.add(msrc)
                if need_mac_all:
                    macs_all.add(msrc)

            if not need_ip_layer:
                continue

            eth_type = (raw[12] << 8) | raw[13]
            if eth_type != 0x0800 or rlen < 34:
                if need_proto:
                    if protos_all is not None:
                        protos_all.add(eth_type)
                continue

            ver_ihl = raw[14]
            ihl = (ver_ihl & 0x0F) * 4
            if ihl < 20 or rlen < 14 + ihl:
                continue

            ip_tot_len = (raw[16] << 8) | raw[17]
            proto = raw[23]

            if need_ip_len:
                il_cnt += 1
                il_sum += ip_tot_len
                if need_ip_len_std:
                    il_sq += ip_tot_len * ip_tot_len
                if ip_tot_len < il_min:
                    il_min = ip_tot_len
                if ip_tot_len > il_max:
                    il_max = ip_tot_len

            if need_ip_flags or need_frag:
                flags_frag = (raw[20] << 8) | raw[21]
                ip_fl = (flags_frag >> 13) & 0x07
                frag_off = flags_frag & 0x1FFF
                if need_ip_flags:
                    if_cnt += 1
                    if_sum += ip_fl
                    if need_ip_flags_std:
                        if_sq += ip_fl * ip_fl
                    if ip_fl < if_min:
                        if_min = ip_fl
                    if ip_fl > if_max:
                        if_max = ip_fl
                if need_frag and (frag_off > 0 or (ip_fl & 0x01)):
                    frag_pkts += 1

            if need_ttl:
                ttl = raw[22]
                ttl_cnt += 1
                ttl_sum += ttl
                if need_ttl_std:
                    ttl_sq += ttl * ttl
                if ttl < ttl_min:
                    ttl_min = ttl
                if ttl > ttl_max:
                    ttl_max = ttl

            if need_ip_src or need_pkt_dir:
                isrc = raw[26:30]
                if need_ip_src:
                    ips_src.add(isrc)
                    if need_ip_all:
                        ips_all.add(isrc)
                if need_pkt_dir:
                    # 192.168.x.x local IIoT subnet
                    if raw[26] == 192 and raw[27] == 168:
                        pkt_src_cnt += 1
                    else:
                        pkt_dst_cnt += 1

            if need_ip_dst:
                idst = raw[30:34]
                ips_dst.add(idst)
                if need_ip_all:
                    ips_all.add(idst)

            if need_proto:
                if protos_all is not None:
                    protos_all.add(proto)
                if protos_src is not None:
                    protos_src.add(proto)
                if protos_dst is not None:
                    protos_dst.add(proto)

            if not need_tcp_layer:
                continue

            l4_off = 14 + ihl
            l4_hdr_len = 0
            if proto == 6 and rlen >= l4_off + 20:  # TCP
                if need_port_src:
                    sp = (raw[l4_off] << 8) | raw[l4_off + 1]
                    ports_src.add(sp)
                    if need_port_all:
                        ports_all.add(sp)
                if need_port_dst:
                    dp = (raw[l4_off + 2] << 8) | raw[l4_off + 3]
                    ports_dst.add(dp)
                    if need_port_all:
                        ports_all.add(dp)

                data_off = ((raw[l4_off + 12] >> 4) & 0x0F) * 4
                l4_hdr_len = data_off if data_off >= 20 else 20

                if need_tcp_flags_any:
                    tfl = raw[l4_off + 13]
                    if need_tcp_flags_stat:
                        tf_cnt += 1
                        tf_sum += tfl
                        if need_tcp_flags_std:
                            tf_sq += tfl * tfl
                        if tfl < tf_min:
                            tf_min = tfl
                        if tfl > tf_max:
                            tf_max = tfl
                    if tfl & 0x10:
                        c_ack += 1
                    if tfl & 0x01:
                        c_fin += 1
                    if tfl & 0x08:
                        c_psh += 1
                    if tfl & 0x04:
                        c_rst += 1
                    if tfl & 0x02:
                        c_syn += 1
                    if tfl & 0x20:
                        c_urg += 1

                if need_win_size:
                    ws = (raw[l4_off + 14] << 8) | raw[l4_off + 15]
                    ws_cnt += 1
                    ws_sum += ws
                    if need_win_size_std:
                        ws_sq += ws * ws
                    if ws < ws_min:
                        ws_min = ws
                    if ws > ws_max:
                        ws_max = ws

                if need_mss and data_off > 20:
                    opt_pos = l4_off + 20
                    opt_end = min(l4_off + data_off, rlen)
                    while opt_pos < opt_end:
                        kind = raw[opt_pos]
                        if kind == 0:
                            break
                        if kind == 1:
                            opt_pos += 1
                            continue
                        if opt_pos + 1 >= opt_end:
                            break
                        olen = raw[opt_pos + 1]
                        if olen < 2 or opt_pos + olen > opt_end:
                            break
                        if kind == 2 and olen == 4:
                            mss_val = (raw[opt_pos + 2] << 8) | raw[opt_pos + 3]
                            mss_cnt += 1
                            mss_sum += mss_val
                            if need_mss_std:
                                mss_sq += mss_val * mss_val
                            if mss_val < mss_min:
                                mss_min = mss_val
                            if mss_val > mss_max:
                                mss_max = mss_val
                            break
                        opt_pos += olen
            elif proto == 17 and rlen >= l4_off + 8:  # UDP
                l4_hdr_len = 8
                if need_port_src:
                    sp = (raw[l4_off] << 8) | raw[l4_off + 1]
                    ports_src.add(sp)
                    if need_port_all:
                        ports_all.add(sp)
                if need_port_dst:
                    dp = (raw[l4_off + 2] << 8) | raw[l4_off + 3]
                    ports_dst.add(dp)
                    if need_port_all:
                        ports_all.add(dp)

            if need_hdr_len:
                tot_hdr = 14 + ihl + l4_hdr_len
                hl_cnt += 1
                hl_sum += tot_hdr
                if need_hdr_len_std:
                    hl_sq += tot_hdr * tot_hdr
                if tot_hdr < hl_min:
                    hl_min = tot_hdr
                if tot_hdr > hl_max:
                    hl_max = tot_hdr

            if need_payload:
                pay = max(0, ip_tot_len - ihl - l4_hdr_len)
                pl_cnt += 1
                pl_sum += pay
                if need_payload_std:
                    pl_sq += pay * pay
                if pay < pl_min:
                    pl_min = pay
                if pay > pl_max:
                    pl_max = pay

        # Ghi kết quả cho các đặc trưng được chọn
        if need_pkt_size:
            a, sd, mn, mx = _finalize_stats(n_pkts, ps_sum, ps_sq, ps_min, ps_max, True, need_pkt_size_std, True, True)
            out["network_packet-size_avg"] = a
            out["network_packet-size_std_deviation"] = sd
            out["network_packet-size_min"] = mn
            out["network_packet-size_max"] = mx
        if need_time_delta:
            a, sd, mn, mx = _finalize_stats(td_cnt, td_sum, td_sq, td_min, td_max, True, need_time_delta_std, True, True)
            out["network_time-delta_avg"] = a
            out["network_time-delta_std_deviation"] = sd
            out["network_time-delta_min"] = mn
            out["network_time-delta_max"] = mx
            out["network_interval-packets"] = a
        if need_hdr_len:
            a, sd, mn, mx = _finalize_stats(hl_cnt, hl_sum, hl_sq, hl_min, hl_max, True, need_hdr_len_std, True, True)
            out["network_header-length_avg"] = a
            out["network_header-length_std_deviation"] = sd
            out["network_header-length_min"] = mn
            out["network_header-length_max"] = mx
        if need_ip_len:
            a, sd, mn, mx = _finalize_stats(il_cnt, il_sum, il_sq, il_min, il_max, True, need_ip_len_std, True, True)
            out["network_ip-length_avg"] = a
            out["network_ip-length_std_deviation"] = sd
            out["network_ip-length_min"] = mn
            out["network_ip-length_max"] = mx
        if need_ip_flags:
            a, sd, mn, mx = _finalize_stats(if_cnt, if_sum, if_sq, if_min, if_max, True, need_ip_flags_std, True, True)
            out["network_ip-flags_avg"] = a
            out["network_ip-flags_std_deviation"] = sd
            out["network_ip-flags_min"] = mn
            out["network_ip-flags_max"] = mx
        if need_ttl:
            a, sd, mn, mx = _finalize_stats(ttl_cnt, ttl_sum, ttl_sq, ttl_min, ttl_max, True, need_ttl_std, True, True)
            out["network_ttl_avg"] = a
            out["network_ttl_std_deviation"] = sd
            out["network_ttl_min"] = mn
            out["network_ttl_max"] = mx
        if need_payload:
            a, sd, mn, mx = _finalize_stats(pl_cnt, pl_sum, pl_sq, pl_min, pl_max, True, need_payload_std, True, True)
            out["network_payload-length_avg"] = a
            out["network_payload-length_std_deviation"] = sd
            out["network_payload-length_min"] = mn
            out["network_payload-length_max"] = mx
        if need_tcp_flags_stat:
            a, sd, mn, mx = _finalize_stats(tf_cnt, tf_sum, tf_sq, tf_min, tf_max, True, need_tcp_flags_std, True, True)
            out["network_tcp-flags_avg"] = a
            out["network_tcp-flags_std_deviation"] = sd
            out["network_tcp-flags_min"] = mn
            out["network_tcp-flags_max"] = mx
        if need_win_size:
            a, sd, mn, mx = _finalize_stats(ws_cnt, ws_sum, ws_sq, ws_min, ws_max, True, need_win_size_std, True, True)
            out["network_window-size_avg"] = a
            out["network_window-size_std_deviation"] = sd
            out["network_window-size_min"] = mn
            out["network_window-size_max"] = mx
        if need_mss:
            a, sd, mn, mx = _finalize_stats(mss_cnt, mss_sum, mss_sq, mss_min, mss_max, True, need_mss_std, True, True)
            out["network_mss_avg"] = a
            out["network_mss_std_deviation"] = sd
            out["network_mss_min"] = mn
            out["network_mss_max"] = mx

        if need_frag:
            out["network_fragmented-packets"] = float(frag_pkts)
            out["network_fragmentation-score"] = float(frag_pkts / n_pkts) if n_pkts > 0 else 0.0
        if need_mac_src:
            out["network_macs_src_count"] = float(len(macs_src))
        if need_mac_dst:
            out["network_macs_dst_count"] = float(len(macs_dst))
        if need_mac_all:
            out["network_macs_all_count"] = float(len(macs_all))
        if need_ip_src:
            out["network_ips_src_count"] = float(len(ips_src))
        if need_ip_dst:
            out["network_ips_dst_count"] = float(len(ips_dst))
        if need_ip_all:
            out["network_ips_all_count"] = float(len(ips_all))
        if need_port_src:
            out["network_ports_src_count"] = float(len(ports_src))
        if need_port_dst:
            out["network_ports_dst_count"] = float(len(ports_dst))
        if need_port_all:
            out["network_ports_all_count"] = float(len(ports_all))
        if protos_all is not None:
            out["network_protocols_all_count"] = float(len(protos_all))
        if protos_src is not None:
            out["network_protocols_src_count"] = float(len(protos_src))
        if protos_dst is not None:
            out["network_protocols_dst_count"] = float(len(protos_dst))
        if need_pkt_dir:
            out["network_packets_src_count"] = float(pkt_src_cnt)
            out["network_packets_dst_count"] = float(pkt_dst_cnt)
        if need_tcp_flags_any:
            out["network_tcp-flags-ack_count"] = float(c_ack)
            out["network_tcp-flags-fin_count"] = float(c_fin)
            out["network_tcp-flags-psh_count"] = float(c_psh)
            out["network_tcp-flags-rst_count"] = float(c_rst)
            out["network_tcp-flags-syn_count"] = float(c_syn)
            out["network_tcp-flags-urg_count"] = float(c_urg)
        return out

    def extract_logs(self, json_lines):
        """Giải mã và trích xuất có chọn lọc các đặc trưng log_* từ các dòng JSON cảm biến thật."""
        if not self.need_log_any:
            return {}
        out = {}
        n_msg = len(json_lines)
        out["log_messages_count"] = float(n_msg)
        if n_msg == 0:
            for k in ["log_data-ranges_avg", "log_data-ranges_max", "log_data-ranges_min",
                      "log_data-ranges_std_deviation", "log_data-types_count", "log_interval-messages"]:
                out[k] = 0.0
            return out

        need_ranges = self.need_log_ranges
        need_std = self.need_log_ranges_std
        need_types = self.need_log_types
        need_interval = self.need_log_interval

        # Nếu chỉ cần đếm số bản ghi log_messages_count thì không cần json.loads từng dòng
        if not (need_ranges or need_types or need_interval):
            return out

        v_cnt = 0; v_sum = v_sq = 0.0; v_min = 1e18; v_max = -1e18
        types = set() if need_types else None
        prev_ts = None; dt_sum = 0.0; dt_cnt = 0

        for line in json_lines:
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if need_interval:
                tstr = obj.get("@timestamp")
                if tstr:
                    try:
                        ts = parse_iso_ts(tstr)
                        if prev_ts is not None:
                            dt = ts - prev_ts
                            if dt >= 0.0:
                                dt_sum += dt
                                dt_cnt += 1
                        prev_ts = ts
                    except Exception:
                        pass
            mqtt = obj.get("mqtt")
            if mqtt:
                if need_types:
                    mt = mqtt.get("message_type")
                    if mt is not None:
                        types.add(mt)
                if need_ranges:
                    mv = mqtt.get("message_value")
                    if isinstance(mv, (int, float)):
                        v_cnt += 1
                        v_sum += mv
                        if need_std:
                            v_sq += mv * mv
                        if mv < v_min:
                            v_min = mv
                        if mv > v_max:
                            v_max = mv

        if need_ranges:
            a, sd, mn, mx = _finalize_stats(v_cnt, v_sum, v_sq, v_min, v_max, True, need_std, True, True)
            out["log_data-ranges_avg"] = a
            out["log_data-ranges_std_deviation"] = sd
            out["log_data-ranges_min"] = mn
            out["log_data-ranges_max"] = mx
        if need_types:
            out["log_data-types_count"] = float(len(types))
        if need_interval:
            out["log_interval-messages"] = float(dt_sum / dt_cnt) if dt_cnt > 0 else 0.0
        return out

    def extract_vector(self, packets, json_lines):
        t0 = time.perf_counter()
        net_d = self.extract_network(packets)
        t1 = time.perf_counter()
        log_d = self.extract_logs(json_lines)
        t2 = time.perf_counter()

        vec = np.empty((1, len(self.selected_features)), dtype=np.float32)
        for i, f in enumerate(self.selected_features):
            vec[0, i] = net_d.get(f, log_d.get(f, 0.0))
        t3 = time.perf_counter()
        return vec, (t1 - t0) * 1000.0, (t2 - t1) * 1000.0, (t3 - t0) * 1000.0


# =============================================================================
# 3. WORKER CHẠY TRONG CGROUPS V2 (NHẸ, KHÔNG IMPORT PANDAS)
# =============================================================================
def run_worker(model_txt_path, features_json_path, windows_pkl_path, repeats=5):
    import lightgbm as lgb

    with open(features_json_path, "r", encoding="utf-8") as f:
        selected_features = json.load(f)
    with open(windows_pkl_path, "rb") as f:
        windows = pickle.load(f)

    booster = lgb.Booster(model_file=model_txt_path)
    extractor = SelectiveDataSenseExtractor(selected_features)

    # Warm-up 1 lần trên cửa sổ đầu tiên
    w0 = windows[0]
    v0, _, _, _ = extractor.extract_vector(w0["packets"], w0["json_lines"])
    _ = booster.predict(v0, num_threads=1)

    per_win_records = []
    for rep in range(repeats):
        for w in windows:
            vec, t_net_ms, t_log_ms, t_ext_ms = extractor.extract_vector(w["packets"], w["json_lines"])
            tp0 = time.perf_counter()
            _ = booster.predict(vec, num_threads=1)
            t_pred_ms = (time.perf_counter() - tp0) * 1000.0
            per_win_records.append({
                "rep": rep,
                "window_idx": w["window_idx"],
                "n_packets": len(w["packets"]),
                "n_json_lines": len(w["json_lines"]),
                "t_extract_net_ms": t_net_ms,
                "t_extract_log_ms": t_log_ms,
                "t_extract_ms": t_ext_ms,
                "t_pred_ms": t_pred_ms,
                "t_total_ms": t_ext_ms + t_pred_ms,
            })

    peak_rss_kb = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    out = {
        "peak_rss_kb": peak_rss_kb,
        "records": per_win_records,
    }
    print("JSON_RESULT:" + json.dumps(out))


# =============================================================================
# 4. CONTROLLER: HUẤN LUYỆN MÔ HÌNH, CẮT CỬA SỔ THẬT, CHẠY CGROUPS V2 & VẼ HÌNH
# =============================================================================
def run_controller():
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sys.path.insert(0, DATA_DIR)
    from common import load_split, make_model, subsample

    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = tempfile.mkdtemp(prefix="e2e_ids_")

    print("=" * 75)
    print("YC 3: ĐO END-TO-END IDS (t_extract + t_pred = t_total) TRÊN PCAP/JSON THẬT")
    print("=" * 75, flush=True)

    # 1. Huấn luyện 4 mô hình LightGBM 150 cây (Seed 42) và lưu ra .txt booster nhẹ
    pq_path = os.path.join(DATA_DIR, "datasense_10sec_processed.parquet")
    feats, data, classes = load_split(pq_path)
    Xtr, ytr, Xva, yva, Xte, yte = data
    feat_to_idx = {f: i for i, f in enumerate(feats)}

    fe42 = pd.read_csv(os.path.join(RESULTS_DIR, "v2_ds_s42", "final_eval.csv"))
    delta_feats = fe42[fe42["selected"].astype(str).str.contains("chosen_delta", na=False)].iloc[0]["features"].split(";")
    knee_feats = fe42[fe42["selected"].astype(str).str.contains("knee_balanced", na=False)].iloc[0]["features"].split(";")

    # LGBM Importance tại cùng k=17 (Seed 42)
    m_imp = make_model(120, lr=0.08, n_jobs=2, seed=42)
    m_imp.fit(Xtr, ytr)
    order = np.argsort(m_imp.booster_.feature_importance(importance_type="gain"))[::-1]
    lgbm_feats = [feats[i] for i in order[:len(delta_feats)]]

    # Thêm cấu hình NSGA2_Knee_s43 (k=18, 0 cột log_*) để minh họa trường hợp bỏ hoàn toàn parse JSON
    fe43 = pd.read_csv(os.path.join(RESULTS_DIR, "v2_ds_s43", "final_eval.csv"))
    nolog_feats = fe43[fe43["selected"].astype(str).str.contains("knee_balanced", na=False)].iloc[0]["features"].split(";")

    model_configs = [
        ("Full", feats),
        ("NSGA2_Delta", delta_feats),
        ("NSGA2_Knee", knee_feats),
        ("LGBM_Imp", lgbm_feats),
        ("NSGA2_NoLog", nolog_feats),
    ]

    saved_models = {}
    for mname, mfeats in model_configs:
        mask = np.zeros(len(feats), dtype=bool)
        for f in mfeats:
            mask[feat_to_idx[f.strip()]] = True
        clf = make_model(150, lr=0.08, n_jobs=2, seed=42)
        clf.fit(Xtr[:, mask], ytr)
        m_txt = os.path.join(tmp_dir, f"{mname}.txt")
        f_json = os.path.join(tmp_dir, f"{mname}_feats.json")
        clf.booster_.save_model(m_txt)
        with open(f_json, "w", encoding="utf-8") as fj:
            json.dump([f.strip() for f in mfeats], fj)
        n_log = sum(1 for f in mfeats if f.startswith("log_"))
        saved_models[mname] = {"txt": m_txt, "feats_json": f_json, "k": len(mfeats), "n_log": n_log}
        print(f"  [Model] {mname:12s} | k={len(mfeats):2d} | log_cols={n_log} | size={os.path.getsize(m_txt)/1024:.1f} KB", flush=True)

    # 2. Cắt các cửa sổ 10 giây thật từ .pcap và .json cho 5 kịch bản
    win_pkls = {}
    for sc in SCENARIOS:
        print(f"\n[Slice] Đang đọc cửa sổ 10s thật cho '{sc['name']}'...", flush=True)
        wins = slice_real_windows(sc["pcap"], sc["json"], skip_windows=sc["skip_windows"], max_windows=sc["max_windows"])
        pkts_list = [len(w["packets"]) for w in wins]
        js_list = [len(w["json_lines"]) for w in wins]
        wpkl = os.path.join(tmp_dir, f"win_{sc['name']}.pkl")
        with open(wpkl, "wb") as f:
            pickle.dump(wins, f)
        win_pkls[sc["name"]] = {
            "pkl": wpkl,
            "n_windows": len(wins),
            "median_pkts": float(np.median(pkts_list)),
            "median_json": float(np.median(js_list)),
        }
        print(
            f"  -> {len(wins)} cửa sổ 10s | median_pkts/10s={np.median(pkts_list):.0f} | "
            f"median_json/10s={np.median(js_list):.0f}",
            flush=True,
        )

    # 3. Chạy worker trong Linux Cgroups v2 E1 và E2
    all_window_rows = []
    summary_rows = []
    profiles = [
        ("E1", "0", "512M"),
        ("E2", "0,1", "1G"),
    ]
    repeats = 5

    for sc in SCENARIOS:
        sname = sc["name"]
        winfo = win_pkls[sname]
        for prof, cpus, mem_max in profiles:
            for mname, minfo in saved_models.items():
                cmd = [
                    "taskset", "-c", cpus,
                    "systemd-run", "--user", "--scope",
                    "-p", f"MemoryMax={mem_max}",
                    "-p", "MemorySwapMax=0",
                    sys.executable, os.path.abspath(__file__),
                    "--worker",
                    "--model_txt", minfo["txt"],
                    "--feats_json", minfo["feats_json"],
                    "--win_pkl", winfo["pkl"],
                    "--repeats", str(repeats),
                ]
                proc = subprocess.run(cmd, capture_output=True, text=True)
                oom = False
                if proc.returncode != 0:
                    oom = (proc.returncode in (137, -9))
                    print(f"  [LỖI] {sname} | {prof} | {mname} | rc={proc.returncode} | {proc.stderr[-200:]}", flush=True)
                    continue

                payload = None
                for ln in proc.stdout.splitlines():
                    if ln.startswith("JSON_RESULT:"):
                        payload = json.loads(ln[len("JSON_RESULT:"):])
                        break
                if payload is None:
                    print(f"  [LỖI] Không đọc được JSON_RESULT cho {sname}/{prof}/{mname}", flush=True)
                    continue

                recs = payload["records"]
                for r in recs:
                    all_window_rows.append({
                        "scenario": sname,
                        "profile": prof,
                        "method": mname,
                        "k": minfo["k"],
                        "n_log_cols": minfo["n_log"],
                        **r,
                    })

                arr_net = np.array([r["t_extract_net_ms"] for r in recs])
                arr_log = np.array([r["t_extract_log_ms"] for r in recs])
                arr_ext = np.array([r["t_extract_ms"] for r in recs])
                arr_pred = np.array([r["t_pred_ms"] for r in recs])
                arr_tot = np.array([r["t_total_ms"] for r in recs])

                def med_iqr(a):
                    q25, q50, q75 = np.percentile(a, [25, 50, 75])
                    return float(q50), float(q75 - q25)

                net_m, net_i = med_iqr(arr_net)
                log_m, log_i = med_iqr(arr_log)
                ext_m, ext_i = med_iqr(arr_ext)
                pred_m, pred_i = med_iqr(arr_pred)
                tot_m, tot_i = med_iqr(arr_tot)

                summary_rows.append({
                    "scenario": sname,
                    "scenario_label": sc["label"],
                    "n_windows": winfo["n_windows"],
                    "median_pkts_10s": int(winfo["median_pkts"]),
                    "median_json_10s": int(winfo["median_json"]),
                    "profile": prof,
                    "method": mname,
                    "k": minfo["k"],
                    "n_log_cols": minfo["n_log"],
                    "t_extract_net_med_ms": round(net_m, 3),
                    "t_extract_log_med_ms": round(log_m, 3),
                    "t_extract_med_ms": round(ext_m, 3),
                    "t_extract_iqr_ms": round(ext_i, 3),
                    "t_pred_med_ms": round(pred_m, 3),
                    "t_pred_iqr_ms": round(pred_i, 3),
                    "t_total_med_ms": round(tot_m, 3),
                    "t_total_iqr_ms": round(tot_i, 3),
                    "extract_share_pct": round(100.0 * ext_m / max(tot_m, 1e-6), 2),
                    "peak_rss_mb": round(payload["peak_rss_kb"] / 1000.0, 1),
                    "oom_killed": oom,
                })
                print(
                    f"  [{sname:10s} | {prof} | {mname:11s} (k={minfo['k']:2d})] "
                    f"t_ext={ext_m:7.2f}ms (net={net_m:6.2f}, log={log_m:5.2f}) | "
                    f"t_pred={pred_m:5.2f}ms | t_total={tot_m:7.2f}ms | RSS={payload['peak_rss_kb']/1000:.1f}MB",
                    flush=True,
                )

    df_win = pd.DataFrame(all_window_rows)
    df_sum = pd.DataFrame(summary_rows)

    # Tính % tiết kiệm t_extract và t_total so với Full trên cùng (scenario, profile)
    full_ref = df_sum[df_sum["method"] == "Full"].set_index(["scenario", "profile"])
    ext_sav, tot_sav = [], []
    for _, row in df_sum.iterrows():
        ref = full_ref.loc[(row["scenario"], row["profile"])]
        ext_sav.append(round(100.0 * (1.0 - row["t_extract_med_ms"] / max(ref["t_extract_med_ms"], 1e-6)), 1))
        tot_sav.append(round(100.0 * (1.0 - row["t_total_med_ms"] / max(ref["t_total_med_ms"], 1e-6)), 1))
    df_sum["t_extract_saving_pct"] = ext_sav
    df_sum["t_total_saving_pct"] = tot_sav

    out_sum = os.path.join(OUT_DIR, "end_to_end_real_pcap_summary.csv")
    out_win = os.path.join(OUT_DIR, "end_to_end_real_pcap_per_window.csv")
    df_sum.to_csv(out_sum, index=False)
    df_win.to_csv(out_win, index=False)
    print(f"\n[HOÀN TẤT] Đã lưu bảng tổng hợp tại: {out_sum}")
    print(df_sum[["scenario", "profile", "method", "k", "t_extract_med_ms", "t_pred_med_ms", "t_total_med_ms", "t_total_saving_pct", "extract_share_pct", "peak_rss_mb"]].to_string(index=False))

    # Vẽ biểu đồ trực quan E1 End-to-End t_total (Full vs Delta vs Knee vs LGBM_Imp)
    sub_e1 = df_sum[(df_sum["profile"] == "E1") & (df_sum["method"].isin(["Full", "NSGA2_Delta", "NSGA2_Knee", "LGBM_Imp"]))].copy()
    sc_order = ["benign", "web", "bruteforce", "recon", "dos"]
    m_order = ["Full", "NSGA2_Delta", "NSGA2_Knee", "LGBM_Imp"]
    m_lbls = {"Full": "Full (k=71)", "NSGA2_Delta": "NSGA-II Delta (k=17)", "NSGA2_Knee": "NSGA-II Knee (k=13)", "LGBM_Imp": "LGBM Imp (k=17)"}
    m_cols = {"Full": "#2b5c8f", "NSGA2_Delta": "#e7298a", "NSGA2_Knee": "#1b9e77", "LGBM_Imp": "#d95f02"}

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)
    # Panel (a): t_total trên E1 theo 5 kịch bản (thang log để thấy rõ từ benign đến DoS flood)
    ax = axes[0]
    x = np.arange(len(sc_order))
    w = 0.2
    for i, m in enumerate(m_order):
        vals = [float(sub_e1[(sub_e1["scenario"] == sc) & (sub_e1["method"] == m)].iloc[0]["t_total_med_ms"]) for sc in sc_order]
        ax.bar(x + (i - 1.5) * w, vals, w, label=m_lbls[m], color=m_cols[m], edgecolor="black", alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{sc}\n({int(win_pkls[sc]['median_pkts']):,} pkts)" for sc in sc_order], fontsize=8.5)
    ax.set_ylabel("Tổng độ trễ End-to-End t_total (ms, thang log)")
    ax.set_title("(a) Tổng độ trễ IDS (t_extract + t_pred) trên E1 (1 vCPU, 512 MB)", fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35, axis="y")
    ax.legend(fontsize=8.2)

    # Panel (b): Tỷ lệ tiết kiệm t_total (%) so với Full (71 cột) trên E1
    ax2 = axes[1]
    for i, m in enumerate(["NSGA2_Delta", "NSGA2_Knee", "LGBM_Imp"]):
        savs = [float(sub_e1[(sub_e1["scenario"] == sc) & (sub_e1["method"] == m)].iloc[0]["t_total_saving_pct"]) for sc in sc_order]
        bars = ax2.bar(x + (i - 1) * 0.25, savs, 0.25, label=m_lbls[m], color=m_cols[m], edgecolor="black", alpha=0.9)
        for b, sv in zip(bars, savs):
            ax2.text(b.get_x() + b.get_width() / 2.0, b.get_height() + 1.0, f"{sv:.1f}%", ha="center", va="bottom", fontsize=7.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels([sc for sc in sc_order], fontsize=9)
    ax2.set_ylabel("Mức giảm tổng độ trễ t_total so với Full (%)")
    ax2.set_title("(b) Hiệu quả tiết kiệm tổng độ trễ End-to-End trên E1 (%)", fontweight="bold")
    ax2.set_ylim(0, max(75, sub_e1["t_total_saving_pct"].max() + 12))
    ax2.grid(True, linestyle="--", alpha=0.35, axis="y")
    ax2.legend(fontsize=8.5)

    plt.tight_layout()
    fig_path = os.path.join(OUT_DIR, "fig_end_to_end_t_total.png")
    plt.savefig(fig_path)
    plt.close()
    print(f"  -> Đã lưu biểu đồ End-to-End: {fig_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--model_txt")
    ap.add_argument("--feats_json")
    ap.add_argument("--win_pkl")
    ap.add_argument("--repeats", type=int, default=5)
    args = ap.parse_args()

    if args.worker:
        run_worker(args.model_txt, args.feats_json, args.win_pkl, repeats=args.repeats)
    else:
        run_controller()


if __name__ == "__main__":
    main()
