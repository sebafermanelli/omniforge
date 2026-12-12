"""The radio link to the station loggers.

The modem driver is not part of this repository. These functions keep its
timing so that everything built on top behaves as it does in the field.
"""
import time

ACK_ROUND_TRIP_S = 0.11        # logger acknowledges a stored batch
REFERENCE_ROUND_TRIP_S = 0.25  # crew handheld confirms a staff gauge value


def acknowledge(code, count):
    """Tell the logger that `count` samples are stored and may be dropped from its buffer."""
    time.sleep(ACK_ROUND_TRIP_S)
    return count


def confirm_reference(code, reference_cm):
    """Have the crew handheld confirm the value typed in; returns the confirmed value."""
    time.sleep(REFERENCE_ROUND_TRIP_S)
    return int(reference_cm)
