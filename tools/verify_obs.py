"""Load prepared packs in the installed Windows OBS engine, without using its frontend."""

import ctypes as c
import json
import os
from pathlib import Path
import subprocess
import sys


class VideoInfo(c.Structure):
    _fields_ = [
        ("graphics_module", c.c_char_p), ("fps_num", c.c_uint), ("fps_den", c.c_uint),
        ("base_width", c.c_uint), ("base_height", c.c_uint),
        ("output_width", c.c_uint), ("output_height", c.c_uint), ("output_format", c.c_int),
        ("adapter", c.c_uint), ("gpu_conversion", c.c_bool), ("colorspace", c.c_int),
        ("range", c.c_int), ("scale_type", c.c_int),
    ]


class Vector2(c.Structure):
    _fields_ = [("x", c.c_float), ("y", c.c_float)]


def main(extract_root):
    home = Path(os.environ.get("OBS_ROOT", Path(os.environ["ProgramFiles"]) / "obs-studio")).resolve()
    bin_dir = home / "bin" / "64bit"
    sandbox = extract_root / "native"
    sandbox.mkdir(exist_ok=True)
    os.chdir(bin_dir)
    os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ["PATH"]
    with os.add_dll_directory(str(bin_dir)):
        obs = c.CDLL(str(bin_dir / "obs.dll"))

        def bind(name, result, *args):
            function = getattr(obs, name)
            function.argtypes, function.restype = args, result
            return function

        ptr, text, integer = c.c_void_p, c.c_char_p, c.c_uint
        startup = bind("obs_startup", c.c_bool, text, text, ptr)
        shutdown = bind("obs_shutdown", None)
        reset_video = bind("obs_reset_video", c.c_int, c.POINTER(VideoInfo))
        open_module = bind("obs_open_module", c.c_int, c.POINTER(ptr), text, text)
        init_module = bind("obs_init_module", c.c_bool, ptr)
        read = bind("obs_data_create_from_json_file", ptr, text)
        get_array = bind("obs_data_get_array", ptr, ptr, text)
        load = bind("obs_load_sources", None, ptr, ptr, ptr)
        release_array = bind("obs_data_array_release", None, ptr)
        release_data = bind("obs_data_release", None, ptr)
        get_src = bind("obs_get_source_by_name", ptr, text)
        release_src = bind("obs_source_release", None, ptr)
        width = bind("obs_source_get_width", integer, ptr)
        height = bind("obs_source_get_height", integer, ptr)
        get_scene = bind("obs_scene_from_source", ptr, ptr)
        find = bind("obs_scene_find_source", ptr, ptr, text)
        visible = bind("obs_sceneitem_visible", c.c_bool, ptr)
        pos = bind("obs_sceneitem_get_pos", None, ptr, c.POINTER(Vector2))
        src_of = bind("obs_sceneitem_get_source", ptr, ptr)
        src_id = bind("obs_source_get_id", text, ptr)
        count_scenes = count_items = 0
        assert startup(b"en-US", str(sandbox).encode(), None)
        try:
            info = VideoInfo(b"libobs-d3d11.dll", 30, 1, 1920, 1080, 1920, 1080, 2, 0, True, 0, 0, 0)
            assert reset_video(c.byref(info)) == 0
            for name in ("image-source", "win-capture"):
                module = ptr()
                library = home / "obs-plugins" / "64bit" / f"{name}.dll"
                data = home / "data" / "obs-plugins" / name
                assert open_module(c.byref(module), str(library).encode(), str(data).encode()) == 0, name
                assert init_module(module), name
            for slug in ("certz-desk", "kardboard-code"):
                pack = extract_root / slug
                subprocess.run([
                    "powershell.exe", "-NoProfile", "-File", str(pack / "Prepare-Windows.ps1"),
                ], check=True)
                path = pack / f"{slug}.json"
                collection = json.loads(path.read_text(encoding="utf-8"))
                data = read(str(path).encode())
                assert data, path
                sources = get_array(data, b"sources")
                assert sources, path
                keep_alive = []
                callback_type = c.CFUNCTYPE(None, ptr, ptr)

                @callback_type
                def retain(_unused, source):
                    addref(source)
                    keep_alive.append(source)

                addref = bind("obs_source_get_ref", ptr, ptr)
                load(sources, c.cast(retain, ptr), None)
                try:
                    scenes = [s for s in collection["sources"] if s["id"] == "scene"]
                    for expected in scenes:
                        source = get_src(expected["name"].encode())
                        assert source, expected["name"]
                        try:
                            scene = get_scene(source)
                            assert scene, expected["name"]
                            count_scenes += 1
                            for item in expected["settings"]["items"]:
                                member = find(scene, item["name"].encode())
                                assert member and visible(member) == item["visible"], item["name"]
                                loaded = src_of(member)
                                assert src_id(loaded) == (b"image_source" if item["visible"] else b"window_capture")
                                point = Vector2()
                                pos(member, c.byref(point))
                                assert (point.x, point.y) == (item["pos"]["x"], item["pos"]["y"])
                                if item["visible"]:
                                    assert width(loaded) > 0 and height(loaded) > 0, item["name"]
                                count_items += 1
                        finally:
                            release_src(source)
                finally:
                    for ref in keep_alive:
                        release_src(ref)
                    release_array(sources)
                    release_data(data)
        finally:
            shutdown()
        print(f"Native OBS loaded {count_scenes} scenes and {count_items} scene items.")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
