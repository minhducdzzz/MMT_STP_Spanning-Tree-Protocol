# Mô phỏng STP – OMNeT++ 6.x + INET 4.5

## Cấu trúc thư mục

```
stp-simulation/
├── simulations/
│   ├── package.ned       ← khai báo package
│   ├── STPNetwork.ned    ← định nghĩa topology mạng
│   └── omnetpp.ini       ← toàn bộ cấu hình mô phỏng
├── Makefile              ← build từ command line
├── analyze_stp.py        ← phân tích kết quả
└── README.md
```

---

## Sơ đồ mạng và kết quả STP mong đợi

```
       PC1 (192.168.1.10)           PC2 (192.168.1.20)
        │                                    │
    ┌───┴──────────────────────┐    ┌────────┴───────────────┐
    │  SwitchA  priority=4096  │    │  SwitchC  priority=32768│
    │  ★ ROOT BRIDGE ★         │────│                         │
    └───────────────────┬──────┘    └──────────────┬──────────┘
                        │                          │
                        │ (Root Port)              │ (Designated)
                    ┌───┴──────────────────────────┴───┐
                    │  SwitchB       priority=8192      │
                    │  cổng → SwitchC : BLOCKING 🔴    │
                    └───────────────────────────────────┘

Luồng dữ liệu: PC1 → SwitchA → SwitchC → PC2
```

---

## Hướng dẫn cài đặt

### Bước 1 – Cài OMNeT++ 6.x

```bash
# Tải từ https://omnetpp.org/download/
tar -xzf omnetpp-6.x-linux.tgz
cd omnetpp-6.x
. setenv
./configure && make -j$(nproc)
```

### Bước 2 – Cài INET 4.5

```bash
# Trong OMNeT++ IDE: Help → Install Simulation Models → INET 4.5
# Hoặc từ GitHub:
git clone --branch v4.5.0 https://github.com/inet-framework/inet.git inet4.5
cd inet4.5
make makefiles && make -j$(nproc) MODE=release
```

### Bước 3 – Import project vào IDE

1. Mở OMNeT++ IDE
2. **File → Import → General → Existing Projects into Workspace**
3. Chọn thư mục `stp-simulation/`
4. Chuột phải project → **Properties → Project References** → tích `INET`
5. **Project → Build Project** (Ctrl+B)

---

## Cách chạy mô phỏng

### Chạy qua IDE (khuyến nghị – quan sát trực quan)

1. Chuột phải `omnetpp.ini` → **Run As → OMNeT++ Simulation**
2. Chọn config `STP_Visual`
3. Chọn tốc độ: **Normal** hoặc **Fast**
4. Nhấn **Play** ▶

### Chạy từ command line

```bash
cd stp-simulation
make
make run        # mở GUI Qtenv
make run-cmd    # không GUI, lưu log vào results/
```

---

## Hướng dẫn quan sát 4 bước trên màn hình

| Thời gian   | Quan sát trên màn hình                                              |
|-------------|---------------------------------------------------------------------|
| **Giây 0**  | Cả 3 Switch bắn BPDU đồng thời – màn hình đầy gói tin chéo nhau   |
| **Giây 2**  | B và C im lặng, chỉ SwitchA định kỳ bắn BPDU xuống                |
| **Giây 15–30** | Cổng SwitchB–SwitchC đổi màu → BLOCKING (mất chấm xanh)        |
| **Giây 35** | Ping bắt đầu, luồng hình chữ V ngược: PC1→A→C→PC2                 |

### Kiểm tra trạng thái cổng trong log (cửa sổ Events)

Lọc theo từ khóa:
```
SwitchB.*portState
SwitchC.*portState
```

---

## Phân tích kết quả sau khi chạy

```bash
python3 analyze_stp.py
```

Kết quả in ra:
- Trạng thái từng cổng (BLOCKING / FORWARDING)
- Số lượng BPDU gửi/nhận
- RTT Ping và tỉ lệ mất gói
- Tóm tắt 4 bước STP

---

## Cấu hình nâng cao trong omnetpp.ini

| Config          | Mô tả                                          |
|-----------------|------------------------------------------------|
| `STP_Visual`    | Chạy có GUI, quan sát 4 bước (mặc định)        |
| `STP_Batch`     | Chạy không GUI, lấy số liệu nhanh              |
| `STP_LinkFailure` | Ngắt link lúc t=40s → quan sát STP tái hội tụ |

Chọn config trong IDE hoặc:
```bash
./stpsim -c STP_LinkFailure omnetpp.ini
```

---

## Lỗi thường gặp

| Lỗi | Nguyên nhân | Cách sửa |
|-----|-------------|----------|
| `spanningTree: no such module` | INET chưa được link | Kiểm tra Project References → INET |
| `Cannot find EthernetSwitch` | Sai package import | Đảm bảo `import inet.node.ethernet.EthernetSwitch` |
| Ping không qua | STP chưa hội tụ | Tăng `startTime` của PingApp lên 40s |
| Build lỗi `opp_makemake not found` | Chưa cài OMNeT++ | Chạy `. setenv` trong thư mục OMNeT++ |
