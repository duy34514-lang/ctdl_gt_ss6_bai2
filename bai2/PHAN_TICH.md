# Phân tích và thiết kế: dọn danh sách đơn tại chỗ

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
| --- | --- | --- | --- |
| `remove_cancelled(orders)` | `orders`: `list[tuple[str, str]]` | Số đơn đã xóa (`int`); đồng thời sửa `orders` **tại chỗ** chỉ giữ đơn chưa hủy theo đúng thứ tự | List rỗng `[]` → `0`, giữ `[]`; toàn bộ đã hủy → `len(orders)`, `orders` thành `[]`; không đơn nào hủy → `0`; trạng thái có khoảng trắng / hoa thường lẫn lộn (`" cancelled "`, `"Cancelled"`) vẫn xóa đúng |
| `keep_last(orders, k)` | `orders`: `list`, `k`: `int >= 0` | Số đơn cũ đã bỏ (`int`); sửa `orders` **tại chỗ** chỉ giữ `k` đơn cuối cùng | `k >= len(orders)` hoặc `orders == []` → `0` (giữ nguyên); `k == 0` → `len(orders)` (`orders` thành `[]`); `k < 0` hoặc `k` không phải `int` (kể cả `bool`) → ném `ValueError("Số đơn cần giữ phải là số nguyên không âm")` |
| `cleanup_message(orders, k)` | `orders`: `list[tuple[str, str]]`, `k`: `int >= 0` | Dọn đơn đã hủy trước, rồi giữ `k` đơn mới nhất tại chỗ; trả về chuỗi `"Đã xóa <c> đơn hủy, bỏ <d> đơn cũ, còn lại <r> đơn."` | Tương tự các bẫy của `remove_cancelled` và `keep_last` (vì gọi tuần tự hai hàm này trên cùng `orders`) |

## 2. Bản cũ: vì sao bỏ sót, số tham chiếu phải dịch

Nếu cài đặt `remove_cancelled` bằng cách duyệt xuôi chỉ số `i` (hoặc duyệt trực tiếp) rồi gọi `orders.pop(i)` / `orders.remove(...)`:
- **Vì sao bỏ sót:** Khi xóa phần tử tại chỉ số `i`, toàn bộ phần tử phía sau bị dồn sang trái 1 vị trí, nên phần tử vốn ở `i + 1` rơi vào đúng vị trí `i`. Ở vòng lặp kế tiếp, chỉ số tăng lên `i + 1` nên phần tử vừa dồn về bị **nhảy qua không kiểm tra** — đặc biệt khi hai đơn hủy đứng liền nhau (ví dụ `GF2`, `GF3` trong dữ liệu mẫu).
- **Số tham chiếu phải dịch:** Mỗi lần `orders.pop(i)` phải dịch trái `n - 1 - i` tham chiếu. Với `200.000` đơn có `1/3` là đơn hủy (~`66.667` đơn), tổng số lượt dịch chuyển đạt:
  $$\sum \text{số lần dịch} \approx \frac{1}{3} \cdot \frac{n^2}{2} \approx 6{,}67 \times 10^9 \text{ tham chiếu} \implies O(n^2)$$
  khiến chương trình chậm hàng chục giây.

## 3. Cách dọn một lượt; chạy tay ví dụ

Sử dụng kỹ thuật **hai con trỏ** (`read` và `write`):
- `write = 0` đánh dấu vị trí tiếp theo sẽ ghi đơn hợp lệ.
- `read` chạy một lượt từ `0` đến `len(orders) - 1`: nếu `not is_cancelled(orders[read][1])` thì chép `orders[write] = orders[read]` và tăng `write += 1`.
- Kết thúc vòng lặp, cắt phần đuôi dư bằng `del orders[write:]` (không dịch phần tử, chỉ giải phóng các ô thừa ở cuối list) và trả về `len(orders_ban_dau) - write`.

Chạy tay với `orders = [("GF1", "DONE"), ("GF2", "CANCELLED"), ("GF3", " cancelled "), ("GF4", "DONE")]`:

