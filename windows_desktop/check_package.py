"""Smoke-check the actual packaged executable through its local HTTP API."""

from __future__ import annotations

import base64
import http.client
import io
import json
import math
import sys
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent


def request(port: int, method: str, path: str, data: object = None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    body = json.dumps(data).encode("utf-8") if data is not None else None
    connection.request(method, path, body=body, headers={"Content-Type": "application/json"})
    reply = connection.getresponse()
    status, payload = reply.status, reply.read()
    connection.close()
    return status, payload


def synthetic_doublet_image() -> str:
    """A single visible peak with a 2-component shoulder from backend tests."""
    image = Image.new("RGB", (24, 240))
    for y in range(240):
        x = 239 - y  # public analysis profile runs origin to front
        signal = 80 * math.exp(-0.5 * ((x - 100) / 12) ** 2)
        signal += 35 * math.exp(-0.5 * ((x - 132) / 12) ** 2)
        gray = int(max(0, min(255, 180 - signal)))
        for column in range(24):
            image.putpixel((column, y), (gray, gray, gray))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def main(url: str) -> None:
    port = urlsplit(url).port
    assert port is not None
    status, body = request(port, "GET", "/health")
    assert status == 200 and json.loads(body)["status"] == "ok"
    status, body = request(port, "GET", "/")
    assert status == 200 and b"AQ-TLC v1.5" in body
    assert b'id="shoulder-sensitivity"' in body
    assert b'id="default-asymmetry"' in body
    assert b'id="max-peak-asymmetry"' in body
    assert b"fonts.googleapis.com" not in body  # offline staging
    status, body = request(port, "GET", "/modules/streamlit_bridge.js")
    assert status == 200 and b"fetch('/api'" in body
    status, body = request(port, "GET", "/modules/image_filters.js")
    assert status == 200 and b"wavelengthWindowToRgb" in body
    status, body = request(port, "GET", "/modules/shoulder.js")
    assert status == 200 and b"applyFitDecision" in body
    status, body = request(port, "GET", "/modules/api.js")
    assert status == 200 and b"shoulder_sensitivity" in body
    assert b"default_asymmetry" in body and b"max_peak_asymmetry" in body
    status, body = request(port, "GET", "/modules/analysis.js")
    assert status == 200 and body == (REPO_ROOT / "frontend" / "modules" / "analysis.js").read_bytes()
    assert b"buildAreaCalibrationModel" in body and b"zeroAmountConflict" in body
    assert b"calibrationArea(lane, peak)" in body and b"profile_display" in body
    for module in ("coords.js", "events.js"):
        status, body = request(port, "GET", f"/modules/{module}")
        assert status == 200 and body == (REPO_ROOT / "frontend" / "modules" / module).read_bytes()
    assert b"hitBoundaryLine" in (REPO_ROOT / "frontend" / "modules" / "events.js").read_bytes()
    status, body = request(port, "GET", "/modules/profiles.js")
    assert status == 200 and body == (REPO_ROOT / "frontend" / "modules" / "profiles.js").read_bytes()
    assert b"Interpolation from assumed zero point" in body
    status, body = request(port, "GET", "/guide.html")
    assert status == 200 and b"zero area means zero amount" in body

    image = Image.new("RGB", (64, 96), color=(180, 180, 180))
    for y in range(30, 55):
        for x in range(20, 44):
            image.putpixel((x, y), (40, 40, 40))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    image_url = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")

    profiles = {
        "protocol_version": 1, "action": "generate_profiles", "request_id": "smoke-profile",
        "payload": {
            "image": image_url,
            "lanes": [{"id": 1, "cx": 32, "cy": 48, "w": 24, "h": 80, "angle": 0}],
            "peak_detection": True, "peak_prominence": 10, "peak_distance": 3,
            "peak_threshold": 50, "smooth_sigma": 1.0, "polarity_mode": "dark",
            "shoulder_sensitivity": 50, "fit_overrides": {},
        },
    }
    status, body = request(port, "POST", "/api", profiles)
    data = json.loads(body)
    assert status == 200 and data["ok"] and len(data["data"]["results"][0]["profile_analysis"]) > 0, data
    assert isinstance(data["data"]["results"][0]["fit_groups"], list), data

    # Exercise the packaged backend with the three-quarter-turn case that
    # previously reversed peak positions. The result must match a photo
    # rotated before upload.
    sideways = Image.new("RGB", (100, 60), color=(180, 180, 180))
    for x_start, gray in ((18, 35), (61, 65)):
        for x in range(x_start, x_start + 9):
            for y in range(25, 35):
                sideways.putpixel((x, y), (gray, gray, gray))

    def data_url_for(plate: Image.Image) -> str:
        image_buffer = io.BytesIO()
        plate.save(image_buffer, format="PNG")
        return "data:image/png;base64," + base64.b64encode(image_buffer.getvalue()).decode("ascii")

    rotation_settings = {
        "peak_detection": True, "peak_prominence": 50, "peak_distance": 4,
        "peak_threshold": 50, "smooth_sigma": 0, "polarity_mode": "dark",
    }
    rotation_cases = (
        ("in-app", sideways, {"id": 1, "cx": 50, "cy": 30, "w": 10, "h": 80,
                              "angle": -3 * math.pi / 2}),
        ("external", sideways.transpose(Image.Transpose.ROTATE_90),
         {"id": 1, "cx": 30, "cy": 49, "w": 10, "h": 80, "angle": 0}),
    )
    rotation_results = []
    for label, plate, lane in rotation_cases:
        message = {
            "protocol_version": 1, "action": "generate_profiles",
            "request_id": f"smoke-rotation-{label}",
            "payload": {**rotation_settings, "image": data_url_for(plate), "lanes": [lane]},
        }
        status, body = request(port, "POST", "/api", message)
        result = json.loads(body)
        assert status == 200 and result["ok"], result
        rotation_results.append(result["data"]["results"][0])
    assert rotation_results[0]["profile_analysis"] == rotation_results[1]["profile_analysis"]
    assert [(peak["idx"], peak["rf"]) for peak in rotation_results[0]["peaks"]] == [
        (peak["idx"], peak["rf"]) for peak in rotation_results[1]["peaks"]
    ]

    doublet = {
        "image": synthetic_doublet_image(),
        "lanes": [{"id": 1, "cx": 12, "cy": 120, "w": 20, "h": 240, "angle": 0}],
        "peak_detection": True, "peak_prominence": 40, "peak_distance": 8,
        "peak_threshold": 50, "smooth_sigma": 1.5, "polarity_mode": "dark",
    }
    off_message = {
        "protocol_version": 1, "action": "generate_profiles", "request_id": "smoke-shoulder-off",
        "payload": {**doublet, "shoulder_sensitivity": 0},
    }
    status, body = request(port, "POST", "/api", off_message)
    off = json.loads(body)
    assert status == 200 and off["ok"], off
    ordinary_lane = off["data"]["results"][0]
    assert len(ordinary_lane["peaks"]) == 1 and ordinary_lane["fit_groups"] == [], ordinary_lane

    on_message = {
        **off_message, "request_id": "smoke-shoulder-on",
        "payload": {**doublet, "shoulder_sensitivity": 80,
                    "default_asymmetry": True, "max_peak_asymmetry": 1},
    }
    status, body = request(port, "POST", "/api", on_message)
    on = json.loads(body)
    assert status == 200 and on["ok"], on
    fitted_lane = on["data"]["results"][0]
    assert len(fitted_lane["peaks"]) == 2, fitted_lane
    assert all(peak.get("area_method") == "deconvolved" for peak in fitted_lane["peaks"]), fitted_lane
    group = fitted_lane["fit_groups"][0]
    assert group["status"] == "resolved" and group["active"], group
    assert "max_fitted_asymmetry" not in group["quality"], group
    allocated = sum(peak["area"] for peak in fitted_lane["peaks"])
    measured = group["measured_cluster_area"]
    assert abs(allocated - measured) < 0.001, (allocated, measured)
    assert abs(sum(segment["area"] for segment in group["integration_segments"]) - measured) < 0.001

    strict_message = {
        **on_message, "request_id": "smoke-shoulder-limited-one",
        "payload": {**doublet, "shoulder_sensitivity": 80,
                    "default_asymmetry": False, "max_peak_asymmetry": 1},
    }
    status, body = request(port, "POST", "/api", strict_message)
    strict = json.loads(body)
    assert status == 200 and strict["ok"], strict
    strict_lane = strict["data"]["results"][0]
    assert len(strict_lane["peaks"]) == 1, strict_lane
    assert strict_lane["fit_groups"][0]["quality"]["max_fitted_asymmetry"] == 1, strict_lane

    relaxed_message = {
        **strict_message, "request_id": "smoke-shoulder-limited-two",
        "payload": {**doublet, "shoulder_sensitivity": 80,
                    "default_asymmetry": False, "max_peak_asymmetry": 2},
    }
    status, body = request(port, "POST", "/api", relaxed_message)
    relaxed = json.loads(body)
    assert status == 200 and relaxed["ok"], relaxed
    relaxed_lane = relaxed["data"]["results"][0]
    assert len(relaxed_lane["peaks"]) == 2, relaxed_lane
    relaxed_group = relaxed_lane["fit_groups"][0]
    assert relaxed_group["quality"]["max_fitted_asymmetry"] <= 2, relaxed_group
    assert abs(sum(peak["area"] for peak in relaxed_lane["peaks"]) - relaxed_group["measured_cluster_area"]) < 0.001

    crop = {
        "protocol_version": 1, "action": "crop", "request_id": "smoke-crop",
        "payload": {"image": image_url, "x": 10, "y": 10, "w": 30, "h": 40, "angle": 0},
    }
    status, body = request(port, "POST", "/api", crop)
    data = json.loads(body)
    assert status == 200 and data["ok"] and data["data"]["image"].startswith("data:image/jpeg;base64,"), data
    print("Packaged app served v1.5 source with corrected rotation, fixed line hit distance, shoulder fits, area conservation, and crop checks.")


if __name__ == "__main__":
    main(sys.argv[1])
