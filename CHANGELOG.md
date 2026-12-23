# Changelog

## 0.11.1 — 2026-12-21 — Đồng bộ khuôn trạm

- Đồng bộ khuôn `scripts/station_resolve.py` từ create-repo (OpcOS SPR-232): `--help` không vỡ khi console không UTF-8; `studio.local.json#station` nhận đường tương đối (giải theo gốc repo) và `~`; API trong tiến trình có `ignore_station_env`.

## 0.11.0 — 2026-12-20 — Trạm basic đổi tên thành `workspaces/`

- Chế độ basic (cài riêng, không chọn trạm) lưu ở `workspaces/` trong checkout, cùng tên với các repo OpcOS khác; trước đây là `workspace/`.
- `install.ps1` đổi tên `workspace/` cũ thành `workspaces/` một lần (không chép, không xoá); có cả hai thì cảnh báo, không tự gộp. Còn tên cũ mà chưa cài lại thì engine dừng và nhắc chạy installer, không tạo trạm rỗng bên cạnh.
- `doctor.ps1` báo WARN khi còn `workspace/`. Git, đóng gói và cập nhật vẫn chặn cả hai tên.
- Cài cùng OpcOS không đổi: trạm vẫn là `<OPCOS_WORKSPACES>/_STUDIOS/agent-data-studio`.

## 0.10.1 — 2026-12-16 — Tài liệu agent khớp trạm v2

- `AGENTS.md` mục 0, mục cài đặt và mục 4b nêu đúng thứ tự chọn trạm v2: `ADS_DATA`, liên kết `.ads-binding.json`, rồi `scripts/station_resolve.py root` (`WS_AGENT_DATA_STUDIO`, cấu hình cục bộ, trạm OpcOS) và `workspace/` ở chế độ basic. Mã không đổi (RQ-851).

## 0.10.0 — 2026-12-16 — Hợp đồng trạm v2

- `workspace.station.json` dùng hợp đồng trạm v2, khai các thư mục chức năng và giữ `workspace/` cho chế độ basic.
- Engine và điểm vào PowerShell dùng `scripts/station_resolve.py root` để chọn trạm khi chưa có lựa chọn ưu tiên.
  `ADS_DATA` là biến cũ còn nhận và vẫn được kiểm tra với liên kết trạm đã lưu.
- Máy có OpcOS, chưa có liên kết trạm và chưa đặt `ADS_DATA` nay dùng trạm `_STUDIOS/agent-data-studio` thay vì `workspace/` của checkout. Để tiếp tục dùng dữ liệu cũ, đặt `ADS_DATA` tới thư mục đó hoặc chạy bộ cài để xác nhận trạm đang chứa dữ liệu.
- RQ-787: bộ kiểm thử chuyển bộ nhớ đệm phân tích mô-đun của PowerShell vào thư mục tạm của pytest.

## 0.9.0 — 2026-11-30 — Skill chỉ ở một nơi, đọc qua plugin

- **Đổi cách host thấy skill:** gỡ adapter `.claude/skills/` và `.agents/skills/`; skill chỉ nằm ở `skills/` và
  Claude Code, Codex, Antigravity đọc qua plugin đã cài. Mở repo mà chưa cài plugin thì host không thấy skill —
  cài theo `INSTALL.md` mục «Cài skill qua plugin». Mở repo khi đã cài plugin hết thấy mỗi skill hai lần.
- Lệnh `/pbi-*` chỉ Claude nạp từ plugin; Codex và Antigravity đi qua skill `pbi-knowledge`.
- `install.ps1 -Only plugin` và bước 4/4 kiểm skill trong repo thay cho kiểm adapter; `doctor.ps1` có mục `skills`
  thay mục `adapter`, báo FAIL khi còn thư mục skill thứ hai. Bỏ `scripts/build_host_adapters.py`.
- Cập nhật về sau: `git pull` chưa đủ, phải cập nhật plugin (lệnh ở `INSTALL.md`).

## 0.8.1 — 2026-11-08

- **Venv MCP ở runtime OpcOS** (SPR-61 TK7): `runtime/mcp`, giải phóng khi gỡ; khoá powerbi sinh lại.



- Dời `CLAUDE.md` ở gốc sang `.claude/CLAUDE.md` chứa dòng `@../AGENTS.md`: `claude plugin validate --strict`
  đỏ khi plugin có `CLAUDE.md` gốc («not loaded as project context»); `@import` tính đường từ file chứa nó,
  nên luật `AGENTS.md` nay được nạp thật khi mở phiên trong repo. `pack.ps1` và `tests/test_no_leak.py` bỏ
  `CLAUDE.md` khỏi danh sách file gốc được phép; `AGENTS.md`, trang kiến trúc nêu đường mới.

## 0.8.0 — 2026-10-26 — Mở rộng tài liệu tham khảo cho kết nối nguồn, tư vấn và triển khai

- Tài liệu tham khảo mới trong `references/kpim/`: `db-source-access` (kết nối và truy vấn nguồn cơ sở
  dữ liệu), `consulting-method` (phương pháp tư vấn dữ liệu), `kpi-by-industry` (KPI theo ngành),
  `environments-and-embedding` (môi trường triển khai và nhúng báo cáo).
