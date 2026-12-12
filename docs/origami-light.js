import * as THREE from './vendor/three.module.min.js'

export const origamiLighting = /* glsl */`
  uniform vec2 uPaperLight;
  uniform vec3 uPaperLamps[2];
  uniform vec2 uPaperLampPower;
  uniform vec3 uFlightLight;
  uniform float uFlightPower;

  float paperLamp(vec3 world, vec3 n, vec3 light, float spread) {
    vec3 ray = light - world;
    float d2 = dot(ray, ray);
    float facing = max(dot(n, ray * inversesqrt(max(d2, 0.0001))), 0.0);
    return (0.25 + 0.75 * facing) / (1.0 + spread * d2);
  }

  vec3 relightPaper(vec3 base, vec3 world, vec3 n, float depth, vec3 nightBase, float authored) {
    float dusk = uPaperLight.x;
    float night = uPaperLight.y;
    float sun = max(dot(n, normalize(vec3(-0.65, 0.25, 0.72))), 0.0);
    float moon = max(dot(n, normalize(vec3(-0.44, 0.75, 0.49))), 0.0);
    vec3 sunset = base * (vec3(0.65, 0.43, 0.46) + sun * vec3(0.44, 0.25, 0.15));
    vec3 moonlit = base * (vec3(0.18, 0.24, 0.38) + moon * vec3(0.34, 0.43, 0.57));
    vec3 paper = mix(mix(base, sunset, dusk), moonlit, night);
    float lamp = uPaperLampPower.x * paperLamp(world, n, uPaperLamps[0], 29.0)
               + uPaperLampPower.y * paperLamp(world, n, uPaperLamps[1], 29.0);
    float below = smoothstep(-0.07, 0.12, uFlightLight.y - world.y);
    vec3 sweep = mix(uFlightLight, world, vec3(0.46, 0.0, 0.0));
    float flight = uFlightPower * below * paperLamp(world, n, sweep, 5.2);
    float height = smoothstep(0.04, 0.44, world.y / max(depth, 0.01));
    vec3 duskSky = base * mix(vec3(1.02, 0.60, 0.48), vec3(0.54, 0.43, 0.64), height);
    vec3 nightSky = base * mix(vec3(0.27, 0.34, 0.53), vec3(0.085, 0.14, 0.35), height);
    vec3 sky = mix(mix(base, duskSky, dusk), nightSky, night);
    float far = smoothstep(28.0, 38.0, depth);
    vec3 authoredLight = nightBase * mix(0.83 + 0.20 * moon, 1.0, far);
    vec3 color = mix(mix(paper, sky, far), authoredLight, authored);
    color += lamp * vec3(1.17, 0.61, 0.26) * (0.22 + 0.78 * base);
    color += flight * vec3(0.85, 0.56, 0.33) * base;
    return color;
  }`

