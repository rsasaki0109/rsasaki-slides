"""Depth from images vs LiDAR on KITTI raw 2011_09_30_drive_0018 (odometry 05).

Methods (left colour camera image_02):
  sgbm   : classical stereo matching (OpenCV StereoSGBM) on image_02/image_03
  da_mono: Depth Anything V2 Metric Outdoor Small, one image (image_02)
Ground truth: one Velodyne scan projected into image_02.

Outputs per-frame point errors binned by true distance, and per-object distance
errors for YOLO-detected cars / people (median depth inside the box).
"""
import glob
import json
import os
import sys

import cv2
import numpy as np


def read_calib(path):
    d = {}
    for line in open(path):
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        try:
            d[k] = np.array([float(x) for x in v.split()])
        except ValueError:
            pass
    return d


def load_calib(root):
    c2c = read_calib(os.path.join(root, "calib_cam_to_cam.txt"))
    v2c = read_calib(os.path.join(root, "calib_velo_to_cam.txt"))
    P2 = c2c["P_rect_02"].reshape(3, 4)
    P3 = c2c["P_rect_03"].reshape(3, 4)
    R0 = np.eye(4); R0[:3, :3] = c2c["R_rect_00"].reshape(3, 3)
    Tr = np.eye(4); Tr[:3, :3] = v2c["R"].reshape(3, 3); Tr[:3, 3] = v2c["T"]
    f = P2[0, 0]
    baseline = (P2[0, 3] - P3[0, 3]) / f
    return P2, R0 @ Tr, f, baseline


def lidar_depth(bin_path, P2, T, shape):
    pts = np.fromfile(bin_path, dtype=np.float32).reshape(-1, 4)[:, :3]
    pts = pts[pts[:, 0] > 1.0]  # in front of the sensor
    X = np.hstack([pts, np.ones((len(pts), 1))])
    cam = (T @ X.T)  # rectified cam0 frame
    uvw = P2 @ cam
    z = uvw[2]
    ok = z > 1.0
    u = np.round(uvw[0, ok] / z[ok]).astype(int)
    v = np.round(uvw[1, ok] / z[ok]).astype(int)
    z = z[ok]
    h, w = shape
    inside = (u >= 0) & (u < w) & (v >= 0) & (v < h)
    D = np.zeros((h, w), np.float32)
    # keep nearest point per pixel
    order = np.argsort(-z[inside])
    D[v[inside][order], u[inside][order]] = z[inside][order]
    return D


