"""Cut the guide's download screenshots out of the three walkthrough videos.

    python tools_media/make_screenshots.py --videos "C:/Users/HP/Downloads" --out docs/images

Each entry: (video file name, [(seconds, output name), ...]). The times were chosen by
looking at the videos; change them if you record new videos.
"""
import argparse
import os

import cv2
import numpy as np

SHOTS = {
    "WhatsApp Video 2026-12-04 at 12.50.44 PM.mp4": [   # UniFlash download
        (1.4, "uniflash_1_ti_site"), (7.1, "uniflash_2_downloads"), (12.7, "uniflash_3_options"),
        (21.2, "uniflash_4_windows"), (29.7, "uniflash_5_downloading")],
    "WhatsApp Video 2026-12-04 at 12.50.46 PM.mp4": [   # mmWave SDK download
        (3.1, "sdk_1_downloads"), (9.7, "sdk_2_windows"), (19.7, "sdk_3_downloading")],
    "WhatsApp Video 2026-12-04 at 12.50.47 PM.mp4": [   # CP210x driver download
        (1.3, "cp210x_1_site"), (6.4, "cp210x_2_downloads"), (16.7, "cp210x_3_driver"),
        (24.4, "cp210x_4_downloaded")],
}


def grab(path: str, seconds: float) -> np.ndarray:
    cap = cv2.VideoCapture(path)
    cap.set(cv2.CAP_PROP_POS_MSEC, seconds * 1000)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError(f"could not read {seconds}s from {path}")
    return frame


def crop_black_bars(frame: np.ndarray) -> np.ndarray:
    rows = np.where(frame.mean(axis=(1, 2)) > 8)[0]
    return frame[rows[0]: rows[-1] + 1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", required=True, help="folder with the three .mp4 files")
    ap.add_argument("--out", default="docs/images")
    ap.add_argument("--width", type=int, default=1400)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for video, shots in SHOTS.items():
        path = os.path.join(a.videos, video)
        for sec, name in shots:
            f = crop_black_bars(grab(path, sec))
            f = cv2.resize(f, (a.width, int(f.shape[0] * a.width / f.shape[1])), interpolation=cv2.INTER_AREA)
            out = os.path.join(a.out, name + ".jpg")
            cv2.imwrite(out, f, [cv2.IMWRITE_JPEG_QUALITY, 88])
            print(out)


if __name__ == "__main__":
    main()
