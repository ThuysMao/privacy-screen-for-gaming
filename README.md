<div align="center">

# 🛡 PrivacyShield (Privacy Screen for Gaming)

**Ứng dụng che màn hình chống camera soi & nhìn trộm trên Windows 10/11**

Xây dựng bằng **Python + PyQt6 + Win32 API**, đi kèm bảng điều khiển riêng biệt, 5 chế độ phân bố độ đậm nhạt, họa tiết moiré chống camera, khe sáng Spotlight 60 FPS và phím tắt toàn cầu siêu nhạy.

![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D4?style=flat-square&logo=windows)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![UI](https://img.shields.io/badge/GUI-PyQt6-41CD52?style=flat-square&logo=qt&logoColor=white)
![Version](https://img.shields.io/badge/Release-v2.0.1-0D9488?style=flat-square)
![Architecture](https://img.shields.io/badge/Single--Instance-Win32%20HotKey-1E293B?style=flat-square)

[Tải bản .exe (Releases)](https://github.com/ThuysMao/privacy-screen-for-gaming/releases) · [Tính năng](#-tính-năng-nổi-bật) · [Cài đặt & Chạy](#-cài-đặt--chạy) · [Phím tắt](#-phím-tắt-toàn-cầu-mặc-định) · [Đóng gói .exe](#-đóng-gói-thành-file-exe)

</div>

---

## 🎯 Vấn đề & Giải pháp

Khi làm việc, học tập hoặc giải trí ở văn phòng / không gian công cộng có camera an ninh đặt cao hoặc người ngồi bên cạnh, độ sáng và tương phản cao của màn hình khiến nội dung rất dễ bị nhìn thấy từ xa.

**PrivacyShield v2.0** nâng cấp toàn diện từ bản `DarkOverlay` (Tkinter đơn giản) sang ứng dụng desktop chuyên nghiệp bằng **PyQt6**:
- Mở ứng dụng là mở **bảng điều khiển riêng** — **KHÔNG tự động che đen màn hình** cho đến khi bạn chủ động bật (`auto_enable_on_start: false`).
- Cho phép tinh chỉnh **độ đậm nhạt theo gradient & đường cong Gamma**, kết hợp **họa tiết moiré / micro-grid / hạt nhiễu** giúp mắt ngồi sát vẫn đọc rõ trong khi camera góc xa bị tối và vỡ nét.
- Hỗ trợ **Single-Instance** (không bao giờ mở trùng 2 bản tranh chấp phím tắt `Ctrl + Alt + B`).

---

## ✨ Tính năng nổi bật

### 1. Bảng điều khiển riêng biệt (PyQt6 Dark Theme)
- **4 tab gọn gàng**: *Lớp phủ & Màn hình*, *Chống camera & Spotlight*, *Vùng tùy chỉnh*, *Phím tắt & Hệ thống*.
- **Live Preview tương tác**: di chuột ngay trong khung xem trước để thử kích thước và độ mềm của Spotlight trước khi bật lên màn hình thật.
- **6 Preset 1-click**:
  - `Văn phòng nhẹ`: phủ đều `42%` + lưới caro siêu mảnh.
  - `Chống camera mạnh`: nhạt giữa `40%` → đậm rìa `86%` + vân moiré chéo + khe đọc ngang theo chuột.
  - `Che nửa trên`: chuyển đậm từ trên `88%` xuống dưới `22%` để che thanh tab/URL trước camera treo cao.
  - `Spotlight`: che tối `82%`, chỉ mở rõ hộp bo góc mềm quanh con trỏ chuột.
  - `Giảm tương phản`: phủ xám trung tính `#55575c` + hạt nhiễu tĩnh nhẹ.
  - `Che vùng riêng`: chỉ phủ tối các khu vực tùy chỉnh bạn chọn.
- **Thanh điều khiển nổi (Floating Mini Bar)** kéo thả tự do, tích hợp nút `−` / `+` và **lăn chuột** để chỉnh độ đậm nhanh.
- **System Tray** đổi màu icon theo trạng thái (*Xám*: tắt · *Xanh ngọc*: đang che · *Vàng*: đang chỉnh vùng) kèm menu *Độ đậm nhanh* (`20%–92%`).
- **OSD Toast xuyên chuột**: hiển thị nhãn trạng thái thoáng qua khi bạn dùng phím tắt tăng/giảm độ đậm, bật/tắt lớp phủ hoặc Spotlight.

### 2. Độ đậm nhạt nâng cao (0% – 100%)
- Mở rộng dải chỉnh từ **`0%`** (chỉ giữ họa tiết lưới chống camera, không phủ màu) đến **`100%`** (che đen đặc tức thì).
- **5 chế độ phân bố độ đậm nhạt (`opacity_mode`)**:
  - *Phủ đều toàn bộ màn hình*
  - *Chuyển đậm trên → dưới*
  - *Chuyển đậm trái → phải*
  - *Nhạt giữa, đậm dần ra rìa* (kiểu kính chống nhìn trộm quang học)
  - *Đậm giữa, nhạt dần ra rìa*
- Tinh chỉnh chi tiết: **độ đậm điểm cuối / rìa**, **đường cong chuyển sắc (Gamma `0.40 – 3.00`)**, **vị trí chuyển tiếp (`15% – 85%`)**, **đảo chiều gradient**, **bước chỉnh (`±1% / ±2% / ±5% / ±10%`)**, **hàng mức nhanh (`20%–92%`)** và **thanh xem nhanh phân bố trực tiếp**.
- **Hiệu ứng chuyển mượt `Fade`** khi bật/tắt lớp phủ để đỡ chói mắt.

### 3. Chống camera soi, Spotlight 60 FPS & Tối ưu hiệu năng
- **6 kiểu họa tiết chống camera**: *Vân moiré chéo*, *Lưới caro siêu mảnh*, *Đường sọc ngang*, *Đường sọc dọc*, *Ma trận chấm xen kẽ*, *Hạt nhiễu tĩnh nhẹ*, kết hợp **tông màu phủ** (đen tuyền, xám than, xám giảm tương phản `#55575c`, xanh đêm, hổ phách dịu mắt, xanh rêu tối, hoặc màu tùy chọn) và **Vignette tối 4 góc**.
- **Spotlight theo chuột (60 FPS)**: *Hộp chữ nhật bo góc*, *Hình tròn*, *Khe ngang đọc sách*, *Khe dọc*, tùy chỉnh kích thước và độ mềm viền (*feather*).
- **Tối ưu `dirty-rect` + cache nền tĩnh**: chỉ vẽ lại đúng vùng chữ nhật nhỏ quanh con trỏ chuột (~8.6% diện tích màn hình 1920×1080), tự bỏ qua các màn hình phụ không chứa chuột — nhanh hơn **~5×–7×** so với vẽ lại toàn màn hình mỗi frame.
  - Benchmark thực tế 60 frame Spotlight (1920×1080, software raster): `57.5 ms` (`< 1 ms/frame`) so với `296.1 ms` khi vẽ full frame (`5.1×` nhanh hơn; lần đo cold-run đạt `128.8 ms` vs `867.3 ms`, `6.7×` nhanh hơn).

### 4. Đa màn hình, Vùng tùy chỉnh & Bảo mật giao diện
- **Chế độ che**: *Toàn màn hình* (đa màn hình / màn hình chính / từng màn hình cụ thể), *Chỉ che vùng tùy chỉnh*, hoặc *Che ngược (`invert_region` — tối toàn bộ trừ khung sáng cố định)*.
- **Quản lý nhiều vùng độc lập**: kéo thả & resize 4 góc/cạnh trực tiếp trên màn hình khi mở khóa, **cuộn chuột chỉnh độ đậm riêng**, hoặc **lấy nhanh khung hình theo cửa sổ Windows đang mở**.
- **Chuột xuyên thấu (`click-through`)** bằng Win32 `WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE` — thao tác chuột/bàn phím bình thường với ứng dụng bên dưới.
- **Tự cập nhật khi cắm/rút màn hình phụ** (`screenAdded` / `screenRemoved`).
- **Tùy chọn `WDA_EXCLUDEFROMCAPTURE`**: ẩn cửa sổ điều khiển, thanh nổi Mini Bar và OSD Toast khỏi ảnh chụp/chia sẻ màn hình (lớp phủ che tối vẫn hiển thị bình thường).

### 5. Phím tắt toàn cầu ổn định (Win32 `RegisterHotKey`)
- Hoạt động trực tiếp qua message loop Windows `WM_HOTKEY`, không dùng hook bàn phím toàn cục nên nhẹ CPU, không kẹt phím modifier và báo rõ nếu tổ hợp phím bị ứng dụng khác chiếm dụng.
- **Single-Instance (`QLocalServer` / `QLocalSocket`)**: ngăn mở song song hai bản app gây xung đột phím tắt; mở app lần 2 sẽ tự đưa cửa sổ đang chạy lên phía trước.

---

## ⌨️ Phím tắt toàn cầu mặc định

| Thao tác | Phím tắt mặc định |
| --- | --- |
| **Bật / Tắt lớp phủ che màn hình** | `Ctrl + Alt + B` |
| **Khóa / Mở khóa xuyên chuột** (để kéo & chỉnh vùng) | `Ctrl + Alt + L` |
| **Bật / Tắt Spotlight theo chuột** | `Ctrl + Alt + S` |
| **Tăng độ đậm** (theo bước `±1% / ±2% / ±5% / ±10%`) | `Ctrl + Alt + ↑` |
| **Giảm độ đậm** (theo bước đã chọn) | `Ctrl + Alt + ↓` |

*(Có thể thay đổi toàn bộ ngay trong tab **Phím tắt & Hệ thống** bằng cách click vào ô và nhấn tổ hợp phím mới.)*

---

## 🚀 Cài đặt & Chạy

### Cách 1: Tải file `.exe` chạy ngay (khuyến nghị)
1. Truy cập mục [**Releases**](https://github.com/ThuysMao/privacy-screen-for-gaming/releases) và tải **`PrivacyShield.exe`** mới nhất.
2. Đặt file vào một thư mục riêng (ví dụ `C:\Tools\PrivacyShield\`) rồi chạy trực tiếp — không cần cài Python.
3. File `config.json` sẽ được tự động tạo và lưu ngay cạnh `PrivacyShield.exe`.

### Cách 2: Chạy từ mã nguồn
**Yêu cầu:** Windows 10/11, Python 3.10+ (đã kiểm thử với Python 3.14).

```bash
git clone https://github.com/ThuysMao/privacy-screen-for-gaming.git
cd privacy-screen-for-gaming
pip install -r requirements.txt
python app.py
```

*(Tương thích ngược: chạy `python main_windows.py` cũng sẽ khởi động giao diện PrivacyShield mới. Bản macOS cũ vẫn được giữ tại `main.py`.)*

---

## 📦 Đóng gói thành file `.exe`

Chạy trực tiếp script tự động trên Windows:
```bash
build_windows.bat
```
Hoặc đóng gói bằng lệnh PyInstaller:
```bash
python -m PyInstaller --noconfirm --clean PrivacyShield.spec
```
File thực thi độc lập sẽ nằm tại `dist\PrivacyShield.exe` (~35 MB, đã đóng gói đầy đủ PyQt6, `QtNetwork` và SVG icons).

---

## 💡 Gợi ý thiết lập chống camera hiệu quả

| Tình huống | Preset / Thiết lập khuyến nghị |
| --- | --- |
| **Gợi ý tối ưu cho camera xa** | Bấm nút **Áp dụng gợi ý** trong tab *Lớp phủ & Màn hình* (**Đen tuyền `#000000`**, độ đậm **75%–88%** (mặc định **82%**) + **Vignette 50%–65%** (mặc định **58%**)), kết hợp **hạ độ sáng vật lý màn hình (10–25%)** và bật **Dark Mode**. |
| Camera treo cao phía sau | **Che nửa trên** (`vertical_grad` `88% → 22%`), tông `#000000` hoặc `#030406`. |
| Camera góc xa / soi xiên | **Chống camera mạnh** (`edge_to_center` `40% → 86%` + *Vân moiré chéo* `spacing 4–6px` + *Vignette* `50–65%`). |
| Chỉ muốn nhìn 1 dòng chat / đoạn văn | Bật **Spotlight** hình *Khe ngang đọc sách* + độ đậm nền `78–88%`. |
| Màn hình chói trong phòng sáng | Tông **Xám giảm tương phản** (`#55575c`) giúp dịu mắt (lưu ý: ít che bố cục hơn `#000000` đậm `75%–88%`). |
| Chỉ muốn che 1 ứng dụng / góc màn hình | Chế độ **Chỉ che vùng tùy chỉnh** → dùng *Lấy nhanh khung hình theo cửa sổ đang mở* rồi khóa chuột. |

> **Lưu ý thực tế:** Lớp phủ phần mềm chỉ giảm độ tương phản/ánh sáng hiển thị, **không** chặn được góc nhìn quang học như **miếng dán chống nhìn trộm vật lý (privacy filter)**. Hãy tự chụp/quay thử bằng camera điện thoại từ đúng vị trí camera thật để kiểm chứng mức độ hiển thị.

---

## 📁 Cấu trúc dự án

```text
privacy-screen-for-gaming/
├── app.py                        # Entry point chính (Single-Instance + mở Control Panel)
├── main_windows.py               # Launcher tương thích ngược cho bản Windows cũ
├── main.py                       # Bản macOS cũ (Tkinter + AppKit)
├── config.json                   # Cấu hình mẫu (schema v4, tự nâng cấp từ v1/v2/v3)
├── requirements.txt              # PyQt6, PyInstaller
├── PrivacyShield.spec            # Cấu hình đóng gói PyInstaller (kèm SVG assets & QtNetwork)
├── build_windows.bat             # Script cài đặt & build .exe tự động
├── README.md                     # Tài liệu hướng dẫn
└── privacy_shield/
    ├── __init__.py               # Metadata ứng dụng & phiên bản
    ├── config.py                 # AppConfig/RegionConfig dataclass, presets & migration
    ├── win_utils.py              # Win32 API (click-through, display affinity, window enumeration)
    ├── hotkeys.py                # GlobalHotkeyManager dùng RegisterHotKey + WM_HOTKEY
    ├── patterns.py               # Bộ sinh họa tiết chống camera, gradient/gamma & dirty-rect
    ├── overlay.py                # OverlayEngine đa màn hình, Spotlight 60 FPS & fade transition
    ├── mini_bar.py               # Thanh nổi Mini Bar (+ nút −/+ & lăn chuột chỉnh độ đậm)
    ├── osd.py                    # Nhãn OSD Toast xuyên chuột khi bấm phím tắt
    ├── tray.py                   # System Tray icon vector & menu ngữ cảnh
    ├── styles.py                 # Stylesheet Qt6 dark theme
    ├── main_window.py            # Cửa sổ điều khiển 4 tab + Live Preview + Opacity Ramp
    └── assets/
        ├── chevron_down.svg      # Icon mũi tên xuống cho ComboBox/SpinBox
        └── chevron_up.svg        # Icon mũi tên lên cho SpinBox
```

---

## ❓ Câu hỏi thường gặp (Troubleshooting)

- **Phím `Ctrl + Alt + B` báo đang bị ứng dụng khác sử dụng?**  
  Kiểm tra khay hệ thống (System Tray) xem còn bản `PrivacyShield.exe` cũ nào đang chạy ngầm không → chuột phải chọn **Thoát hoàn toàn**, sau đó mở lại bản mới. Hoặc đổi sang tổ hợp phím khác (ví dụ `Ctrl + Alt + P`, `F9`) trong tab **Phím tắt & Hệ thống**.
- **Mở app xong sao không thấy màn hình tối ngay?**  
  Đây là hành vi mặc định để bạn luôn chủ động thiết lập trước. Nhấn **BẬT LỚP PHỦ** hoặc bấm **`Ctrl + Alt + B`** để kích hoạt (có thể bật *Tự bật lớp phủ ngay khi khởi động app* trong tab *Phím tắt & Hệ thống* nếu muốn).
- **Lớp phủ cũ từ bản v1/v2/v3 có bị mất cấu hình không?**  
  Không. Khi khởi chạy, `config.py` tự động nâng cấp cấu hình cũ lên schema **v4** và giữ lại độ đậm, tông màu, họa tiết và danh sách vùng che của bạn (mặc định cũ `Ctrl+Alt+P` sẽ tự chuyển thành `Ctrl+Alt+B`).
- **Tùy chọn `WDA_EXCLUDEFROMCAPTURE` có làm lớp phủ vô hình khi quay màn hình không?**  
  Không. Tùy chọn này **chỉ** áp dụng lên cửa sổ điều khiển, thanh nổi Mini Bar và OSD Toast để tránh lộ công cụ khi chia sẻ/chụp màn hình. Lớp phủ che tối vẫn hiển thị bình thường.

---

## 📝 Changelog

### v2.0.1
- Thêm nút **`Áp dụng gợi ý`** trong tab *Lớp phủ & Màn hình* (`RECOMMENDED_STEALTH`: Đen tuyền `#000000`, độ đậm `82%` trong khoảng `75%–88%`, Vignette `58%` trong khoảng `50%–65%`, moiré đen mảnh).
- Cập nhật nội dung gợi ý và bảng hướng dẫn trong `README.md` thực tế hơn (ưu tiên hạ độ sáng vật lý + Dark Mode + nêu rõ giới hạn phần mềm so với miếng dán chống nhìn trộm vật lý).

### v2.0.0
- Viết lại toàn bộ bằng **PyQt6** với bảng điều khiển 4 tab riêng biệt, **Live Preview** tương tác và **Single-Instance**.
- Bổ sung **5 chế độ độ đậm nhạt** (`0%–100%`), đường cong **Gamma**, lệch tâm, đảo chiều gradient, mức nhanh (`20%–92%`), bước chỉnh tùy biến và thanh xem nhanh phân bố.
- Thêm **6 họa tiết chống camera** (vân moiré chéo, lưới caro, sọc ngang/dọc, ma trận chấm, hạt nhiễu tĩnh) + **Vignette 4 góc**.
- Tối ưu **Spotlight 60 FPS** bằng cache nền tĩnh + `dirty-rect` (nhanh hơn ~5×–7×).
- Bổ sung **Floating Mini Bar** (hỗ trợ lăn chuột), **OSD Toast** xuyên chuột, **System Tray** và **Fade transition**.
- Chuẩn hóa phím tắt toàn cầu **Win32 `RegisterHotKey`** với **`Ctrl + Alt + B`** bật/tắt lớp phủ; gỡ bỏ tính năng Boss Key cũ để ứng dụng gọn nhẹ và tập trung.
- Tự động tương thích & nâng cấp cấu hình từ `v1 / v2 / v3 → v4`.

---

*Lưu ý: Công cụ này được xây dựng như một tiện ích lọc hiển thị và bảo vệ quyền riêng tư phía người dùng cuối. Người dùng tự chịu trách nhiệm về cách sử dụng ứng dụng trong môi trường làm việc.*