def sgbm_depth(left, right, f, baseline, num_disp=192):
    # OpenCV skips the leftmost num_disp columns. Pad both images on the left by
    # that much, so that the whole left image is searched.
    gl, gr = [cv2.copyMakeBorder(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 0, 0, num_disp, 0,
                                 cv2.BORDER_CONSTANT) for im in (left, right)]
    block = 5
    m = cv2.StereoSGBM_create(minDisparity=0, numDisparities=num_disp, blockSize=block,
                              P1=8 * block * block, P2=32 * block * block,
                              disp12MaxDiff=1, uniquenessRatio=10,
                              speckleWindowSize=100, speckleRange=2,
                              mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
    disp = m.compute(gl, gr)[:, num_disp:].astype(np.float32) / 16.0
    D = np.zeros_like(disp)
    ok = disp > 0.5
    D[ok] = f * baseline / disp[ok]
    return D


class DepthAnything:
    def __init__(self, name):
        import torch
        from transformers import AutoImageProcessor, AutoModelForDepthEstimation
        self.torch = torch
        self.proc = AutoImageProcessor.from_pretrained(name)
        self.model = AutoModelForDepthEstimation.from_pretrained(name).eval()

    def __call__(self, bgr):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        inputs = self.proc(images=rgb, return_tensors="pt")
        with self.torch.no_grad():
            pred = self.model(**inputs).predicted_depth
        pred = self.torch.nn.functional.interpolate(pred[:, None], size=rgb.shape[:2],
                                                    mode="bicubic", align_corners=False)
        return pred[0, 0].numpy().astype(np.float32)


def main():
    root, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    P2, T, f, baseline = load_calib(root)
    print(f"f={f:.1f}px baseline={baseline:.3f}m", flush=True)
    da = DepthAnything("depth-anything/Depth-Anything-V2-Metric-Outdoor-Small-hf")
    from ultralytics import YOLO
    yolo = YOLO("yolo11n.pt")
    frames = sorted(glob.glob(os.path.join(root, "velodyne_points", "*.bin")))
    point_rows = []  # (frame, method, true, est)
    times = []
    obj_rows = []
    for bin_path in frames:
        k = os.path.basename(bin_path)[:-4]
        left = cv2.imread(os.path.join(root, "image_02", k + ".png"))
        right = cv2.imread(os.path.join(root, "image_03", k + ".png"))
        if left is None or right is None:
            continue
        gt = lidar_depth(bin_path, P2, T, left.shape[:2])
        import time
        t0 = time.time(); sg = sgbm_depth(left, right, f, baseline); t1 = time.time()
        dm = da(left); t2 = time.time()
        times.append((t1 - t0, t2 - t1))
        # Same model, image zoomed 2x (centre crop upsampled): as if the lens
        # had twice the focal length. Depth only defined in the central crop.
        h, w = left.shape[:2]
        y0, x0 = h // 4, w // 4
        crop = cv2.resize(left[y0:y0 + h // 2, x0:x0 + w // 2], (w, h), interpolation=cv2.INTER_CUBIC)
        dz = da(crop)
        zoom = np.zeros_like(dm)
        yy, xx = np.mgrid[y0:y0 + h // 2, x0:x0 + w // 2]
        zoom[yy, xx] = dz[np.clip((yy - y0) * 2, 0, h - 1), np.clip((xx - x0) * 2, 0, w - 1)]
        est = {"sgbm": sg, "da_mono": dm, "da_mono_zoom2x": zoom}
        m = gt > 0
        vv, uu = np.nonzero(m)
        for name, D in est.items():
            e = D[vv, uu]
            point_rows.append(np.stack([np.full(len(vv), int(k)), np.full(len(vv), list(est).index(name)),
                                        gt[vv, uu], e], 1))
        det = yolo(left, verbose=False)[0]
        for box, cls, conf in zip(det.boxes.xyxy.numpy(), det.boxes.cls.numpy(), det.boxes.conf.numpy()):
            label = det.names[int(cls)]
            if label not in ("car", "person", "truck", "bicycle") or conf < 0.5:
                continue
            x0, y0, x1, y1 = box.astype(int)
            # central half of the box, to stay on the object
            cx0, cx1 = x0 + (x1 - x0) // 4, x1 - (x1 - x0) // 4
            cy0, cy1 = y0 + (y1 - y0) // 4, y1 - (y1 - y0) // 4
            g = gt[cy0:cy1, cx0:cx1]; g = g[g > 0]
            if len(g) < 5:
                continue
            row = {"frame": int(k), "label": label, "conf": float(conf), "box": [int(x0), int(y0), int(x1), int(y1)],
                   "true": float(np.median(g)), "lidar_points": int(len(g))}
            for name, D in est.items():
                d = D[cy0:cy1, cx0:cx1]; d = d[d > 0]
                row[name] = float(np.median(d)) if len(d) else None
            obj_rows.append(row)
        if int(k) % 100 == 0:
            np.save(os.path.join(out, f"sample_{k}.npy"), {"gt": gt, **est}, allow_pickle=True)
        print(k, len(vv), len(obj_rows), flush=True)
    np.save(os.path.join(out, "points.npy"), np.concatenate(point_rows))
    json.dump(obj_rows, open(os.path.join(out, "objects.json"), "w"))
    json.dump({"methods": ["sgbm", "da_mono", "da_mono_zoom2x"], "f": f, "baseline": baseline,
               "sec_per_frame": np.mean(times, 0).tolist(), "threads": __import__("torch").get_num_threads()}, open(os.path.join(out, "meta.json"), "w"))


if __name__ == "__main__":
    main()
