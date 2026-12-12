"""Test tự viết cho Bonus B1 — StickyRouter (kiểm tra tính sticky khi đổi tỉ lệ & abort)."""

from lab.canary import StickyRouter


def _find_session_in_bucket(router: StickyRouter, low: int, high: int) -> str:
    for i in range(1000):
        sid = f"sess-{i}"
        b = router.bucket(sid)
        if low <= b < high:
            return sid
    raise AssertionError(f"Không tìm thấy session trong bucket [{low}, {high})")


def test_sticky_assignment_when_percent_increases():
    router = StickyRouter(salt="logix")
    router.set_percent(5)
    # Session nằm trong bucket [5, 25): ban đầu là stable khi canary=5%
    sid_initially_stable = _find_session_in_bucket(router, 5, 25)
    assert router.assign(sid_initially_stable) == "stable"

    # Tăng tỉ lệ canary lên 25% -> nếu bốc thăm lại sẽ thành "canary", nhưng sticky phải giữ "stable"
    router.set_percent(25)
    assert router.assign(sid_initially_stable) == "stable"

    # Session MỚI cùng vùng bucket [5, 25) thì được vào "canary"
    sid_new = _find_session_in_bucket(router, 10, 25)
    assert sid_new != sid_initially_stable
    assert router.assign(sid_new) == "canary"


def test_abort_keeps_existing_canary_and_routes_new_to_stable():
    router = StickyRouter(salt="logix")
    router.set_percent(50)
    sid_canary = _find_session_in_bucket(router, 0, 50)
    sid_stable = _find_session_in_bucket(router, 50, 100)
    assert router.assign(sid_canary) == "canary"
    assert router.assign(sid_stable) == "stable"

    # Abort dừng canary cho session mới nhưng trả về danh sách canary đang mở để drain có kiểm soát
    to_drain = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert to_drain == [sid_canary]

    # Session cũ vẫn giữ cohort cho tới khi end_session
    assert router.assign(sid_canary) == "canary"

    # Session mới chắc chắn đi stable (dù bucket < 50)
    sid_new = _find_session_in_bucket(router, 0, 10)
    assert router.assign(sid_new) == "stable"

    # Đóng session canary thì giải phóng assignment -> mở lại sẽ đi stable
    router.end_session(sid_canary)
    assert router.assign(sid_canary) == "stable"
