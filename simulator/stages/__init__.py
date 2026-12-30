"""Étapes modulaires du pipeline WRCHAT-ARDK (s1_dispatch -> s7_delivery)."""
from simulator.stages import (
    s1_dispatch,
    s2_kitting,
    s3_prototype,
    s4_tagging,
    s5_wip,
    s6_qc_p3,
    s7_delivery,
)

__all__ = [
    "s1_dispatch",
    "s2_kitting",
    "s3_prototype",
    "s4_tagging",
    "s5_wip",
    "s6_qc_p3",
    "s7_delivery",
]
