"""Unit test of the G6.10 INFO-line normaliser (D-291 P6; MERGE_SPEC v1.99 BS14, tolerances.yaml P6.G6.10): only the checkpoint <path> of
"KELP path: resumed from checkpoint <path> at step <step_next> device=<d>" is ignored; step, device and every other line stay exact."""
import _bglib as G

L = "KELP path: resumed from checkpoint {p} at step {s} device={d}"


def _run(lines):
    return {"log_lines": lines, "plan": {}, "biology_state_is_none": True, "biology_settings_is_none": True}


def test_path_only_difference_is_equal():
    a = L.format(p="/stage/build1/B_ckpt.npz", s=36, d="cpu")
    b = L.format(p="/tmp/other dir/ck.npz", s=36, d="cpu")
    assert G.norm_info_line(a) == G.norm_info_line(b)
    assert G.info_problems(_run([a]), _run([b]), "cpu") == []


def test_step_or_device_difference_is_not_equal():
    a = L.format(p="/x/ck.npz", s=36, d="cpu")
    assert G.norm_info_line(a) != G.norm_info_line(L.format(p="/x/ck.npz", s=35, d="cpu"))
    assert G.norm_info_line(a) != G.norm_info_line(L.format(p="/x/ck.npz", s=36, d="cuda"))
    assert G.info_problems(_run([a]), _run([L.format(p="/y/ck.npz", s=37, d="cpu")]), "cpu")
    assert G.info_problems(_run([a]), _run([L.format(p="/y/ck.npz", s=36, d="cuda")]), "cpu")


def test_other_lines_stay_exact():
    a = "KELP path: mesh_path=/a/m.nc w_source=continuity w_surface=fixw on_exhausted=raise mesh_source=file device=cpu"
    assert G.norm_info_line(a) == a
    assert G.info_problems(_run([a]), _run([a.replace("/a/", "/b/")]), "cpu")
