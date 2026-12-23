# Agent Data Studio: hướng dẫn dùng

**[Tiếng Việt](GUIDE.vi.md) · [English](GUIDE.md)**

## Khi nào dùng

Phân tích dữ liệu cùng agent AI: xem nguồn CSV hay Excel, hỏi câu hỏi nghiệp vụ, thiết kế mô hình dữ liệu, dựng báo cáo Power BI. Chỉ việc trên Power BI Desktop mới cần Desktop, và cần Windows.

## Bắt đầu

1. Cài theo [INSTALL.md](INSTALL.md) (hoặc dán câu lệnh cài trong [README](README.vi.md) vào ứng dụng AI).
2. Khởi động lại ứng dụng trong thư mục repo.
3. Thử mẫu: nhờ agent đọc `samples/sales-demo.csv`, kiểm chất lượng dữ liệu và tính doanh thu theo tháng.

Hướng dẫn từng bước cho người mới: [START-HERE.md](START-HERE.md).

## Nhờ việc gì

| Bạn cần | Hãy nhờ |
|---|---|
| Hiểu nguồn dữ liệu và nhu cầu | khảo sát dữ liệu (data discovery) |
| Dữ liệu mẫu để trình diễn | tạo dữ liệu giả (mockup) |
| Bảng, quan hệ, DAX | mô hình Power BI |
| Bố cục trang và biểu đồ | thiết kế rồi dựng báo cáo |
| Kiểm số hoặc rà báo cáo có sẵn | phân tích hoặc review |
| Đưa lên Microsoft Fabric | publish (xác nhận với bạn từng bước; chưa chạy thử trên workspace Fabric thật) |

## Dữ liệu của bạn

Truy vấn có giới hạn số dòng, chính sách DAX và sổ kiểm toán. Chúng giảm nguy cơ lộ do vô ý; quyền truy cập dữ liệu vẫn là trách nhiệm của bạn. Không đưa dữ liệu cá nhân hay mật khẩu vào Git.

## Thư mục được tạo khi cài

Trình cài chuẩn bị trạm `workspaces/` gồm `projects/`, `knowledge/`, `outputs/`, `state/` và cấu hình cục bộ. Git bỏ qua cả thư mục. Muốn dùng trạm ở nơi khác, đặt `ADS_DATA` trước khi cài. Có OpcOS thì trạm được tìm qua `OPCOS_WORKSPACES` và `workspace.station.json`.
