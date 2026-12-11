import threading as _threading
import pytest
from loc_don import is_cancelled, remove_cancelled, keep_last, cleanup_message


def run_limited(task, seconds, message):
    """Chạy task tối đa seconds giây; quá giờ thì test thất bại với lời nhắn message."""
    box, errors = [], []

    def target():
        try:
            box.append(task())
        except BaseException as error:
            errors.append(error)

    worker = _threading.Thread(target=target, daemon=True)
    worker.start()
    worker.join(seconds)
    if errors:
        raise errors[0]
    assert box, message
    return box[0]


def test_is_cancelled():
    assert is_cancelled("CANCELLED") is True
    assert is_cancelled(" cancelled ") is True
    assert is_cancelled("Cancelled") is True
    assert is_cancelled("DONE") is False
    assert is_cancelled("PENDING") is False


def test_remove_cancelled_tai_cho():
    orders = [
        ("GF1", "DONE"),
        ("GF2", "CANCELLED"),
        ("GF3", " cancelled "),
        ("GF4", "DONE"),
        ("GF5", "PENDING"),
        ("GF6", "Cancelled"),
        ("GF7", "DONE"),
    ]
    same = orders
    removed = remove_cancelled(orders)
    assert removed == 3
    assert orders is same
    assert orders == [
        ("GF1", "DONE"),
        ("GF4", "DONE"),
        ("GF5", "PENDING"),
        ("GF7", "DONE"),
    ]


def test_remove_cancelled_truong_hop_dac_biet():
    empty = []
    assert remove_cancelled(empty) == 0 and empty == []

    all_cancelled = [("A", "CANCELLED"), ("B", "cancelled"), ("C", " CANCELLED ")]
    same = all_cancelled
    assert remove_cancelled(all_cancelled) == 3
    assert all_cancelled == [] and all_cancelled is same

    none_cancelled = [("A", "DONE"), ("B", "PENDING")]
    assert remove_cancelled(none_cancelled) == 0
    assert none_cancelled == [("A", "DONE"), ("B", "PENDING")]


def test_keep_last_tai_cho():
    orders = [("GF1", "DONE"), ("GF4", "DONE"), ("GF5", "PENDING"), ("GF7", "DONE")]
    same = orders
    dropped = keep_last(orders, 2)
    assert dropped == 2
    assert orders is same
    assert orders == [("GF5", "PENDING"), ("GF7", "DONE")]


def test_keep_last_bay():
    orders = [("GF1", "DONE"), ("GF2", "DONE")]
    same = orders
    assert keep_last(orders, 5) == 0
    assert orders == [("GF1", "DONE"), ("GF2", "DONE")] and orders is same

    assert keep_last(orders, 0) == 2
    assert orders == [] and orders is same

    empty = []
    assert keep_last(empty, 3) == 0 and empty == []

    for bad in (-1, 1.5, "2", True):
        with pytest.raises(ValueError, match="Số đơn cần giữ phải là số nguyên không âm"):
            keep_last(orders, bad)


def test_cleanup_message():
    orders = [
        ("GF1", "DONE"),
        ("GF2", "CANCELLED"),
        ("GF3", "DONE"),
        ("GF4", "Cancelled"),
        ("GF5", "PENDING"),
        ("GF6", "DONE"),
    ]
    same = orders
    msg = cleanup_message(orders, 2)
    assert orders is same
    assert orders == [("GF5", "PENDING"), ("GF6", "DONE")]
    assert msg == "Đã xóa 2 đơn hủy, bỏ 2 đơn cũ, còn lại 2 đơn."


def test_200000_don():
    def work():
        big = [(f"GF{k}", "CANCELLED" if k % 3 == 0 else "DONE") for k in range(200000)]
        same = big
        msg = cleanup_message(big, 1000)
        assert big is same
        assert len(big) == 1000
        assert big[0][0] == "GF198500"
        assert big[-1][0] == "GF199999"
        return msg

    msg = run_limited(work, 1, "200.000 đơn chạy quá 1 giây")
    assert "66667" in msg and "132333" in msg and "1000" in msg