- Bổ sung `dax-best-practices` và `review-checklist`; cập nhật mô tả các skill `data-discovery`,
  `pbi-analysis`, `pbi-model`, `pbi-publish` để trỏ tới các tài liệu trên.
- `NOTICE.md` ghi công tác giả cho phần tài liệu được viết lại từ bộ skill nội bộ.
- Bản sinh adapter các host được tạo lại theo mô tả skill mới.

## 0.7.1 — 2026-09-27 — Cài bằng một prompt cho mọi AI agent

- `INSTALL.md` mới ở gốc repo: hướng dẫn cài dành cho AI agent. Một prompt copy-dán dùng chung
  cho Codex, Claude Code, Claude Desktop và Google Antigravity; agent tự kiểm tra máy, hỏi trước
  khi cài phần mềm hoặc cần quyền admin, cài, chạy doctor, kiểm bằng bài mẫu CSV và báo lại.
- Hỗ trợ Python 3.11–3.14 (`pythonnet` 3.1.0); bộ cài báo rõ khi Python nằm ngoài khoảng này.
- `doctor.ps1 -Preflight` kiểm tiên quyết (PowerShell, ExecutionPolicy, Git, Python, ADOMD.NET,
  Node, Azure CLI) ngay sau khi clone, trước khi cài.
- Claude Desktop (tab chat) được đăng ký bằng `-Hosts claude-desktop`, chỉ có 16 công cụ MCP.
- Bộ cài, doctor và engine dò ADOMD.NET theo cùng một danh sách, tôn trọng `ADOMD_LIB_DIR`.
- Tài liệu và website cài đặt viết chung cho mọi host: bảng "Chuẩn bị máy" với gói `winget`,
  script chạy bằng `-ExecutionPolicy Bypass` theo tiến trình, không đổi chính sách máy.
- Test mới giữ prompt đồng bộ giữa `INSTALL.md`, README, START-HERE và website, và giữ version
  thống nhất giữa các manifest.
- Sửa lỗi: cài lại trên checkout đã có `.venv` từng treo chờ bàn phím; nay chạy thẳng.
- Sửa lỗi: `powershell -File install.ps1 -Hosts a,b` từng không đăng ký host nào mà vẫn báo hoàn
  tất; nay bộ cài tách dấu phẩy và từ chối tên host lạ trước khi ghi. `doctor.ps1` và
  `uninstall.ps1` gọi qua `-File` vẫn nhận mỗi lần một host.
- `doctor.ps1` báo `WARN` ở dòng `driver` khi có module ADOMD cho Python nhưng không thấy DLL
  ADOMD.NET. `ADOMD_LIB_DIR` trong `config.env` viết không bọc nháy kép.
- **Nâng cấp từ 0.7.0:** `requirements.txt` đổi (`pythonnet` 3.1.0) nên `update.ps1 -Apply` sẽ
  từ chối áp tự động. Đóng các host, chạy `git pull`, rồi chạy lại `install.ps1` với `-Hosts` như
  lúc cài; pip tự nâng thư viện trong `.venv`. Muốn thêm Claude Desktop thì thêm `claude-desktop`
  vào `-Hosts`.

## 0.7.0 — 2026-09-27 — Agent Data Studio chạy từ checkout

- Sản phẩm mang tên Agent Data Studio. Chạy thẳng từ checkout; dữ liệu, cấu hình và tri thức
  nằm ở trạm dữ liệu: `workspace/` trong repo (basic) hoặc thư mục riêng qua `ADS_DATA`.
- Bộ cài, `doctor.ps1`, `update.ps1` và `uninstall.ps1` mới. `doctor.ps1 -ProbeDesktop` kiểm
  kết nối Power BI Desktop; `update.ps1` chỉ áp bản mới khi khớp SHA đầy đủ (`-ExpectedCommit`).
- Adapter skill cho Claude Code, Codex và Antigravity, sinh từ `skills/` gốc của repo.
- MCP đăng ký ở cấu hình người dùng của host: mỗi máy trỏ một checkout, dùng chung một server.
- `ADOMD_LIB_DIR` là nguồn ADOMD.NET duy nhất khi được đặt; thiếu ADOMD.NET thì công cụ báo rõ.
- Asset mẫu của KPIM chia sẻ cho cộng đồng tham khảo, ghi nguồn trong `NOTICE.md`; website mới.

## 2026-09-26 — Hướng dẫn làm việc theo source và trạm dữ liệu

Hướng dẫn agent của repo được cập nhật cho chế độ basic `workspace/` và trạm riêng qua
`ADS_DATA`. Skill, script và engine lấy từ source repo; cấu hình host chỉ kết nối tới
source được chọn. Bản sửa đồng bộ với [hướng dẫn bắt đầu](https://github.com/OPC-VN/agent-data-studio/blob/main/START-HERE.md) và chưa
phải thông báo phát hành hay xác nhận hỗ trợ mọi host.
