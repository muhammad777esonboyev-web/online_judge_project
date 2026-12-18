"""Spawn-safe worker used to verify the cross-process judge semaphore."""

import time

from .judge_runtime import JUDGE_SLOTS


def hold_judge_slot(events):
    with JUDGE_SLOTS:
        events.put('start')
        time.sleep(0.15)
        events.put('end')
