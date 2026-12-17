// The moving workers. Each worker is cut out of the photo and bent with WebGL.
// Coordinates are in pixels of the 1920 x 1080 hero photo.

{
  const $ = (i) => document.getElementById(i),
    ph = $("ph"),
    btn = $("pz"),
    SP = { A: ph.dataset.crewClean, B: ph.dataset.crewDirty },
    IW = 1920,
    IH = 1080;
  // each worker: box, feet line, height, body sway, tool line S>T, where the arm starts to move, and the movement
  const K = [
    {
      b: [1050, 150, 160, 165],
      pin: 292,
      h: 130,
      sx: 3.5,
      sy: 2,
      S: [1104, 196],
      T: [1180, 297],
      t: [-0.02, 0.26],
      p: [26, 44],
      f: 0.85,
      ph: 0,
      m: "push",
      a: 10,
    },
    {
      b: [1480, 175, 160, 165],
      pin: 312,
      h: 130,
      sx: -3.5,
      sy: 2,
      S: [1576, 236],
      T: [1508, 318],
      t: [-0.02, 0.26],
      p: [26, 44],
      f: 0.78,
      ph: 2.1,
      m: "push",
      a: 10,
    },
    {
      b: [1216, 34, 94, 130],
      pin: 148,
      h: 110,
      sx: 2.5,
      sy: 1,
      S: [1274, 90],
      T: [1296, 130],
      t: [0.05, 0.5],
      p: [22, 36],
      f: 0.42,
      ph: 1,
      m: "turn",
      a: 0.16,
    },
    {
      b: [1538, 468, 116, 88],
      pin: 548,
      h: 70,
      sx: -3,
      sy: 1,
      S: [1611, 510],
      T: [1564, 504],
      t: [0, 0.65],
      p: [30, 46],
      f: 0.62,
      ph: 0.6,
      m: "wipe",
      a: [8, 12],
    },
    {
      b: [862, 420, 96, 78],
      pin: 494,
      h: 60,
      sx: 2,
      sy: 1,
      S: [916, 466],
      T: [940, 444],
      t: [0, 0.75],
      p: [20, 34],
      f: 0.95,
      ph: 0,
      m: "circle",
      a: 6,
    },
    {
      b: [868, 625, 96, 118],
      pin: 737,
      h: 100,
      sx: 2.2,
      sy: 1,
      S: [902, 668],
      T: [944, 671],
      t: [0, 0.75],
      p: [26, 42],
      f: 0.88,
      ph: 2.4,
      m: "circle",
      a: 6,
    },
    {
      b: [1042, 690, 118, 215],
      pin: 885,
      h: 160,
      sx: 2,
      sy: 1.2,
      S: [1113, 760],
      T: [1143, 707],
      t: [-0.05, 0.3],
      p: [22, 40],
      f: 0.3,
      ph: 0,
      m: "turn",
      a: 0.075,
    },
  ];
  const ss = (a, b, x) => {
    x = Math.min(1, Math.max(0, (x - a) / (b - a)));
    return x * x * (3 - 2 * x);
  };
  const move = (k, x, y, t) => {
    const w = t * k.f * 6.283 + k.ph,
      s = Math.sin(w),
      c = Math.cos(w),
      dx = k.T[0] - k.S[0],
      dy = k.T[1] - k.S[1],
      L = Math.hypot(dx, dy),
      ux = dx / L,
      uy = dy / L,
      qx = x - k.S[0],
      qy = y - k.S[1];
    const g =
        ss(k.t[0], k.t[1], (qx * ux + qy * uy) / L) * (1 - ss(k.p[0], k.p[1], Math.abs(qx * uy - qy * ux))),
      u = Math.pow(Math.min(1, Math.max(0, (k.pin - y) / k.h)), 1.35);
    let X = k.sx * s * u,
      Y = k.sy * Math.abs(c) * u;
    if (k.m == "push") {
      X += ux * k.a * s * g;
      Y += uy * k.a * s * g;
    } else if (k.m == "wipe") {
      X += k.a[0] * Math.sin(w * 0.5) * g;
      Y += k.a[1] * s * g;
    } else if (k.m == "circle") {
      X += k.a * 0.8 * c * g;
      Y += k.a * s * g;
    } else {
      const r = k.a * s,
        C = Math.cos(r) - 1,
        S = Math.sin(r);
      X += (qx * C - qy * S) * g;
      Y += (qx * S + qy * C) * g;
    }
    return [x + X, y + Y];
  };
  const start = async () => {
    const load = (u) => {
      const i = new Image();
      i.src = u;
      return i.decode().then(() => i);
    };
    const [sa, sb, pa, pb] = await Promise.all([
      load(SP.A),
      load(SP.B),
      load(ph.dataset.houseClean),
      load(ph.dataset.houseDirty),
    ]);
    const gc = document.createElement("canvas"),
      fc = document.createElement("canvas"),
      gl = gc.getContext("webgl", { premultipliedAlpha: true, antialias: true });
    if (!gl) return;
    const sh = (t, s) => {
        const o = gl.createShader(t);
        gl.shaderSource(o, s);
        gl.compileShader(o);
        return o;
      },
      P = gl.createProgram();
    gl.attachShader(
      P,
      sh(
        gl.VERTEX_SHADER,
        "attribute vec2 p,q;varying vec2 u,b;void main(){u=(q-vec2(850.,30.))/vec2(870.,880.);b=p;gl_Position=vec4(p.x/960.-1.,1.-p.y/540.,0.,1.);}",
      ),
    );
    gl.attachShader(
      P,
      sh(
        gl.FRAGMENT_SHADER,
        "precision highp float;varying vec2 u,b;uniform sampler2D A,B;uniform float w;void main(){gl_FragColor=mix(texture2D(A,u),texture2D(B,u),clamp((b.x/1920.-w+.016)/.032,0.,1.));}",
      ),
    );
    gl.linkProgram(P);
    if (!gl.getProgramParameter(P, gl.LINK_STATUS)) return;
    gl.useProgram(P);
    [sa, sb].forEach((im, i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
      for (const [a, v] of [
        [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
        [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
        [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
      ])
        gl.texParameteri(gl.TEXTURE_2D, a, v);
      gl.uniform1i(gl.getUniformLocation(P, i ? "B" : "A"), i);
    });
    const N = 26,
      q = [],
      own = [],
      ix = [];
    K.forEach((k, n) => {
      const o = q.length / 2;
      for (let j = 0; j <= N; j++)
        for (let i = 0; i <= N; i++) {
          q.push(k.b[0] + (k.b[2] * i) / N, k.b[1] + (k.b[3] * j) / N);
          own.push(n);
        }
      for (let j = 0; j < N; j++)
        for (let i = 0; i < N; i++) {
          const a = o + j * (N + 1) + i;
          ix.push(a, a + 1, a + N + 1, a + 1, a + N + 2, a + N + 1);
        }
    });
    const pos = new Float32Array(q.length),
      attr = (n, d) => {
        const l = gl.getAttribLocation(P, n),
          f = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, f);
        gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW);
        gl.enableVertexAttribArray(l);
        gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0);
        return f;
      };
    attr("q", new Float32Array(q));
    const pbuf = attr("p", pos);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const uw = gl.getUniformLocation(P, "w");
    const x = fc.getContext("2d"),
      size = () => {
        const d = Math.min(2, devicePixelRatio || 1),
          W = Math.min(1920, Math.round(ph.clientWidth * d)),
          H = Math.round((W * 9) / 16);
        for (const c of [gc, fc]) {
          c.width = W;
          c.height = H;
        }
        gl.viewport(0, 0, W, H);
        x.setTransform(W / IW, 0, 0, W / IW, 0, 0);
      };
    const rn = (i, k) => {
      const v = Math.sin(i * k + 1) * 9973;
      return v - Math.floor(v);
    };
    const jet = (a, b, len, spread, n, t, v) => {
      const dx = b[0] - a[0],
        dy = b[1] - a[1],
        L = Math.hypot(dx, dy),
        ux = dx / L,
        uy = dy / L;
      const g = x.createLinearGradient(a[0], a[1], a[0] + ux * len, a[1] + uy * len);
      g.addColorStop(0, "rgba(255,255,255,.75)");
      g.addColorStop(0.55, "rgba(255,255,255,.3)");
      g.addColorStop(1, "rgba(255,255,255,0)");
      x.fillStyle = g;
      for (const m of [1, 0.55]) {
        const s = spread * m * (1 + 0.07 * Math.sin(t * 23 + m * 9));
        x.beginPath();
        x.moveTo(a[0] - uy * 1.5, a[1] + ux * 1.5);
        x.lineTo(a[0] + ux * len - uy * s, a[1] + uy * len + ux * s);
        x.lineTo(a[0] + ux * len + uy * s, a[1] + uy * len - ux * s);
        x.lineTo(a[0] + uy * 1.5, a[1] - ux * 1.5);
        x.fill();
      }
      x.lineCap = "round";
      for (let i = 0; i < n; i++) {
        const p = (rn(i, 2.71) + t * v * (0.8 + 0.4 * rn(i, 5.3))) % 1,
          o = (rn(i, 7.9) - 0.5) * 2 * spread * p,
          r = p * len * 1.05,
          l = 3 + 5 * rn(i, 3.7);
        x.strokeStyle = `rgba(255,255,255,${(0.85 * (1 - p * 0.75)).toFixed(2)})`;
        x.lineWidth = 0.8 + rn(i, 9.1) * 1.3;
        x.beginPath();
        x.moveTo(a[0] + ux * r - uy * o, a[1] + uy * r + ux * o);
        x.lineTo(a[0] + ux * (r + l) - uy * o * 1.05, a[1] + uy * (r + l) + ux * o * 1.05);
        x.stroke();
      }
      for (let i = 0; i < n / 3; i++) {
        const p = (rn(i, 4.3) + t * 1.5) % 1,
          e = [
            a[0] + ux * len + (rn(i, 6.1) - 0.5) * spread * 1.6,
            a[1] + uy * len + (rn(i, 8.7) - 0.5) * spread,
          ];
        x.fillStyle = `rgba(255,255,255,${(0.7 * (1 - p)).toFixed(2)})`;
        x.beginPath();
        x.arc(e[0] + (rn(i, 3.1) - 0.5) * 34 * p, e[1] + 40 * p * p - 12 * p, 1 + rn(i, 5.7) * 1.4, 0, 7);
        x.fill();
      }
    };
    const foam = (c, r, t, s) => {
      for (let i = 0; i < 16; i++) {
        const p = (rn(i, 3.9 + s) + t * 0.55) % 1,
          q = Math.sin(p * 3.1416);
        x.fillStyle = `rgba(255,255,255,${(0.8 * q).toFixed(2)})`;
        x.beginPath();
        x.arc(
          c[0] + (rn(i, 2.3 + s) - 0.5) * 2 * r,
          c[1] + (rn(i, 6.7 + s) - 0.5) * r * 0.5 + p * 5,
          Math.max(0.1, (0.6 + rn(i, 8.1) * 1.5) * q),
          0,
          7,
        );
        x.fill();
      }
    };
    const draw = (t) => {
      for (let i = 0; i < own.length; i++) {
        const m = move(K[own[i]], q[i * 2], q[i * 2 + 1], t);
        pos[i * 2] = m[0];
        pos[i * 2 + 1] = m[1];
      }
      gl.bindBuffer(gl.ARRAY_BUFFER, pbuf);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, pos);
      gl.uniform1f(uw, parseFloat(ph.style.getPropertyValue("--w")) / 100);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.drawElements(gl.TRIANGLES, ix.length, gl.UNSIGNED_SHORT, 0);
      x.clearRect(0, 0, IW, IH);
      const h = K[6],
        a = move(h, 1143, 706, t),
        b0 = move(h, 1128, 733, t);
      jet(a, [a[0] + (a[0] - b0[0]) * 5, a[1] + (a[1] - b0[1]) * 4.4], 118, 22, 70, t, 2.4);
      const r = K[2],
        c = move(r, 1298, 132, t),
        d = move(r, 1290, 118, t);
      jet(c, [c[0] + (c[0] - d[0]) * 3, c[1] + (c[1] - d[1]) * 3], 40, 13, 30, t, 2.6);
      foam(move(K[0], 1184, 306, t), 26, t, 0);
      foam(move(K[1], 1506, 324, t), 26, t, 1.3);
      foam(move(K[3], 1558, 520, t), 13, t, 2.2);
    };
    size();
    draw(0);
    gc.setAttribute("aria-hidden", "true");
    fc.setAttribute("aria-hidden", "true");
    const im = ph.querySelectorAll("img");
    im[0].src = pa.src;
    im[1].src = pb.src;
    ph.append(gc, fc);
    new ResizeObserver(() => {
      size();
      draw(T);
    }).observe(ph);
    let T = 0,
      last = 0,
      on = false,
      vis = true,
      raf = 0;
    const tick = (m) => {
        raf = 0;
        if (!on || !vis) return;
        T += Math.min(0.05, Math.max(0, (m - last) / 1000));
        last = m;
        draw(T);
        raf = requestAnimationFrame(tick);
      },
      go = () => {
        if (on && vis && !raf) {
          last = performance.now();
          raf = requestAnimationFrame(tick);
        }
      };
    new IntersectionObserver((e) => {
      vis = e[0].isIntersecting;
      go();
    }).observe(ph);
    $("wipe").addEventListener("input", () => {
      if (!on) draw(T);
    });
    ph.addEventListener("pointermove", () => {
      if (!on) draw(T);
    });
    const set = (v) => {
      on = v;
      btn.setAttribute("aria-label", v ? "Pause the crew" : "Play the crew");
      btn.firstElementChild.firstElementChild.setAttribute(
        "d",
        v ? "M4 3h3v10H4zM9 3h3v10H9z" : "M5 3l8 5-8 5z",
      );
      go();
    };
    btn.hidden = false;
    btn.addEventListener("click", () => set(!on));
    set(!matchMedia("(prefers-reduced-motion:reduce)").matches);
    if (!on) draw(T);
    window.__crew = (t) => {
      on = false;
      draw(t);
    };
  };
  start().catch(() => {});
}