export function createOrigamiLighting(scene, glowTexture, back, stage, recording) {
  const uniforms = {
    uPaperLight: {value: new THREE.Vector2()},
    uPaperLamps: {value: [new THREE.Vector3(), new THREE.Vector3()]},
    uPaperLampPower: {value: new THREE.Vector2()},
    uFlightLight: {value: new THREE.Vector3()},
    uFlightPower: {value: 0},
    uSkyShift: {value: 0},
  }
  const light = uniforms.uPaperLight.value
  // Sample the existing scenery mesh so each lantern sits on the paper.
  const [positions, uv] = back
  const lanterns = [[0.355, 0.205], [0.642, 0.25]].map(([u, v], i) => {
    let nearest = 0
    let distance = Infinity
    for (let j = 0; j < uv.length; j += 2) {
      const d = (uv[j] - u) ** 2 + (uv[j + 1] - v) ** 2
      if (d < distance) {
        nearest = j / 2
        distance = d
      }
    }
    const lantern = new THREE.Group()
    lantern.position.fromArray(positions, nearest * 3)
    lantern.position.y += 0.045
    lantern.rotation.y = 0.37 + i * 0.47
    const paper = new THREE.MeshBasicMaterial({color: 0x887051, transparent: true})
    lantern.add(new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.033, 0.073, 6), paper))
    const frame = new THREE.MeshBasicMaterial({color: 0x423632, transparent: true})
    for (const y of [-0.039, 0.039]) {
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.009, 6), frame)
      cap.position.y = y
      lantern.add(cap)
    }
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({map: glowTexture, transparent: true,
      depthWrite: false, blending: THREE.AdditiveBlending}))
    glow.scale.setScalar(0.27)
    lantern.add(glow)
    scene.add(lantern)
    uniforms.uPaperLamps.value[i].copy(lantern.position).add(new THREE.Vector3(0, 0.065, 0.008))
    return {lantern, paper, frame, glow}
  })

  let seed = 109
  const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647
  const specks = new THREE.BufferGeometry()
  const positionsAndSeeds = Array.from({length: 88}, (_, i) => i < 68
    ? [(random() - 0.5) * 63, 3.3 + random() * 17.2, -39.2, random()]
    : [(random() - 0.5) * 2.9, -0.31 + random() * 0.49, -0.85 - random() * 3.5, random()])
  specks.setAttribute('position', new THREE.Float32BufferAttribute(positionsAndSeeds.flatMap(p => p.slice(0, 3)), 3))
  specks.setAttribute('phase', new THREE.Float32BufferAttribute(positionsAndSeeds.map(p => p[3]), 1))
  const dust = new THREE.Points(specks, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: {uPaperLight: uniforms.uPaperLight, uClock: {value: 0}, uPixelRatio: {value: 1}, uAssembly: {value: 0}},
    vertexShader: /* glsl */`
      attribute float phase;
      uniform float uClock, uPixelRatio;
      varying float vGlow, vStar;
      void main() {
        vec3 p = position;
        vStar = step(p.z, -10.0);
        float t = phase * 31.0 + uClock * (0.64 + phase * 0.66);
        p.xy += (1.0 - vStar) * vec2(0.13 * sin(t), 0.065 * cos(0.83 * t));
        vGlow = mix(0.25 + 0.54 * pow(0.5 + 0.5 * sin(t), 2.0), 0.42 + phase * 0.57, vStar);
        vec4 view = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * view;
        gl_PointSize = uPixelRatio * mix(clamp(12.5 / -view.z, 3.0, 11.0), 1.8 + 2.1 * phase, vStar);
      }`,
    fragmentShader: /* glsl */`
      uniform vec2 uPaperLight;
      uniform float uAssembly;
      varying float vGlow, vStar;
      void main() {
        float r = length(gl_PointCoord - 0.5) * 2.0;
        float core = 1.0 - smoothstep(0.07, 0.95, r);
        vec3 tint = mix(vec3(1.0, 0.72, 0.28), vec3(0.72, 0.85, 1.0), vStar);
        float strength = mix(max(0.2 * uPaperLight.x, uPaperLight.y), uPaperLight.y, vStar);
        gl_FragColor = vec4(tint, core * core * vGlow * strength * uAssembly);
      }`,
  }))
  dust.frustumCulled = false
  scene.add(dust)

  const modes = {auto: null, morning: [0, 0], dusk: [1, 0], night: [1, 1]}
  const previous = new THREE.Vector2()
  const target = new THREE.Vector2()
  let mode = 'auto'
  let changedAt = -Infinity
  const ease = (start, end, value) => THREE.MathUtils.smoothstep(value, start, end)

  if (!recording) {
    const picker = document.createElement('div')
    picker.className = 'light-picker'
    picker.setAttribute('role', 'group')
    picker.setAttribute('aria-label', '折り庭の時間帯')
    const buttons = Object.entries({auto: '自動', morning: '朝', dusk: '夕', night: '夜'}).map(([key, label]) => {
      const button = document.createElement('button')
      button.type = 'button'
      button.textContent = label
      button.setAttribute('aria-pressed', String(key === mode))
      button.onclick = () => {
        if (key === mode) return
        previous.copy(light)
        changedAt = performance.now()
        mode = key
        for (const [id, control] of buttons) control.setAttribute('aria-pressed', String(id === mode))
      }
      picker.append(button)
      return [key, button]
    })
    stage.before(picker)
  }

  return {
    uniforms,
    transitioning: () => Number.isFinite(changedAt),
    update(t, now, build, crane, pixelRatio) {
      const fixed = modes[mode]
      if (fixed) target.set(...fixed)
      else target.set(ease(7.0, 10.7, t), ease(11.0, 14.5, t))
      const progress = now === undefined ? 1 : ease(0, 680, now - changedAt)
      light.copy(previous).lerp(target, progress)
      if (progress === 1) changedAt = -Infinity
      const {x: dusk, y: night} = light
      stage.style.setProperty('--vignette', 0.18 * dusk + 0.58 * night)

      const assembled = ease(0.91, 1, build)
      lanterns.forEach(({lantern, paper, frame, glow}, i) => {
        const pulse = 0.93 + 0.048 * Math.sin(t * 1.86 + i * 2.1) + 0.022 * Math.sin(t * 3.1 + i)
        const lit = assembled * Math.max(dusk * 0.56, night) * pulse
        uniforms.uPaperLampPower.value.setComponent(i, lit)
        const opacity = assembled * ease(0.0, 0.27, dusk)
        lantern.visible = opacity > 0 && lit > 0
        paper.opacity = frame.opacity = opacity
        paper.color.setRGB(0.43 + lit * 0.66, 0.31 + lit * 0.38, 0.22 + lit * 0.14)
        glow.material.opacity = lit * 0.7
      })
      const offset = crane.uOffset.value
      uniforms.uFlightLight.value.copy(crane.uPivot.value).addScaledVector(offset, 0.78)
      uniforms.uFlightLight.value.x += offset.x * 0.46
      uniforms.uFlightLight.value.y -= 0.14
      uniforms.uFlightPower.value = ease(6.55, 7.7, t) * (1 - ease(8.6, 11.9, t)) * (0.47 + 0.72 * dusk)
      dust.visible = assembled * dusk > 0.01
      dust.material.uniforms.uClock.value = t
      dust.material.uniforms.uPixelRatio.value = pixelRatio
      dust.material.uniforms.uAssembly.value = assembled
    },
  }
}
