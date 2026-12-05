"""Tests for bench/profile_g59.py (P5-I2): the PTX float64 counter, the occupancy and share arithmetic, the argument-role scan. No GPU."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_g59 as pg  # noqa: E402

PTX = """
.visible .entry k(.param .u64 p)
{
  .reg .f64 %fd<9>;
  ld.global.f64 %fd1, [%rd1];          // not counted
  add.rn.f64 %fd2, %fd1, %fd1;
  add.f64 %fd3, %fd2, %fd1;
  sub.rn.f64 %fd4, %fd3, %fd1;
  mul.rn.f64 %fd5, %fd4, %fd4;
  fma.rn.f64 %fd6, %fd5, %fd5, %fd4;
  div.rn.f64 %fd7, %fd6, %fd5;
  sqrt.rn.f64 %fd8, %fd7;
  cvt.rn.f64.s32 %fd1, %r1;
  cvt.rn.f32.f64 %f1, %fd1;
  setp.lt.f64 %p1, %fd1, %fd2;
  @%p1 add.rn.f64 %fd2, %fd2, %fd2;
  add.rn.f32 %f2, %f1, %f1;           // float32: not counted
  neg.f64 %fd3, %fd3;
  call.uni (retval0), __nv_sin, (param0);
  call.uni (retval0), __nv_sinf, (param0);
  call.uni (retval0), __nv_ffs, (param0);
  // add.rn.f64 in a comment
}
"""


def test_count_f64_ptx():
    c = pg.count_f64_ptx(PTX)
    assert (c["add"], c["sub"], c["mul"], c["fma"], c["div"], c["sqrt"], c["cvt"], c["setp"], c["other"]) == (3, 1, 1, 1, 1, 1, 2, 1, 1)
    assert c["libdevice_calls"] == {"__nv_ffs": 1, "__nv_sin": 1, "__nv_sinf": 1}
    assert c["libdevice_f64"] == 1


def test_n64_is_sum():
    c = pg.count_f64_ptx(PTX)
    assert c["n64"] == 13


DEV = {"warp_size": 32, "max_threads_per_sm": 1536, "regs_per_sm": 65536, "smem_per_sm": 102400, "max_blocks_per_sm": 24, "regs_per_block": 65536}


def test_occupancy_register_limited():
    o = pg.occupancy(128, 0, DEV)                  # 128 regs x 128 threads = 16384 per block -> 4 blocks, 16 warps of 48
    assert o["blocks_per_sm"] == 4 and o["active_warps"] == 16 and abs(o["occupancy"] - 16 / 48) < 1e-12
    assert o["limiting"] == ["registers"]


def test_occupancy_thread_limited():
    o = pg.occupancy(32, 0, DEV)                   # 1536 / 128 = 12 blocks, full
    assert o["blocks_per_sm"] == 12 and o["occupancy"] == 1.0


def test_occupancy_shared_memory():
    o = pg.occupancy(32, 40000, DEV)               # 102400 // 40064 = 2 blocks
    assert o["blocks_per_sm"] == 2 and o["limiting"] == ["shared_memory"]


def test_shares():
    r = pg.r64(10, 2, 1000.0)                      # 2e10 instr/s
    assert r == 2e10
    s = pg.f64_shares(1000, 200, r, 1e-5, 1e-5)    # work 1e-5 s
    assert abs(s["share_kernel_lower_bound"] - 1.0) < 1e-12 and abs(s["share_per_step_lower_bound"] - 0.5) < 1e-12


def kern(a, b, c, n):
    i = 0
    a[i] = b[i] + 1.0
    c[i] += helper(b)
    return n


def test_written_args():
    r = pg.written_args(kern)
    assert r["a"]["stored"] and not r["a"]["loaded"]
    assert r["b"]["loaded"] and r["b"]["passed"] and not r["b"]["stored"]
    assert r["c"]["stored"]


def test_bytes():
    roles = pg.written_args(kern)
    out = pg.bytes_per_particle_step({"a": "x", "b": "x", "c": "x"}, roles, {"a": 8, "b": 8, "c": 4}, pg.STENCIL, 1e-3, 1000, 1e11)
    assert out["soa_bytes_lower"] == 8 * 1 + 8 * 1 + 4 * 1
    assert out["record_bytes_stencil_no_reuse"] == 4 * 3 * 8 * 2 * 4


def test_clock_selection():
    idle = [{"util_pct": 0.0, "sm_mhz": 300.0, "max_sm_mhz": 2500.0}] * 9
    busy = [{"util_pct": 95.0, "sm_mhz": 2000.0, "max_sm_mhz": 2500.0}] * 2
    s, rule = pg.select_clock_samples(idle + busy)
    assert len(s) == 2 and "FALLBACK" not in rule
    low = [{"util_pct": 10.0, "sm_mhz": 1500.0, "max_sm_mhz": 2500.0}]
    s, rule = pg.select_clock_samples(idle + low)
    assert s == low and "FALLBACK" in rule
    s, rule = pg.select_clock_samples(idle)
    assert len(s) == 9 and "FALLBACK" in rule


def test_clock_suspect_and_flag():
    assert pg.clock_suspect(300.0, 2500.0) and not pg.clock_suspect(2000.0, 2500.0) and pg.clock_suspect(None, 2500.0)
    assert pg.flag_share(0.4)["valid"] and not pg.flag_share(1.7)["valid"] and pg.flag_share(None) is None
