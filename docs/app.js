import * as THREE from './vendor/three.module.min.js'


/* 猫の造船工房 進水式
   docs/data/ のメッシュは tools/build.py が作る。時刻 t(秒)を渡すと、その瞬間の画が決まる。 */
const DURATION = 15
const CHAPTERS = [[0, '一枚絵'], [1.6, '組み上げ'], [4.4, '工房'], [6.6, '進水'], [9.4, '夕暮れ'], [12.8, '見送り']]
const $ = id => document.getElementById(id)
const recording = new URLSearchParams(location.search).has('record')
if (recording) document.body.classList.add('recording')

// 画面の色をそのまま扱う(色空間の変換をしない)
THREE.ColorManagement.enabled = false

const shared = {
  uScale: {value: 1},      // 画面の大きさに合わせた木くずの大きさ
  uBuild: {value: 0},      // 0: 何もない → 1: 工房が組み上がった
  uDusk: {value: 0},       // 0: 朝 → 1: 夕暮れ
  uLamp: {value: [0, 1, 2, 3].map(() => new THREE.Vector3())},
  uLampOn: {value: [0, 0, 0, 0]},
}

// 夕暮れの色とランタンの光。表面の向きは Nano Banana 3 の法線マップを使う
const lighting = /* glsl */`
  uniform float uDusk;
  uniform vec3 uLamp[4];
  uniform float uLampOn[4];
  vec3 relight(vec3 base, vec3 world, vec3 n, float depth) {
    // 扉の向こう(8mより先)は夕焼けの空と海に変える
    float outside = smoothstep(8.0, 10.5, depth);
    vec3 night = base * mix(vec3(1.0), vec3(0.30, 0.29, 0.42), uDusk);
    for (int i = 0; i < 4; i++) {
      vec3 to = uLamp[i] - world;
      float d = length(to);
      float facing = 0.35 + 0.65 * max(dot(n, to / d), 0.0);
      night += base * vec3(1.55, 0.88, 0.38) * uLampOn[i] * facing / (1.0 + 1.7 * d * d);
    }
    float h = clamp(world.y / depth * 3.0 + 0.25, 0.0, 1.0);
    vec3 sky = mix(vec3(1.25, 0.62, 0.36), vec3(0.34, 0.33, 0.66), h);
    vec3 far = mix(base, base * sky, uDusk);
    return mix(night, far, outside);
  }`

const surfaceMaterial = (map, normalMap) => new THREE.ShaderMaterial({
  side: THREE.DoubleSide,
  uniforms: {...shared, uMap: {value: map}, uNormal: {value: normalMap}, uHasNormal: {value: normalMap ? 1 : 0},
    uOffset: {value: new THREE.Vector3()}},
  vertexShader: /* glsl */`
    uniform vec3 uOffset;
    varying vec2 vUv; varying vec3 vWorld; varying vec3 vHome; varying vec3 vNormal2;
    void main() {
      vUv = uv; vHome = position; vWorld = position + uOffset; vNormal2 = normal;
      gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
    }`,
  fragmentShader: /* glsl */`
    uniform sampler2D uMap; uniform sampler2D uNormal; uniform float uHasNormal; uniform float uBuild;
    varying vec2 vUv; varying vec3 vWorld; varying vec3 vHome; varying vec3 vNormal2;
    ${lighting}
    void main() {
      // 手前から奥へ順に面が現れる
      float front = pow(clamp((uBuild - 0.55) / 0.45, 0.0, 1.0), 2.0) * 11.0;
      float away = min(length(vHome), 10.0);
      if (away > front && uBuild < 1.0) discard;
      vec3 base = texture2D(uMap, vUv).rgb;
      vec3 n = normalize(vNormal2);
      if (uHasNormal > 0.5) {
        n = texture2D(uNormal, vUv).rgb * 2.0 - 1.0;
        n.x = -n.x;
        n = normalize(n);
      }
      vec3 color = relight(base, vWorld, n, -vHome.z);
      color += vec3(1.0, 0.72, 0.35) * (1.0 - smoothstep(0.0, 0.18, front - away)) * step(uBuild, 0.999);
      gl_FragColor = vec4(color, 1.0);
    }`,
})

