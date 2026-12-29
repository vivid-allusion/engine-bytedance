import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine_bytedance.catalog import load_catalog  # noqa: E402


def test_both_families_are_catalogued():
    catalog = load_catalog()
    image = [s for s in catalog.specs() if s.category == "IMG"]
    video = [s for s in catalog.specs() if s.category == "VID"]
    assert len(image) >= 3
    assert len(video) >= 3
    assert catalog.status(image[0].model) in {"experimental", "beta", "proven"}


def test_images_are_sync_and_video_uses_the_content_array():
    for spec in load_catalog().specs():
        if spec.category == "IMG":
            assert spec.mode == "sync"
            assert spec.api_path == "images/generations"
            assert spec.payload_style == "flat"
        else:
            assert spec.mode == "async"
            assert spec.api_path == "contents/generations/tasks"
            assert spec.payload_style == "content_array"


def test_the_key_environment_variable_is_ark():
    from engine_bytedance import metadata

    assert metadata.API_KEY_ENV_VAR == "ARK_API_KEY"


def test_seedance_2_5_offers_4k_as_a_resolution():
    resolution = load_catalog().get("dreamina-seedance-2-5-260628").params["resolution"]
    assert resolution["type"] == "select"
    values = [option["value"] for option in resolution["options"]]
    assert values == ["480p", "720p", "1080p", "4k"]


def test_size_menus_are_inside_limits_and_in_step_with_sizes_py():
    import tomllib
    from engine_bytedance.catalog import ENDPOINTS_DIR
    from engine_bytedance.sizes import size_options

    for toml_file in (ENDPOINTS_DIR / "IMG-Models").glob("*seedream*.toml"):
        data = tomllib.loads(toml_file.read_text(encoding="utf-8"))
        limits = data["size_limits"]
        offered = data["params"]["size"]["options"]
        assert offered == size_options(data), f"{toml_file.name}: run python3 -m engine_bytedance.sizes"
        for option in offered:
            if "x" in option["value"] and option["value"][0].isdigit() and "K" not in option["value"]:
                w, h = map(int, option["value"].split("x"))
                assert limits["min_pixels"] <= w * h <= limits["max_pixels"], (toml_file.name, option)
                assert limits["min_aspect"] <= w / h <= limits["max_aspect"], (toml_file.name, option)
