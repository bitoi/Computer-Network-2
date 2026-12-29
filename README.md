# Mô phỏng Pure ALOHA, Slotted ALOHA và CSMA/CD trong OMNeT++ 6.4.0 (Backoff ON)

Dự án mô phỏng sự kiện rời rạc (Discrete-Event Simulation) trên **OMNeT++ 6.4.0** cho ba giao thức MAC **đều bật cơ chế Backoff thật + hàng đợi FIFO (`queueCapacity = 10` khung/node)**:
1. **Pure ALOHA** (`ACK Timeout + Random Exponential Backoff`, `maxBackoffExp = 4`, tối đa 15 lần thử lại, không nghe kênh)
2. **Slotted ALOHA** (đồng bộ khe `slotDuration = 1.02 ms`, `ACK Timeout + Backoff` căn biên khe thời gian, `maxBackoffExp = 4`, tối đa 15 lần thử lại)
3. **CSMA/CD trên Bus vật lý tuyến tính 30 km** ($v = 2 \times 10^8\text{ m/s}$, $\tau_{ij} = |x_i - x_j|/v$, $\tau_{\max} = 0.15\text{ ms}$, `JAM = 0.20 ms`, **IEEE 802.3 Truncated BEB** với `slotTime = 0.30 ms`, `maxBackoffExp = 10`, hủy ở lần va chạm thứ 16)

## Cấu trúc thư mục

- `src/`: Mã nguồn OMNeT++ (NED, `.msg`, C++)
  - `MacFrame.msg`: Bản tin tín hiệu (`DATA_START`, `DATA_END`, `JAM_START`, `JAM_END`, `ACK`).
  - `SharedChannel.*`: Kênh truyền chia sẻ, hỗ trợ cả trễ cố định lẫn Bus vật lý tuyến tính $\tau_{ij} = |x_i - x_j|/v$, gửi `ACK`, ghi scalar & trace CSV.
  - `AlohaHost.*`: Trạm Pure ALOHA (`slotDuration = 0s`) và Slotted ALOHA (`slotDuration > 0s`, trạng thái `WAITING_SLOT`), luôn bật `useBackoff = true`.
  - `CsmaCdHost.*`: Trạm CSMA/CD 1-persistent với Carrier Sense, Collision Detection, `JAM`, khoảng nghỉ chuẩn IEEE 802.3 **`IFG = 96 µs`**, và IEEE 802.3 Truncated BEB (`useBackoff = true`, `FIFO = 10`).
  - `PureAlohaNetwork.ned`, `SlottedAlohaNetwork.ned`, `CsmaCdNetwork.ned`: Định nghĩa ba mô hình mạng.
- `simulations/omnetpp.ini`: Các cấu hình **Backoff ON** (3 Demo Qtenv 10 node + 3 Main Sweep 80 node + 3 Multi-N Sweep $N \in \{5, 10, 20, 40\}$).
- `scripts/run_all.ps1`: Tự động biên dịch (`clang64`), chạy 6 kịch bản sweep và vẽ đồ thị.
- `scripts/plot_results.py`: Đọc `.sca`, xuất `figures/summary_data.csv` và 3 đồ thị 300 DPI:
  - `figures/throughput_S_vs_G.png`: Đồ thị chung của cả 3 giao thức (`N = 80`).
  - `figures/throughput_compare_N.png`: So sánh theo số node $N \in \{5, 10, 20, 40, 80\}$ cho cả 3 giao thức.
  - `figures/throughput_10nodes.png`: Đồ thị chung của cả 3 giao thức (`N = 10`).

## Cách chạy

### 1. Chạy tự động toàn bộ (build + sweep + vẽ đồ thị)
```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_all.ps1
```

### 2. Xem trực quan bằng OMNeT++ Qtenv (10 node)
```bash
./csmacd_aloha.exe -u Qtenv -n src:simulations -f simulations/omnetpp.ini -c PureAloha_Demo
./csmacd_aloha.exe -u Qtenv -n src:simulations -f simulations/omnetpp.ini -c SlottedAloha_Demo
./csmacd_aloha.exe -u Qtenv -n src:simulations -f simulations/omnetpp.ini -c CsmaCd_Demo
```
