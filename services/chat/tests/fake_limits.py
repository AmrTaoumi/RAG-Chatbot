MIDNIGHT = 1_700_006_400  # 2023-11-15 00:00:00 UTC
NOW = MIDNIGHT + 125  # 5 seconds into a minute


class FakeLimitsDb:
    """Counts like the rate_limits table. The real upsert is tested in tests/integration/test_limits.py."""

    def __init__(self):
        self.counts = {}

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False

    def execute(self, sql, params):
        self.counts[params] = self.counts.get(params, 0) + 1
        self.last = self.counts[params]
        return self

    def fetchone(self):
        return (self.last,)

    def totals(self):
        totals = {}
        for (key, _start), count in self.counts.items():
            totals[key] = totals.get(key, 0) + count
        return totals
