# Survey Analyzer (Hướng dẫn tiếng Việt)

Công cụ tương tác chạy trên terminal để phân tích khảo sát từ file Excel (.xlsx/.xls).

Tính năng chính:
- Chọn file Excel bằng hộp thoại hoặc nhập đường dẫn
- Chọn sheet để phân tích (mặc định sheet đầu)
- Hiển thị tổng quan dữ liệu: số dòng/cột, tên cột, kiểu dữ liệu (numeric/categorical/text), missing
- Chọn cột bằng số thứ tự, khoảng, hoặc một phần tên cột
- Xử lý câu trả lời nhiều lựa chọn (comma/semicolon/|) và "explode" để đếm đúng
- Chế độ:
  - Phân tích đơn (univariate): bar/pie/line + hiển thị % trên biểu đồ
  - So sánh song song (side-by-side): subplots cho từng câu hỏi
  - Phân tích gộp có ý nghĩa (bivariate/multivariate): stacked % hoặc grouped bar (khi phù hợp)
  - So sánh theo nhóm (crosstab) với % và biểu đồ
- Mỗi biểu đồ đi kèm file `.txt` tóm tắt số liệu chính và nhận xét ngắn (tiếng Anh B1-B2)
- Xuất biểu đồ vào thư mục `plots/` và báo cáo vào `reports/`

Yêu cầu:
- Python 3.8+
- pandas, matplotlib, seaborn, openpyxl

Cài đặt:
```
pip install pandas matplotlib seaborn openpyxl
```

Cách dùng:
1. Mở terminal
2. Chạy: `python Survey.py`
3. Chọn file Excel và sheet
4. Chọn một chế độ phân tích theo hướng dẫn trên màn hình

Ghi chú quan trọng:
- Chương trình cố gắng gợi ý khi nào "gộp" các câu hỏi là hợp lý. Luật này là heuristic; người dùng nên kiểm tra và xác nhận.
- Nếu xuất hiện cảnh báo, hãy đọc lý do trước khi tiếp tục.

Liên hệ:
- Đây là công cụ học thuật phù hợp cho sinh viên và phân tích khảo sát học thuật (BTEC/Đại học).