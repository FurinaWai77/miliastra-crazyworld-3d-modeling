"""Screen named building assemblies in the composition audit, without changing export data."""
from collections import defaultdict
import math
import re


# Only the part label is semantic. A district name may itself contain 门, 楼 or 山.
_ALIASES = {
    "body": "主体 墙 墙体 外墙 粉壁 楼体 body wall",
    "roof": "屋顶 屋面 屋脊 檐瓦 戗脊 腰檐 侧腰檐 腰檐转角 roof ridge",
    "door": "入口 正门 大门 门 门洞 店门 格心门 entrance door",
    "window": "窗 窗户 窗洞 花窗 山窗 橱窗 window",
    "wing": "侧翼 厢房 附楼 wing annex",
    "stairs": "外梯 外楼梯 外阶 stairs",
    "balcony": "阳台 回廊 挑廊 balcony gallery",
}
_ROLE = {alias: role for role, names in _ALIASES.items() for alias in names.split()}


def _local_bounds(vertices, cos_yaw, sin_yaw):
    # Undo the clockwise GIL yaw before taking bounds. Rotating a world AABB
    # instead would inflate a corner building compared with its straight copy.
    xyz = [(cos_yaw * x - sin_yaw * y, sin_yaw * x + cos_yaw * y, z) for x, y, z in vertices]
    return tuple((min(axis), max(axis)) for axis in zip(*xyz))


def _profiles(parts, vertices):
    body = max((b for role, b in parts if role == "body"), key=lambda b: b["footprint"])
    angle = math.radians(body["yaw"])
    c, s = math.cos(angle), math.sin(angle)
    bounds = [(role, _local_bounds(vertices[b["key"]], c, s)) for role, b in parts]
    low = [min(box[i][0] for _, box in bounds) for i in range(3)]
    high = [max(box[i][1] for _, box in bounds) for i in range(3)]
    extent = [max(hi - lo, 1e-6) for lo, hi in zip(low, high)]

    # Relative extents preserve setbacks, openings and wings while ignoring
    # absolute size, world position, prefab swaps, paint and dressing.
    def cell(i, value, bins):
        # Remove transform noise before assigning points on a bin boundary.
        fraction = round((value - low[i]) / extent[i], 4)
        return round(fraction * bins)

    shape = tuple(sorted(
        (role, tuple(cell(i, v, 10) for i, ends in enumerate(box) for v in ends))
        for role, box in bounds
    ))

    # A repeated storefront can survive a change in upper-floor count. Compare
    # the lowest band of openings and the top roof independently of those floors.
    openings = [box[2] for role, box in bounds if role in ("door", "window")]
    if not openings:
        return shape, None
    sill, head = min(openings)
    band = sill + (head - sill) * 0.8
    crown = max(box[2][1] for role, box in bounds if role == "roof")
    pattern = []
    for role, box in bounds:
        if role == "roof" and box[2][1] >= crown - extent[2] * 0.03:
            bins = 2
        elif role in ("door", "window") and box[2][0] <= band:
            bins = 6
        else:
            continue
        center = tuple(cell(i, (a + b) / 2, bins)
                       for i, (a, b) in enumerate(box[:2]))
        pattern.append((role, center))
    return shape, tuple(sorted(pattern))


def assembly_repetition(boxes, vertices, meta, max_findings, expected=None):
    """Return complete inventory and limited candidate groups. Flags require visual review."""
    groups = defaultdict(list)
    for b in boxes:
        source_name = meta.get(b["key"], (None, ""))[1] or b["name"]
        name, sep, label = source_name.partition("·")
        if not sep or not name.strip():
            continue
        label = re.sub(r"[\s_.\d-]+$", "", label.partition("·")[0]).lower()
        role = _ROLE.get(label)
        if role:
            groups[name.strip()].append((role, b))

    shapes, patterns = defaultdict(list), defaultdict(list)
    buildings = []
    for name, parts in sorted(groups.items()):
        if not {"body", "roof"}.issubset(role for role, _ in parts):
            continue
        shape, pattern = _profiles(parts, vertices)
        shapes[shape].append(name)
        if pattern:
            patterns[pattern].append(name)
        buildings.append(name)

    findings = []
    for kind, index, minimum in (("shape", shapes, 2), ("opening_roof", patterns, 3)):
        for members in index.values():
            if len(members) >= minimum:
                findings.append({"kind": kind, "count": len(members), "buildings": members})
    findings.sort(key=lambda row: -row["count"])
    warnings = []
    if expected is not None and len(buildings) != expected:
        warnings.append({
            "code": "assembly_count_mismatch",
            "message": f"Recognized {len(buildings)} assemblies, expected {expected}. Check unique prefixes, body and roof labels.",
        })
    if findings:
        warnings.append({
            "code": "assembled_building_repetition",
            "message": f"{len(findings)} potential repeated groups. Compare silhouettes and street views to the brief before dressing.",
        })
    return {
        "assembly_count": len(buildings),
        "expected_assemblies": expected,
        "assembly_names": buildings,
        "assemblies_with_openings": sum(map(len, patterns.values())),
        "assembly_repetition_count": len(findings),
        "assembly_repetition_candidates": findings[:max_findings],
    }, warnings