| Bước | Chỉ số đọc (`read`) | Chỉ số ghi (`write`) | List (`orders`) |
| --- | --- | --- | --- |
| Trước vòng lặp | — | `0` | `[GF1(DONE), GF2(CANCELLED), GF3( cancelled ), GF4(DONE)]` |
| `read = 0` (`GF1` giữ) | `0` | `0 → 1` | `[GF1(DONE), GF2(CANCELLED), GF3( cancelled ), GF4(DONE)]` |
| `read = 1` (`GF2` hủy) | `1` | `1` | `[GF1(DONE), GF2(CANCELLED), GF3( cancelled ), GF4(DONE)]` |
| `read = 2` (`GF3` hủy) | `2` | `1` | `[GF1(DONE), GF2(CANCELLED), GF3( cancelled ), GF4(DONE)]` |
| `read = 3` (`GF4` giữ) | `3` | `1 → 2` | `[GF1(DONE), GF4(DONE), GF3( cancelled ), GF4(DONE)]` |
| Cắt đuôi `del orders[2:]` | — | `2` | `[GF1(DONE), GF4(DONE)]` (trả về `4 - 2 = 2`) |

## 4. keep_last có ghi đè không

Trong `keep_last(orders, k)`, khi `k < n`:
- Đặt `drop = n - k > 0`. Vòng lặp chạy `i` tăng dần từ `0` đến `k - 1` và thực hiện `orders[i] = orders[drop + i]`, sau đó `del orders[k:]`.
- **Có ghi đè lên các ô đầu cũ (vùng `0 .. drop - 1`) — nhưng KHÔNG bao giờ ghi đè mất phần tử cần giữ:** vì `drop >= 1` nên với mọi `i` luôn có `drop + i > i`. Ô nguồn `drop + i` luôn nằm sau ô đích `i`, nghĩa là mọi phần tử cần giữ tại `drop + i` đều đã được đọc xong trước khi vị trí `drop + i` có thể bị ghi đè bởi một bước sau (khi `i >= drop`).
- Nhờ chép trực tiếp trên `orders` và cắt đuôi bằng `del orders[k:]`, thao tác thực hiện **tại chỗ hoàn toàn** (`same is orders == True`) và không tốn $O(k)$ bộ nhớ tạm như `orders[:] = orders[-k:]`.

## 5. Bộ dữ liệu thử

| Dữ liệu | Kết quả mong đợi | Kết quả chạy thật |
| --- | --- | --- |
| 7 đơn mẫu trong `loc_don.py` (`remove_cancelled` rồi `keep_last(..., 3)`) | Xóa `3` đơn hủy → còn `GF1, GF4, GF5, GF7`; giữ `3` đơn cuối → bỏ `1`, còn `GF4, GF5, GF7`; `same is orders == True` | Khớp hoàn toàn khi chạy `python loc_don.py` |
| `orders = []`; toàn bộ `CANCELLED`; không có `CANCELLED` | Trả về `0`, `3`, `0` tương ứng và giữ đúng tham chiếu list | `test_remove_cancelled_truong_hop_dac_biet` PASSED |
| `keep_last` với `k >= n`, `k = 0`, `k = -1 / 1.5 / "2" / True` | `0`, `len(orders)` (list rỗng), hoặc ném `ValueError` | `test_keep_last_bay` PASSED |
| `200.000` đơn (`k % 3 == 0` bị hủy, `keep_last(..., 1000)`) | Xóa `66667` đơn hủy, bỏ `132333` đơn cũ, còn `1000` đơn, đơn đầu `GF198500`, chạy `< 1s` | `test_200000_don` PASSED (toàn bộ 7 test trong `0.27s`) |

## 6. Độ phức tạp

Gọi $n$ là số đơn ban đầu của `orders` và $k$ là số đơn cần giữ trong `keep_last`:

| Cách | Thời gian | Bộ nhớ phụ |
| --- | --- | --- |
| Bản cũ (`pop(i)` khi duyệt) | $O(n^2)$ | $O(1)$ |
| `remove_cancelled` (2 con trỏ) | $O(n)$ | $O(1)$ |
| `keep_last` (dời `k` phần tử + cắt đuôi) | $O(n)$ (chép $k$ ô + giải phóng $n - k$ tham chiếu) | $O(1)$ |
