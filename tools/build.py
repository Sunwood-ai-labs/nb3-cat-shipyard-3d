"""assets/source/ の画像と scene.json から、デモが読むメッシュ(docs/data/)を作る。

    uv run --with numpy --with pillow python tools/build.py
    uv run --with numpy --with pillow python tools/build.py --scene origami

入力(assets/source/):
  color.jpg             色の画像
  depth.png             色の画像の深度マップ(虹色。黒=0m、白=無限遠)
  normals.jpg           色の画像の法線マップ
  background.jpg        手前の物を消した背景
  background-depth.png  背景の深度マップ
  scene.json            動かす物の輪郭など、絵ごとの設定

深度の虹色を復号する方法は xikhar/playbanana3 (MIT) と同じです。
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SCENES = {
    'cat': ('assets/source', 'docs/data'),
    'origami': ('assets/origami/source', 'docs/data/origami'),
}
RGB_PATH = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
                     [0, 1, 1], [0, 0, 1], [1, 0, 1], [1, 1, 1]], np.float32)


def decode_depth(path, far_m):
    """虹色の深度をメートルに戻す。無限遠と非常に遠い画素は far_m にそろえる。"""
    rgb = np.asarray(Image.open(path).convert('RGB'), dtype=np.float32) / 255
    best = np.full(rgb.shape[:2], np.inf, np.float32)
    position = np.zeros_like(best)
    for i, (start, end) in enumerate(zip(RGB_PATH, RGB_PATH[1:])):
        axis = end - start
        delta = rgb - start
        along = np.clip(delta @ axis, 0, 1)
        distance = np.sum((delta - along[..., None] * axis) ** 2, axis=2)
        nearer = distance < best
        best[nearer] = distance[nearer]
        position[nearer] = (i + along[nearer]) / 7
    metres = np.minimum(10 * ((1 - np.minimum(position, .999)) ** -.5 - 1), far_m)
    metres[(best > .28 ** 2) | (metres <= 0)] = np.nan
    if np.isfinite(metres).mean() < .95:
        raise SystemExit(f'STOP: {path.name} の深度が95%未満しか読めません')
    return metres


class Camera:
    def __init__(self, width, height, fov):
        self.width, self.height = width, height
        self.focal = height / (2 * np.tan(np.deg2rad(fov / 2)))

    def back_project(self, xx, yy, z):
        return np.stack([(xx - self.width / 2) * z / self.focal,
                         (self.height / 2 - yy) * z / self.focal, -z], axis=-1)

    def grid(self, depth, stride, push=1.0, origin=(0, 0)):
        """stride 画素おきの格子にする。push は原点からの距離の倍率(正面の見え方は変わらない)。"""
        z = depth[::stride, ::stride] * push
        rows, cols = z.shape
        yy, xx = np.mgrid[:rows, :cols].astype(np.float32) * stride + .5
        xx += origin[0]
        yy += origin[1]
        ids = np.arange(rows * cols, dtype=np.uint32).reshape(rows, cols)
        tl, tr, bl, br = ids[:-1, :-1], ids[:-1, 1:], ids[1:, :-1], ids[1:, 1:]
        return dict(positions=self.back_project(xx, yy, z).reshape(-1, 3),
                    uv=np.stack([xx / self.width, 1 - yy / self.height], axis=-1).reshape(-1, 2),
                    depth=z.ravel(),
                    pixel=(np.clip(yy.astype(int), 0, self.height - 1).ravel(),
                           np.clip(xx.astype(int), 0, self.width - 1).ravel()),
                    triangles=np.stack([tl, bl, tr, tr, bl, br], axis=-1).reshape(-1, 3))


def smooth_enough(grid, ratio):
    """奥行きが急に変わる三角形は切る。"""
    d = grid['depth'][grid['triangles']]
    return np.isfinite(d).all(axis=1) & (d.max(axis=1) <= ratio * d.min(axis=1))


def save(out, name, grid, keep):
    vertices, index = np.unique(grid['triangles'][keep], return_inverse=True)
    if len(vertices) == 0:
        raise SystemExit(f'STOP: {name} のメッシュが空です')
    grid['positions'][vertices].astype('<f4').tofile(out / f'{name}-position.bin')
    grid['uv'][vertices].astype('<f4').tofile(out / f'{name}-uv.bin')
    index.astype('<u4').tofile(out / f'{name}-index.bin')
    return dict(vertices=len(vertices), triangles=int(keep.sum()))


def save_crane(out, camera, depth, color, polygon, near_limit):
    # The hand-traced outline limits the search; the red paper supplies the finer edge.
    left, top, right, bottom = polygon.getbbox()
    box = (max(0, left - 8), max(0, top - 8),
           min(camera.width, right + 8), min(camera.height, bottom + 8))
    left, top, right, bottom = box
    red, green, blue = np.moveaxis(np.asarray(color.crop(box), dtype=np.int16), -1, 0)
    vicinity = np.asarray(polygon.crop(box).filter(ImageFilter.MaxFilter(15))) > 0
    paper = vicinity & (red - green > 44) & (red - blue > 40)
    silhouette = Image.fromarray(paper.astype(np.uint8) * 255)
    paper = np.asarray(silhouette.filter(ImageFilter.MedianFilter(3))) > 0

    # Smooth depth inside the paper so depth jumps at folds do not tear the mesh.
    relief = depth[top:bottom, left:right]
    valid = paper & np.isfinite(relief) & (relief < near_limit)
    if not valid.any():
        raise SystemExit('STOP: 折り鶴の深度が読めません')
    center = np.median(relief[valid])
    encoded = np.where(valid, relief * 255 / near_limit, 0).astype(np.uint8)
    blur = ImageFilter.GaussianBlur(6)
    weights = np.asarray(Image.fromarray(valid.astype(np.uint8) * 255).filter(blur), dtype=np.float32)
    weighted_depth = np.asarray(Image.fromarray(encoded).filter(blur), dtype=np.float32) * near_limit
    smoothed = np.divide(weighted_depth, weights, out=np.full_like(weights, center), where=weights > 8)
    relief = center + 0.48 * (smoothed - center)
    grid = camera.grid(relief, 1, origin=(left, top))
    return save(out, 'boat', grid, paper.ravel()[grid['triangles']].all(axis=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', choices=SCENES, default='cat')
    scene_id = parser.parse_args().scene
    source_path, out_path = SCENES[scene_id]
    source, out = ROOT / source_path, ROOT / out_path
    config = json.loads((source / 'scene.json').read_text(encoding='utf-8'))
    out.mkdir(parents=True, exist_ok=True)
    color_image = Image.open(source / 'color.jpg').convert('RGB')
    background_image = Image.open(source / 'background.jpg').convert('RGB')
    size = color_image.size
    for name in ('depth.png', 'normals.jpg', 'background.jpg', 'background-depth.png'):
        if Image.open(source / name).size != size:
            raise SystemExit(f'STOP: {name} の画素数が color.jpg と違います')
    night_names = ('night_color.jpg', 'night_background.jpg') if scene_id == 'origami' else ()
    has_night = bool(night_names) and all((source / name).is_file() for name in night_names)
    if has_night:
        for name in night_names:
            with Image.open(source / name) as night_image:
                if night_image.size != size:
                    raise SystemExit(f'STOP: {name} の画素数が color.jpg と違います')
    camera = Camera(*size, config['vertical_fov'])
    far = config['far_m']
    near_limit = config['moving_object_max_depth_m']
    depth = decode_depth(source / 'depth.png', far)
    background_depth = decode_depth(source / 'background-depth.png', far)

    polygon = Image.new('L', size, 0)
    ImageDraw.Draw(polygon).polygon([tuple(p) for p in config['moving_object_outline_px']], fill=255)
    moving = np.asarray(polygon) > 0
    # 背景との違いから、手前の物(猫など)の範囲を作る
    difference = np.abs(np.asarray(color_image, np.float32) - np.asarray(background_image, np.float32)).mean(axis=2)
    objects = Image.fromarray(((difference > 24) * 255).astype(np.uint8))
    objects = np.asarray(objects.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(17))) > 0

    parts = {}
    # 手前の物は2画素おきの細かいメッシュ、残りは4画素おき
    fine = camera.grid(depth, 2)
    close = fine['depth'] < near_limit
    in_moving = moving[fine['pixel']] & close
    in_object = objects[fine['pixel']] & close & ~in_moving
    if scene_id == 'origami':
        parts['boat'] = save_crane(out, camera, depth, color_image, polygon, near_limit)
    else:
        parts['boat'] = save(out, 'boat', fine, smooth_enough(fine, 1.22) & in_moving[fine['triangles']].all(axis=1))
    parts['objects'] = save(out, 'objects', fine, smooth_enough(fine, 1.07) & in_object[fine['triangles']].all(axis=1))
    # 手すりの陰で写っていない面は、少し奥に敷いた2枚目でふさぐ
    behind = camera.grid(depth, 2, push=1.035)
    parts['fill'] = save(out, 'fill', behind, smooth_enough(behind, 3.0) & in_moving[behind['triangles']].all(axis=1))

    coarse = camera.grid(depth, 4)
    close = coarse['depth'] < near_limit
    drop = ((moving[coarse['pixel']] & close)[coarse['triangles']].any(axis=1)
            | (objects[coarse['pixel']] & close)[coarse['triangles']].all(axis=1))
    parts['static'] = save(out, 'static', coarse, smooth_enough(coarse, 1.05) & ~drop)
    back = camera.grid(background_depth, 4, push=1.02)
    if scene_id == 'origami':
        # Keep the paper scenery connected across depth seams when the viewpoint moves.
        back_keep = np.isfinite(back['depth'][back['triangles']]).all(axis=1)
    else:
        back_keep = smooth_enough(back, 1.6)
    parts['background'] = save(out, 'background', back, back_keep)

    # 扉の向こうが足りなくなる分は、切り抜きを左右に折り返した板で補う
    left, top, right, bottom = config['doorway_crop_px']
    background_image.crop((left, top, right, bottom)).save(out / 'doorway.jpg', quality=94)
    corners, uvs = [], []
    for u, v in [(-1, 1.03), (2, 1.03), (-1, -.2), (2, -.2)]:
        px, py = left + u * (right - left), bottom - v * (bottom - top)
        corners.append(camera.back_project(np.float32(px), np.float32(py), np.float32(far * 1.0302)).tolist())
        uvs.append([u, v])

    def nearest(x, y):
        """画像の点にある面の3D位置(レールの延長に使う)。"""
        return camera.back_project(np.float32(x), np.float32(y), depth[int(y), int(x)]).tolist()

    for name in ('color.jpg', 'normals.jpg', 'background.jpg'):
        shutil.copyfile(source / name, out / name)
    if has_night:
        for name in night_names:
            shutil.copyfile(source / name, out / name)
    else:
        for name in night_names:
            (out / name).unlink(missing_ok=True)
    scene = dict(vertical_fov=config['vertical_fov'], aspect=size[0] / size[1],
                 focus_m=float(np.nanmedian(depth)) * .75, parts=parts,
                 backdrop=dict(position=corners, uv=uvs, index=[0, 2, 1, 1, 2, 3]),
                 rails=[nearest(*p) for p in config['rail_points_px']],
                 bytes=sum(f.stat().st_size for f in out.iterdir() if f.is_file() and f.name != 'scene.json'))
    if has_night:
        scene['night_textures'] = True
    (out / 'scene.json').write_text(json.dumps(scene, indent=1), encoding='utf-8', newline='\n')
    print(json.dumps(dict(parts=parts, rails=scene['rails'], megabytes=round(scene['bytes'] / 1e6, 1))))


if __name__ == '__main__':
    main()
