import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
STRIDE = 4
FOV = 55
EDGE_RATIO = 1.05
FAR_M = 40.0            # 白(無限遠)と非常に遠い画素はこの距離の面にする
BACKGROUND_PUSH = 1.02  # 背景メッシュを少し奥へ。正面からの見え方は変わらない
BACK_EDGE_RATIO = 1.6   # 背景側は梁などの切れ目を残さないよう、切る基準をゆるめる
DOOR_CROP = (1180, 295, 1550, 745)  # 背景画像のうち、扉の向こうの空と港
RGB_PATH = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
                     [0, 1, 1], [0, 0, 1], [1, 0, 1], [1, 1, 1]], np.float32)


def decode_depth(image):
    """虹色の深度(黒=0m、白=無限遠)をメートルに戻す。復号の方法は xikhar/playbanana3 (MIT) と同じ。"""
    rgb = np.asarray(image.convert('RGB'), dtype=np.float32) / 255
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
    metres = np.minimum(10 * ((1 - np.minimum(position, .999)) ** -.5 - 1), FAR_M)
    metres[best > .28 ** 2] = np.nan
    return metres


def back_project(xx, yy, z, width, height):
    focal = height / (2 * np.tan(np.deg2rad(FOV / 2)))
    return np.stack([(xx - width / 2) * z / focal, (height / 2 - yy) * z / focal, -z], axis=-1)


def mesh(prefix, color_name, depth_name, push, edge_ratio):
    color, depth = Image.open(ROOT / color_name), Image.open(ROOT / depth_name)
    if color.size != depth.size:
        raise SystemExit(f'STOP: image sizes differ: {color.size}, {depth.size}')
    metres = decode_depth(depth)
    valid = float(np.isfinite(metres).mean())
    if valid < .95:
        raise SystemExit(f'STOP: only {valid:.1%} of depth pixels decoded')

    width, height = color.size
    z = metres[::STRIDE, ::STRIDE] * push
    z[z <= 0] = np.nan
    rows, cols = z.shape
    yy, xx = np.mgrid[:rows, :cols].astype(np.float32) * STRIDE + .5
    positions = back_project(xx, yy, z, width, height).reshape(-1, 3)
    uv = np.stack([xx / width, 1 - yy / height], axis=-1).reshape(-1, 2)

    ids = np.arange(rows * cols, dtype=np.uint32).reshape(rows, cols)
    tl, tr, bl, br = ids[:-1, :-1], ids[:-1, 1:], ids[1:, :-1], ids[1:, 1:]
    triangles = np.stack([tl, bl, tr, tr, bl, br], axis=-1).reshape(-1, 3)
    depths = z.ravel()[triangles]
    keep = np.isfinite(depths).all(axis=1) & (np.max(depths, axis=1) <= edge_ratio * np.min(depths, axis=1))
    vertices, index = np.unique(triangles[keep], return_inverse=True)
    for name, data, kind in [('position', positions[vertices], '<f4'), ('uv', uv[vertices], '<f4'),
                             ('index', index, '<u4')]:
        data.astype(kind).tofile(ROOT / f'{prefix}-{name}.bin')
    return dict(prefix=prefix, texture=color_name, vertices=len(vertices), triangles=int(keep.sum()),
                discarded_triangles=int((~keep).sum()), depth_valid_fraction=valid,
                depth_m_median=float(np.nanmedian(metres)))


def backdrop():
    """扉の向こうが回転で足りなくなる分を、空と港の切り抜きを左右に折り返して埋める1枚の板。"""
    image = Image.open(ROOT / 'bg_layer_0.png').convert('RGB')
    width, height = image.size
    left, top, right, bottom = DOOR_CROP
    image.crop(DOOR_CROP).save(ROOT / 'backdrop.jpg', quality=94)
    z = FAR_M * BACKGROUND_PUSH * 1.01
    corners, uvs = [], []
    for u, v in [(-1, 1.03), (2, 1.03), (-1, -.2), (2, -.2)]:  # v は上が 1
        px, py = left + u * (right - left), bottom - v * (bottom - top)
        corners.append(back_project(np.float32(px), np.float32(py), np.float32(z), width, height).tolist())
        uvs.append([u, v])
    return dict(texture='backdrop.jpg', position=corners, uv=uvs, index=[0, 2, 1, 1, 2, 3])


def build():
    meshes = [mesh('front', 'color.jpg', 'depth.png', 1.0, EDGE_RATIO),
              mesh('back', 'bg_layer_0.jpg', 'bgdepth.png', BACKGROUND_PUSH, BACK_EDGE_RATIO)]
    names = ('color.jpg', 'depth.png', 'bg_layer_0.jpg', 'bgdepth.png')
    result = dict(source='gemini-nano-banana-3 (prompts/)', input=list(Image.open(ROOT / 'color.jpg').size),
                  stride=STRIDE, vertical_fov=FOV, edge_depth_ratio=EDGE_RATIO, far_m=FAR_M,
                  background_push=BACKGROUND_PUSH, back_edge_depth_ratio=BACK_EDGE_RATIO, meshes=meshes, backdrop=backdrop(),
                  vertices=sum(m['vertices'] for m in meshes) + 4,
                  triangles=sum(m['triangles'] for m in meshes) + 2,
                  sha256={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names})
    (ROOT / 'mesh.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('sha256', 'backdrop')}))


if __name__ == '__main__':
    build()