try {
  const meta = await (await fetch('data/scene.json')).json()
  let loaded = 0
  const download = async name => {
    const response = await fetch('data/' + name)
    if (!response.ok) throw new Error(`${name} を読み込めません (HTTP ${response.status})`)
    const chunks = []
    for (const reader = response.body.getReader(); ;) {
      const {done, value} = await reader.read()
      if (done) break
      chunks.push(value)
      loaded += value.length
      $('progress').value = Math.min(1, loaded / meta.bytes)
    }
    return new Blob(chunks)
  }
  const texture = async name => {
    const url = URL.createObjectURL(await download(name))
    const result = await new THREE.TextureLoader().loadAsync(url)
    URL.revokeObjectURL(url)
    result.anisotropy = 8
    return result
  }
  const part = async name => {
    const [position, uv, index] = await Promise.all(['position', 'uv', 'index']
      .map(async kind => (await download(`${name}-${kind}.bin`)).arrayBuffer()))
    return [new Float32Array(position), new Float32Array(uv), new Uint32Array(index)]
  }
  const [color, normals, background, door] = await Promise.all(
    ['color.jpg', 'normals.jpg', 'background.jpg', 'doorway.jpg'].map(texture))
  const [fixed, boat, fill, objects, back] = await Promise.all(
    ['static', 'boat', 'fill', 'objects', 'background'].map(part))
  const scene = new THREE.Scene()

  const geometryOf = (position, uv, index) => {
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.BufferAttribute(position, 3))
    geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
    geometry.setIndex(new THREE.BufferAttribute(index, 1))
    return geometry
  }
  const add = (geometry, material) => {
    const mesh = new THREE.Mesh(geometry, material)
    mesh.frustumCulled = false
    scene.add(mesh)
    return mesh
  }

  add(geometryOf(...fixed), surfaceMaterial(color, normals))
  const boatMaterial = surfaceMaterial(color, normals)
  add(geometryOf(...boat), boatMaterial)
  add(geometryOf(...fill), boatMaterial)
  add(geometryOf(...objects), surfaceMaterial(color, normals))
  const backGeometry = geometryOf(...back)
  backGeometry.computeVertexNormals()
  add(backGeometry, surfaceMaterial(background, null))

  const plate = geometryOf(new Float32Array(meta.backdrop.position.flat()), new Float32Array(meta.backdrop.uv.flat()),
    new Uint32Array(meta.backdrop.index))
  plate.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(12).map((_, i) => i % 3 === 2 ? 1 : 0), 3))
  door.wrapS = THREE.MirroredRepeatWrapping
  add(plate, surfaceMaterial(door, null))

  // 船が出たあとに見えるレール。画像に写っている端から、扉の外まで延ばす
  const plank = (u, v, tint) => {
    const map = background.clone()
    map.offset.set(u, v)
    map.repeat.set(0.07, 0.035)
    return new THREE.MeshBasicMaterial({map, color: tint})
  }
  const railMaterials = [[plank(0.42, 0.16, 0x8d6a55), 0x8d6a55], [plank(0.5, 0.1, 0xc09a78), 0xc09a78]]
  const rails = new THREE.Group()
  const [left, right] = meta.rails
  for (const [x, y, z] of meta.rails) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.035, 7), railMaterials[0][0])
    rail.position.set(x, y - 0.008, z - 3.5)
    rails.add(rail)
  }
  for (let i = 0; i < 16; i++) {
    const tie = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.03, 0.1), railMaterials[1][0])
    tie.position.set((left[0] + right[0]) / 2, left[1] - 0.032, left[2] - i * 0.42)
    rails.add(tie)
  }
  scene.add(rails)

  // 木くず。工房の頂点を行き先にして、渦を巻きながら集まる
  const count = 160000
  const target = new Float32Array(count * 3)
  const pointUv = new Float32Array(count * 2)
  const seed = new Float32Array(count * 3)
  let state = 7
  const random = () => (state = (state * 48271) % 2147483647) / 2147483647
  const sources = [fixed, objects, boat]
  const sizes = sources.map(([position]) => position.length / 3)
  const total = sizes.reduce((a, b) => a + b)
  for (let i = 0; i < count; i++) {
    let v = Math.floor(random() * total)
    let k = 0
    while (v >= sizes[k]) v -= sizes[k++]
    target.set(sources[k][0].subarray(v * 3, v * 3 + 3), i * 3)
    pointUv.set(sources[k][1].subarray(v * 2, v * 2 + 2), i * 2)
    seed.set([random(), random(), random()], i * 3)
  }
  const chips = new THREE.BufferGeometry()
  chips.setAttribute('position', new THREE.BufferAttribute(target, 3))
  chips.setAttribute('uv', new THREE.BufferAttribute(pointUv, 2))
  chips.setAttribute('seed', new THREE.BufferAttribute(seed, 3))
  const points = new THREE.Points(chips, new THREE.ShaderMaterial({
    transparent: false,
    uniforms: {...shared, uMap: {value: color}},
    vertexShader: /* glsl */`
      attribute vec3 seed; uniform float uBuild; uniform float uScale;
      varying vec2 vUv; varying float vArrive; varying float vAway; varying float vSeed; varying float vAngle;
      void main() {
        vUv = uv; vSeed = seed.x; vAway = min(length(position), 10.0);
        float start = seed.x * 0.22 + clamp((position.y + 1.2) * 0.07, 0.0, 0.2);
        float arrive = smoothstep(start, start + 0.38, uBuild);
        vArrive = arrive;
        float spin = seed.y * 6.2832 + uBuild * 9.0 + (1.0 - arrive) * 5.0;
        float radius = 0.25 + seed.z * 1.5;
        vec3 swirl = vec3(cos(spin) * radius, -0.55 + seed.x * 1.5 + 0.2 * sin(spin * 2.0), -2.6 + sin(spin) * radius);
        vec3 p = mix(swirl, position, arrive);
        p.y += sin(arrive * 3.1416) * 0.35 * seed.z;
        vAngle = spin * 2.0;
        vec4 view = viewMatrix * vec4(p, 1.0);
        gl_PointSize = mix(5.0 + 9.0 * seed.z * seed.z, 7.0, arrive) * clamp(2.0 / -view.z, 0.45, 1.8) * uScale;
        gl_Position = projectionMatrix * view;
      }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uMap; uniform float uBuild;
      varying vec2 vUv; varying float vArrive; varying float vAway; varying float vSeed; varying float vAngle;
      void main() {
        float front = pow(clamp((uBuild - 0.55) / 0.45, 0.0, 1.0), 2.0) * 11.0;
        if (vAway < front || vAway >= 10.0 || uBuild >= 1.0) discard;
        // 飛んでいる間は、くるっと巻いた木くずの形
        vec2 q = gl_PointCoord - 0.5;
        float c = cos(vAngle), s = sin(vAngle);
        q = mat2(c, -s, s, c) * q;
        if (vArrive < 0.9 && abs(q.y - q.x * q.x * 1.6) > 0.2) discard;
        vec3 wood = mix(vec3(0.62, 0.40, 0.20), vec3(0.98, 0.80, 0.52), vSeed);
        gl_FragColor = vec4(mix(wood, texture2D(uMap, vUv).rgb, smoothstep(0.35, 0.95, vArrive)), 1.0);
      }`,
  }))
  points.frustumCulled = false
  scene.add(points)

  // ランタン。梁から2つ、壁に1つ、船の上に1つ
  const glow = document.createElement('canvas')
  glow.width = glow.height = 128
  const g = glow.getContext('2d')
  const gradient = g.createRadialGradient(64, 64, 2, 64, 64, 64)
  gradient.addColorStop(0, 'rgba(255,244,210,1)')
  gradient.addColorStop(0.16, 'rgba(255,190,90,0.95)')
  gradient.addColorStop(0.4, 'rgba(255,140,40,0.28)')
  gradient.addColorStop(1, 'rgba(255,120,20,0)')
  g.fillStyle = gradient
  g.fillRect(0, 0, 128, 128)
  const glowTexture = new THREE.CanvasTexture(glow)
  const boatTop = new THREE.Vector3(0.02, 0.17, -1.55)
  const homes = [new THREE.Vector3(-0.8, 0.52, -2.3), new THREE.Vector3(0.85, 0.52, -2.3),
    new THREE.Vector3(-1.35, 0.15, -3.8), boatTop]
  const sprites = homes.map(home => {
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({map: glowTexture, blending: THREE.AdditiveBlending,
      depthWrite: false, transparent: true}))
    sprite.position.copy(home)
    scene.add(sprite)
    return sprite
  })

  const renderer = new THREE.WebGLRenderer({antialias: true})
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace
  renderer.setClearColor(0x3d2a1a)
  const canvas = renderer.domElement
  $('stage').append(canvas)
  const camera = new THREE.PerspectiveCamera(meta.vertical_fov, 16 / 9, 0.03, 150)
  const half = Math.tan(THREE.MathUtils.degToRad(meta.vertical_fov / 2))
  const resize = () => {
    const {clientWidth: width, clientHeight: height} = $('stage')
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    renderer.setSize(width, height, false)
    shared.uScale.value = height * renderer.getPixelRatio() / 1080
    camera.aspect = width / height
    // 絵より横長の画面では上下を、縦長の画面では左右を切る
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(half * Math.min(1, meta.aspect / camera.aspect)))
    camera.updateProjectionMatrix()
  }
  new ResizeObserver(() => { resize(); draw(time) }).observe($('stage'))

  const ease = (a, b, t) => THREE.MathUtils.smoothstep(t, a, b)
  const radius = meta.focus_m
  let drag = [0, 0]
  let time = 0
  const draw = (t, clock = t) => {
    // 最初は1枚絵のまま見せ、一度木くずにほどけてから組み上がる
    shared.uBuild.value = t < 1.6 ? 1 - 0.8 * ease(0.8, 1.6, t) : Math.min(1, 0.2 + 0.8 * (t - 1.6) / 2.6)
    shared.uDusk.value = ease(9.2, 11.6, t)


    // 進水: 少しためてから、レールの上を加速して出ていく
    const slide = Math.pow(Math.min(1, Math.max(0, (t - 6.6) / 6.4)), 2.1)
    const offset = new THREE.Vector3(slide * 0.05, 0, -slide * 5.4)
    const bob = ease(10.5, 12, t) * Math.sin(clock * 2.4)
    offset.y += bob * 0.025
    offset.y += Math.sin(Math.max(0, t - 6.2) * 38) * 0.006 * (1 - ease(6.2, 6.8, t)) * (t > 6.2 ? 1 : 0)
    boatMaterial.uniforms.uOffset.value.copy(offset)
    rails.visible = t > 6.6
    for (const [material, tint] of railMaterials) {
      material.color.set(tint).multiply(new THREE.Color().setRGB(1 - 0.55 * shared.uDusk.value,
        1 - 0.62 * shared.uDusk.value, 1 - 0.6 * shared.uDusk.value))
    }

    // ランタンは夕暮れに1つずつ灯る
    homes.forEach((home, i) => {
      const on = ease(9.8 + i * 0.5, 10.4 + i * 0.5, t)
      const position = i === 3 ? home.clone().add(offset) : home
      shared.uLamp.value[i].copy(position)
      shared.uLampOn.value[i] = on * (0.93 + 0.07 * Math.sin(clock * 11 + i * 2.1))
      sprites[i].position.copy(position)
      sprites[i].scale.setScalar(0.001 + on * 0.34)
    })

    // カメラ: 組み上がりを正面で見せて、船の脇を抜けて扉へ寄り、最後に引いて見送る
    const dolly = ease(3.6, 7.0, t) * (1 - ease(10.2, 13.6, t))
    const side = Math.sin(ease(3.6, 8.4, t) * Math.PI)
    const position = new THREE.Vector3(0.12 * side - 0.12 * ease(11, 14.5, t), 0.12 * side + 0.05 * ease(11, 14.5, t),
      -0.42 * dolly + 0.35 * (1 - ease(1.6, 4.2, t)) * ease(0.8, 1.6, t))
    const focus = new THREE.Vector3(0.05, -0.05 * dolly, -radius - 2.4 * dolly)
    position.x += Math.sin(drag[0]) * radius
    position.y += Math.sin(drag[1]) * radius
    camera.position.copy(position)
    camera.lookAt(focus)
    camera.zoom = 1.15 + 0.08 * dolly
    camera.updateProjectionMatrix()
    renderer.render(scene, camera)
  }


  // 進行バー(進水レール)と場面の見出し
  const track = document.querySelector('.track')
  const play = $('play')
  const buttons = CHAPTERS.map(([at, label]) => {
    const item = document.createElement('li')
    item.style.left = `${at / DURATION * 100}%`
    const button = document.createElement('button')
    button.type = 'button'
    button.textContent = label
    button.onclick = () => { time = at + 0.01; setPlaying(true) }
    item.append(button)
    $('chapters').append(item)
    return button
  })
  let playing = true
  const setPlaying = value => { playing = value }
  play.onclick = () => {
    if (time >= DURATION) { time = 0; drag = [0, 0]; setPlaying(true) } else setPlaying(!playing)
  }
  const showProgress = () => {
    track.style.setProperty('--at', time / DURATION)
    const current = CHAPTERS.findLastIndex(([at]) => time >= at)
    buttons.forEach((button, i) => button.toggleAttribute('aria-current', false))
    buttons[current].setAttribute('aria-current', 'step')
    const state = time >= DURATION ? 'ended' : playing ? 'playing' : 'paused'
    if (play.dataset.state !== state) {
      play.dataset.state = state
      play.setAttribute('aria-label', {ended: 'もう一度見る', playing: '一時停止', paused: '再生'}[state])
    }
  }

  let pointer = null
  canvas.onpointerdown = event => { pointer = [event.clientX, event.clientY]; canvas.setPointerCapture(event.pointerId) }
  canvas.onpointerup = canvas.onpointercancel = () => { pointer = null }
  canvas.onpointermove = event => {
    if (!pointer) return
    drag = [THREE.MathUtils.clamp(drag[0] - (event.clientX - pointer[0]) * 0.0015, -0.2, 0.2),
      THREE.MathUtils.clamp(drag[1] + (event.clientY - pointer[1]) * 0.001, -0.08, 0.1)]
    pointer = [event.clientX, event.clientY]
  }
  canvas.ondblclick = () => { drag = [0, 0] }

  let manual = false
  let last
  const loop = now => {
    if (!manual) {
      if (playing) time = Math.min(DURATION, time + Math.min(0.1, (now - (last ?? now)) / 1000))
      draw(time, now / 1000)
      showProgress()
    }
    last = now
    requestAnimationFrame(loop)
  }
  // 録画と確認用: 時刻を指定して1コマを描く
  // 動画用の字幕。?record のときだけ出す
  const CAPTIONS = [[0.2, 1.6, '1枚の絵'], [1.8, 4.2, '深度で立体に'], [6.6, 9.2, '船だけ切り離して進水']]
  const caption = recording ? document.body.appendChild(Object.assign(document.createElement('p'), {className: 'caption'})) : null
  const setCaption = t => {
    if (!caption) return
    const hit = CAPTIONS.find(([a, b]) => t >= a && t < b)
    caption.textContent = hit ? hit[2] : ''
    caption.classList.toggle('on', !!hit)
  }
  window.show = {duration: DURATION, seek: t => { manual = true; time = t; draw(t); setCaption(t); showProgress() }}
  // 動きを減らす設定の人には、完成した工房の静止画から始める
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) playing = false
  resize()
  requestAnimationFrame(loop)
  document.body.classList.remove('loading')
} catch (error) {
  $('status').textContent = error.message
  throw error
}
