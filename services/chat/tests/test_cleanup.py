from datetime import datetime, timezone
from unittest.mock import MagicMock

import limits
from tests.fake_limits import MIDNIGHT, NOW


def test_old_windows_cutoff_is_one_day_before_now():
    conn = MagicMock()
    conn.execute.return_value.rowcount = 3
    assert limits.delete_old_windows(conn, NOW) == 3
    sql, (cutoff,) = conn.execute.call_args.args
    assert sql == "DELETE FROM rate_limits WHERE window_start < %s"
    assert cutoff == datetime.fromtimestamp(NOW - 86400, timezone.utc)
    # today's day window and the current minute both start after the cutoff, so they are kept
    assert cutoff < datetime.fromtimestamp(MIDNIGHT, timezone.utc)
