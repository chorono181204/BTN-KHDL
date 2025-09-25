
## BDS123 Crawler & Data Pipeline

### Giới thiệu
Pipeline thu thập dữ liệu căn hộ từ `bds123.vn` bằng Selenium đa luồng, làm sạch dữ liệu, chuẩn hoá/thang hoá và giảm chiều bằng PCA.

### Cấu trúc dự án
```
BTN-KHDL/
  config.py                # Cấu hình crawler
  crawler.py               # Trình thu thập dữ liệu đa luồng (Selenium)
  data_cleaning.py         # Làm sạch + chuẩn hoá giá về triệu/m2, xử lý ngoại lai
  data_standardization.py  # Chuẩn hoá Z-score và Min-Max
  data_reduction.py        # Giảm chiều với PCA, vẽ biểu đồ
  requirements.txt         # Thư viện Python
  data.csv                 # Dữ liệu thô sau crawl (CSV)
  data_cleaned.csv         # Dữ liệu đã làm sạch, có price_per_m2
  data_standardized.csv    # Dữ liệu sau chuẩn hoá/thang hoá
  data_reduced.csv         # Dữ liệu sau PCA (PC1, PC2, PC3,...)
```

### Yêu cầu hệ thống
- Python 3.10+
- Google Chrome

### Cài đặt thư viện
```bash
pip install -r requirements.txt
```

### Cấu hình
Chỉnh trong `config.py`:
```python
MAX_PAGES = 50           # Số trang tối đa crawl
PAGE_DELAY_MIN = 2       # Delay ngẫu nhiên giữa các trang (giây)
PAGE_DELAY_MAX = 4
PAGE_LOAD_WAIT = 10      # Thời gian chờ load trang (giây)
CSV_FILENAME = 'data.csv'
JSON_FILENAME = 'data.json'
BASE_URL = "https://bds123.vn/ban-can-ho-chung-cu.html"
```

### 1) Crawl dữ liệu (đa luồng)
Sinh dữ liệu `data.csv` (và `data.json` nếu bật lưu JSON):
```bash
python crawler.py
```

Ghi chú:
- Trình điều khiển ChromeDriver được tải tự động qua `webdriver-manager`.
- Mỗi luồng có driver riêng; có khoá `Lock` bảo vệ ghi kết quả dùng chung.

### 2) Làm sạch dữ liệu và chuẩn hoá giá về triệu/m²
Sinh `data_cleaned.csv`, xử lý thiếu, chuyển đổi số, chuẩn hoá toàn bộ giá về triệu/m², phát hiện/khử ngoại lai (IQR), vẽ boxplot:
```bash
python data_cleaning.py
```
Kết quả chính:
- Cột `price_per_m2`: giá theo triệu/m² (chuẩn hoá từ cả giá tổng và giá/m²).
- Ảnh `outliers_boxplot.png`.

### 3) Chuẩn hoá dữ liệu (Z-score, Min-Max)
Sinh `data_standardized.csv` với các cột bổ sung `*_zscore`, `*_minmax`:
```bash
python data_standardization.py
```
Chuẩn hoá trên các cột số (nếu tồn tại): `area_numeric`, `price_per_m2`, `bedrooms_numeric`, `bathrooms_numeric`.

### 4) Giảm chiều dữ liệu bằng PCA
Sinh `data_reduced.csv` với các thành phần chính `PC1`, `PC2`, `PC3`, ... và tạo biểu đồ:
```bash
python data_reduction.py
```
Tạo các file hình:
- `pca_variance_analysis.png`: phương sai giải thích theo thành phần + tích luỹ.
- `pca_2d_projection.png`: chiếu 2D theo PC1–PC2.
- `pca_loadings_heatmap.png`: ma trận tải thành phần (loadings).

### Dòng dữ liệu (Data Flow)
1. `crawler.py` → `data.csv`
2. `data_cleaning.py` → `data_cleaned.csv` (+ `outliers_boxplot.png`)
3. `data_standardization.py` → `data_standardized.csv`
4. `data_reduction.py` → `data_reduced.csv` (+ hình PCA)

### Lưu ý dữ liệu
- Giá được chuẩn hoá về đơn vị triệu/m² trong `price_per_m2`.
- Một số hàng có thể bị loại/cap khi xử lý ngoại lai bằng IQR.

### Khắc phục lỗi thường gặp
- Không tìm thấy ChromeDriver hoặc lỗi WinError 193: đảm bảo Chrome được cài đặt; `webdriver-manager` sẽ tải đúng phiên bản. Nếu vẫn lỗi, xoá cache driver của `webdriver-manager` và chạy lại.
- Cloudflare hoặc trang tải chậm: tăng `PAGE_LOAD_WAIT`, giảm số luồng nếu cần; giữ `PAGE_DELAY_MIN/MAX` để tránh giới hạn.
- Thiếu cột số khi chuẩn hoá: chạy `data_cleaning.py` trước để sinh `area_numeric`, `price_per_m2`, ...

### Giấy phép
Sử dụng cho mục đích học tập/nghiên cứu. Tôn trọng điều khoản của trang nguồn khi thu thập dữ liệu.


