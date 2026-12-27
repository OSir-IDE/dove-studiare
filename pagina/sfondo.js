// Lo sfondo: l'Italia vista dall'orbita all'alba. Le luci sono le province, le scie gli studenti che cambiano provincia.
// Tutto è disegnato qui su un canvas, senza librerie né immagini. Coste e posizioni sono approssimate: servono al disegno.
const Sfondo = (() => {
  const STUDENTI_PER_SCIA = 600;
  const COSTE = [
    [7.53,43.78,7.78,43.81,8.03,43.88,8.23,44.05,8.48,44.3,8.93,44.4,9.21,44.3,9.4,44.26,9.83,44.06,10.03,44.03,10.23,43.87,10.3,43.55,10.49,43.3,10.5,42.93,10.75,42.92,10.88,42.76,11.13,42.55,11.1,42.38,11.29,42.41,11.79,42.09,12.22,41.77,12.62,41.45,13.04,41.23,13.57,41.21,13.93,41.02,14.05,40.79,14.25,40.83,14.32,40.57,14.76,40.67,14.98,40.35,15.27,40.03,15.63,40.07,15.78,39.81,16.03,39.36,16.21,38.93,15.83,38.62,15.9,38.42,15.64,38.22,15.65,38.02,16.06,37.92,16.26,38.23,16.58,38.45,16.55,38.69,16.62,38.82,17.1,38.9,17.13,39.08,17.15,39.4,16.95,39.5,16.52,39.66,16.53,39.87,16.72,40.2,16.83,40.36,17.2,40.46,17.9,40.26,17.98,40.05,18.36,39.8,18.5,40.15,18.25,40.46,17.98,40.65,17.3,40.95,16.87,41.13,16.28,41.32,15.92,41.62,16.18,41.88,15.88,41.93,15,42,14.72,42.12,14.4,42.35,14.22,42.47,13.89,42.95,13.73,43.31,13.62,43.55,13.52,43.62,12.92,43.92,12.57,44.07,12.28,44.42,12.38,44.8,12.54,44.95,12.3,45.22,12.4,45.42,12.65,45.5,12.88,45.59,13.14,45.67,13.4,45.68,13.54,45.77,13.75,45.62,13.9,45.63,13.8,45.8,13.6,45.97,13.65,46.18,13.38,46.3,13.7,46.52,13.2,46.55,12.75,46.64,12.38,46.7,12.3,46.9,12.13,47.05,11.65,46.99,11.17,46.96,10.98,46.77,10.48,46.86,10.47,46.55,10.1,46.6,10.05,46.42,10.15,46.25,9.95,46.36,9.7,46.3,9.45,46.48,9.28,46.48,9.25,46.23,9.02,46.03,8.93,45.85,8.8,45.99,8.6,46.12,8.43,46.3,8.45,46.46,8.2,46.3,8.03,46.1,7.88,45.92,7.55,45.97,7.1,45.87,6.83,45.83,6.8,45.7,7,45.52,7.12,45.25,6.65,45.1,6.75,44.92,7.02,44.83,6.9,44.55,6.9,44.35,7,44.23,7.35,44.12,7.67,44.17,7.5,43.93],
    [15.65,38.27,15.56,38.18,15.29,37.85,15.09,37.5,15.22,37.22,15.3,37.05,15.13,36.68,14.85,36.72,14.43,36.88,14.25,37.06,13.93,37.1,13.55,37.27,13.08,37.5,12.58,37.65,12.43,37.8,12.5,38.02,12.73,38.18,12.88,38.03,13.2,38.2,13.36,38.13,14.02,38.04,14.74,38.16,15.24,38.27],
    [8.2,40.97,8.42,40.84,8.8,40.93,9.19,41.24,9.55,41.13,9.62,40.93,9.8,40.55,9.72,40.35,9.71,39.94,9.63,39.3,9.52,39.11,9.12,39.21,9.02,38.98,8.65,38.87,8.38,39.03,8.38,39.3,8.46,39.6,8.5,39.88,8.38,40.03,8.47,40.3,8.3,40.56,8.13,40.73],
  ].map(v => v.reduce((r, x, i) => (i % 2 ? r.at(-1).push(x) : r.push([x]), r), []));

  // ---------------------------------------------------------------- geometria: chilometri attorno al centro dell'Italia
  const R = 6371, RAD = Math.PI / 180, LAT0 = 41.9 * RAD, LON0 = 12.4 * RAD;
  const s0 = Math.sin(LAT0), c0 = Math.cos(LAT0);
  function posizione(lon, lat, quota = 0) {
    const f = lat * RAD, l = lon * RAD - LON0, r = R + quota;
    const cf = Math.cos(f), sf = Math.sin(f), cl = Math.cos(l);
    return [r * cf * Math.sin(l), r * (sf * c0 - cf * s0 * cl), r * (sf * s0 + cf * c0 * cl) - R];
  }
  function dentro(lon, lat, costa) {
    let si = false;
    for (let i = 0, j = costa.length - 1; i < costa.length; j = i++) {
      const [xi, yi] = costa[i], [xj, yj] = costa[j];
      if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) si = !si;
    }
    return si;
  }
  // Numeri casuali sempre uguali: la scena è la stessa a ogni visita.
  let seme = 7;
  const caso = () => (seme = (seme * 16807) % 2147483647) / 2147483647;
  const misto = (a, b, t) => a + (b - a) * t;
  const morbido = t => t * t * (3 - 2 * t);

  return function avvia(tela, { testo, luoghi, viaggi, citta, alPassaggio, allaScelta }) {
    const vista = tela.getContext("2d");
    // Cielo e terra si ridisegnano solo se la telecamera si muove; scie e luci a ogni fotogramma.
    const fondale = document.createElement("canvas"), dietro = fondale.getContext("2d");
    let g = vista, inquadrato = "";
    const ridotto = matchMedia("(prefers-reduced-motion: reduce)");
    const terre = COSTE.map(c => c.map(([x, y]) => posizione(x, y)));
    const punti = [];
    for (let lat = 36.6, riga = 0; lat < 47.2; lat += .125, riga++)
      for (let lon = 6.5 + (riga % 2) * .084; lon < 18.7; lon += .168)
        if (COSTE.some(c => dentro(lon, lat, c))) {
          const vicina = Math.min(...Object.values(luoghi).map(([la, lo]) => Math.hypot(la - lat, (lo - lon) * .74)));
          punti.push({ p: posizione(lon, lat), calore: Math.exp(-((vicina / .22) ** 2)) });
        }
    const luci = Object.entries(luoghi).map(([codice, [lat, lon]]) => {
      const c = citta.find(x => x.codice === codice);
      return { codice, nome: c?.nome, p: posizione(lon, lat), forza: 0, meta: 0, x: 0, y: 0, c };
    });
    const perCodice = Object.fromEntries(luci.map(l => [l.codice, l]));

    // Una scia ogni 600 studenti, distribuite in proporzione: anche le tratte piccole hanno la loro parte.
    const scie = [], rotte = [];
    let resto = STUDENTI_PER_SCIA / 2;
    for (const [da, a, n] of viaggi) {
      const A = perCodice[da].p, B = perCodice[a].p, km = Math.hypot(A[0] - B[0], A[1] - B[1]);
      rotte.push({ a, A, B, km, n, lato: .06 });
      resto += n;
      for (; resto >= STUDENTI_PER_SCIA; resto -= STUDENTI_PER_SCIA) {
        scie.push({ a, A, B, km, lato: (caso() - .5) * .16, t: caso(), passo: 1 / (3.2 + km / 130 + caso() * 2), luce: 1 });
      }
    }
    const stelle = Array.from({ length: 220 }, () => [caso(), caso() ** 1.5, .4 + caso() * 1.1, .25 + caso() * .7]);

    // ---------------------------------------------------------------- telecamera
    let L = 0, H = 0, scala = 1, scorrimento = 0, cam = null, inPausa = false, coperto = false, prima = 0, richiesta = 0;
    let scelte = [], indicata = null;
    function inquadratura(s) {
      const largo = L >= 1100, accanto = L > H * 1.15, t = morbido(s);
      const fuoco = Math.min(1.25 * H, 2.1 * L);
      const libero = largo ? L - (L >= 1360 ? 868 : 820) : L;              // lo spazio accanto alla classifica
      const lontano = largo ? Math.max(fuoco * 1330 / (H * .92), fuoco * 1120 / libero) : 2300;
      return {
        fuoco, distanza: misto(accanto ? 1760 : 2250, lontano, t), alzo: misto(33, largo ? 72 : 60, t) * RAD,
        cx: misto(accanto ? L * .71 : L * .46, largo ? L - libero / 2 - 8 : L * .5, t), cy: misto(accanto ? H * .64 : Math.max(H * .66, testo.offsetTop + testo.offsetHeight + fuoco * .22), H * .5, t),
      };
    }
    let F, D, CX, CY, SA, CA;
    function punta(q) { F = q.fuoco; D = q.distanza; CX = q.cx; CY = q.cy; SA = Math.sin(q.alzo); CA = Math.cos(q.alzo); }
    function proietta(p, o) {
      const y = p[1] + D * CA, z = p[2] - D * SA;
      const fondo = y * CA - z * SA, su = y * SA + z * CA;
      o[0] = CX + F * p[0] / fondo; o[1] = CY - F * su / fondo; o[2] = fondo;
      return o;
    }
    function orizzonte() {
      const cy = -D * CA, cz = D * SA + R, d = Math.hypot(cy, cz), ny = cy / d, nz = cz / d;
      const k = R * R / d, r = R * Math.sqrt(1 - (R / d) ** 2), linea = [];
      for (let i = -48; i <= 48; i++) {
        const a = i / 48 * 80 * RAD, n = r * Math.cos(a);
        const o = proietta([r * Math.sin(a), k * ny + n * nz, k * nz - n * ny - R], [0, 0, 0]);
        if (o[2] > 50) linea.push([o[0], o[1]]);
      }
      return linea;
    }

    // ---------------------------------------------------------------- disegno
    function bagliore(colore) {
      const c = document.createElement("canvas"); c.width = c.height = 128;
      const x = c.getContext("2d"), s = x.createRadialGradient(64, 64, 0, 64, 64, 64);
      s.addColorStop(0, `rgba(255,250,235,1)`); s.addColorStop(.07, `rgba(${colore},.95)`);
      s.addColorStop(.22, `rgba(${colore},.32)`); s.addColorStop(.55, `rgba(${colore},.07)`); s.addColorStop(1, `rgba(${colore},0)`);
      x.fillStyle = s; x.fillRect(0, 0, 128, 128);
      return c;
    }
    const caldo = bagliore("255,154,118"), giallo = bagliore("255,225,77");
    const o1 = [0, 0, 0], o2 = [0, 0, 0];

    // Il cielo segue la curva della Terra: i colori dipendono dalla distanza dall'orizzonte.
    function cielo() {
      const linea = orizzonte(), n = linea.length;
      const [ax, ay] = linea[n >> 2], [bx, by] = linea[n >> 1], [ex, ey] = linea[n - 1 - (n >> 2)];
      const q = 2 * (ax * (by - ey) + bx * (ey - ay) + ex * (ay - by));
      const A = ax * ax + ay * ay, B = bx * bx + by * by, E = ex * ex + ey * ey;
      const ox = (A * (by - ey) + B * (ey - ay) + E * (ay - by)) / q, oy = (A * (ex - bx) + B * (ax - ex) + E * (bx - ax)) / q;
      const raggio = Math.hypot(bx - ox, by - oy), alto = by;
      g.fillStyle = "#070a2c"; g.fillRect(0, 0, L, H);
      if (alto > -H * .3) {
        const spesso = H * .62, c = g.createRadialGradient(ox, oy, raggio, ox, oy, raggio + spesso);
        [[0, "#ffd9a8"], [.012, "#ffb184"], [.05, "#f5768a"], [.13, "#b34a9a"], [.28, "#5c2f92"], [.5, "#291f6c"], [.78, "#10114a"], [1, "#070a2c"]].forEach(x => c.addColorStop(...x));
        g.fillStyle = c; g.fillRect(0, 0, L, H);
        // a sinistra è ancora notte: lì sta il titolo
        const notte = g.createLinearGradient(0, 0, L * .82, 0);
        [[0, "rgba(9,10,46,.93)"], [.45, "rgba(12,12,56,.8)"], [.75, "rgba(20,16,70,.35)"], [1, "rgba(20,16,70,0)"]].forEach(x => notte.addColorStop(...x));
        g.fillStyle = notte; g.fillRect(0, 0, L, H);
        if (L <= H * 1.15) {         // sul telefono il testo occupa tutta la larghezza
          const velo = g.createLinearGradient(0, 0, 0, alto);
          velo.addColorStop(0, "rgba(9,10,46,.6)"); velo.addColorStop(.7, "rgba(9,10,46,.45)"); velo.addColorStop(1, "rgba(9,10,46,0)");
          g.fillStyle = velo; g.fillRect(0, 0, L, H);
        }
        for (const [x, y, r, a] of stelle) {
          const sx = x * L, sy = y * H * .8, d = (raggio - Math.hypot(sx - ox, sy - oy)) / -spesso;
          if (d < .15) continue;
          g.globalAlpha = a * Math.min(1, d * 1.6); g.fillStyle = "#fff"; g.fillRect(sx, sy, r, r);
        }
        g.globalAlpha = 1;
        const sx = ox + (L * .8 - ox), sy = oy - Math.sqrt(Math.max(0, raggio ** 2 - sx ** 2 + 2 * sx * ox - ox ** 2)) + 6;
        const sole = g.createRadialGradient(sx, sy, 0, sx, sy, Math.max(L, H) * .5);
        [[0, "rgba(255,248,225,1)"], [.03, "rgba(255,225,165,.75)"], [.12, "rgba(255,160,115,.38)"], [.4, "rgba(255,100,120,.12)"], [1, "rgba(255,90,140,0)"]].forEach(x => sole.addColorStop(...x));
        g.fillStyle = sole; g.fillRect(0, 0, L, H);
      }
      // la Terra: chiara al bordo, dove c'è l'atmosfera, scura sotto
      const mare = g.createRadialGradient(ox, oy, Math.max(0, raggio - H * .8), ox, oy, raggio);
      [[0, "#070b2a"], [.5, "#0d1342"], [.85, "#1a1b5e"], [.96, "#3a2c86"], [.993, "#7d5cc0"], [1, "#e3b8e0"]].forEach(x => mare.addColorStop(...x));
      g.fillStyle = mare; g.beginPath(); g.arc(ox, oy, raggio, 0, 7); g.fill();
      if (alto > -H * .3) {        // il bordo si spegne sotto il titolo
        const ombra = g.createLinearGradient(0, 0, L * .6, 0);
        ombra.addColorStop(0, "rgba(9,10,46,.72)"); ombra.addColorStop(.6, "rgba(9,10,46,.5)"); ombra.addColorStop(1, "rgba(9,10,46,0)");
        g.fillStyle = ombra; g.fillRect(0, 0, L, H);
      }
    }
    function terra() {
      g.lineJoin = "round";
      for (const costa of terre) {
        // curve per i punti medi: la costa viene morbida
        const v = costa.map(p => proietta(p, [0, 0, 0])), m = v.map((a, i) => { const b = v[(i + 1) % v.length]; return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; });
        g.beginPath(); g.moveTo(...m.at(-1)); v.forEach((a, i) => g.quadraticCurveTo(a[0], a[1], ...m[i])); g.closePath();
        g.fillStyle = "rgba(74,82,190,.34)"; g.fill();
        g.strokeStyle = "rgba(150,165,255,.12)"; g.lineWidth = 7; g.stroke();
        g.strokeStyle = "rgba(180,192,255,.55)"; g.lineWidth = 1; g.stroke();
      }
      for (const { p, calore } of punti) {
        proietta(p, o1);
        const r = Math.max(1, F / o1[2] * 3.4);
        g.fillStyle = calore > .35 ? `rgba(255,190,150,${.35 + calore * .5})` : "rgba(160,172,255,.38)";
        g.fillRect(o1[0] - r / 2, o1[1] - r / 2, r, r);
      }
    }
    function inVolo(s, t, o) {       // arco sopra la mappa, più alto se il viaggio è lungo
      const [A, B] = [s.A, s.B], h = Math.sin(Math.PI * t), dx = B[0] - A[0], dy = B[1] - A[1];
      return proietta([A[0] + dx * t - dy * s.lato * h, A[1] + dy * t + dx * s.lato * h, misto(A[2], B[2], t) + h * s.km * .2], o);
    }
    function disegna(dt) {
      g.setTransform(scala, 0, 0, scala, 0, 0);
      punta(cam);
      const ora = [L, H, scala, F, D, CX, CY, SA].map(x => x.toFixed(3)).join();
      if (ora !== inquadrato) {
        inquadrato = ora; g = dietro; g.setTransform(scala, 0, 0, scala, 0, 0);
        cielo(); terra(); g = vista;
      }
      g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(fondale, 0, 0); g.setTransform(scala, 0, 0, scala, 0, 0);
      g.globalCompositeOperation = "lighter"; g.lineCap = "round";
      const accese = new Set(indicata ? [...scelte, indicata] : scelte);
      // Di una città scelta si vedono tutte le provenienze, anche a sfondo fermo.
      if (accese.size) for (const v of rotte) if (accese.has(v.a)) {
        g.strokeStyle = "rgba(255,225,77,.3)"; g.lineWidth = Math.min(5, .5 + v.n / 700);
        g.beginPath();
        for (let i = 0; i <= 14; i++) { inVolo(v, i / 14, o1); i ? g.lineTo(o1[0], o1[1]) : g.moveTo(o1[0], o1[1]); }
        g.stroke();
      }
      const fasci = {};                         // tratti della stessa tinta, disegnati insieme
      for (const s of scie) {
        s.t += dt * s.passo; if (s.t > 1.08) s.t = 0;
        const mia = accese.has(s.a), meta = accese.size ? (mia ? 1.5 : .1) : .8;
        s.luce += (meta - s.luce) * Math.min(1, dt * 6 + (dt ? 0 : 1));
        const testa = Math.min(1, s.t), coda = Math.max(0, s.t - .2);
        if (testa <= coda) continue;
        const a = Math.min(1, s.luce * (.25 + .75 * Math.sin(Math.PI * Math.min(1, testa))));
        inVolo(s, coda, o2);                    // tre tratti, sempre più chiari verso la testa
        for (let i = 1; i <= 3; i++) {
          inVolo(s, misto(coda, testa, i / 3), o1);
          const tono = Math.round(a * [0, .15, .4, .95][i] * 12);
          if (tono) { const v = fasci[(mia ? "m" : "a") + tono] ??= new Path2D(); v.moveTo(o2[0], o2[1]); v.lineTo(o1[0], o1[1]); }
          o2[0] = o1[0]; o2[1] = o1[1];
        }
      }
      for (const [k, v] of Object.entries(fasci)) {
        const mia = k[0] === "m";
        g.lineWidth = mia ? 1.8 : 1.2; g.strokeStyle = `rgba(${mia ? "255,225,77" : "255,176,140"},${k.slice(1) / 12})`; g.stroke(v);
      }
      for (const l of luci) {
        l.forza += (l.meta - l.forza) * Math.min(1, dt * 5 + (dt ? 0 : 1));
        proietta(l.p, o1); l.x = o1[0]; l.y = o1[1];
        const accesa = accese.has(l.codice), k = F / o1[2];
        const r = (l.c ? 14 + 74 * l.forza : 8) * k * (accesa ? 1.35 : 1);
        g.globalAlpha = accese.size && !accesa ? .45 : 1;
        g.drawImage(accesa ? giallo : caldo, l.x - r, l.y - r, 2 * r, 2 * r);
      }
      g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
      nomi(accese);
    }
    function nomi(accese) {
      const base = accese.size ? [...accese] : ["015", "058", "037", "063", "001", "082"].slice(0, L < 700 ? 4 : 6);
      g.font = `600 ${L < 700 ? 13 : 15}px "Titillium Web", "Segoe UI", sans-serif`; g.textBaseline = "middle";
      for (const codice of base) {
        const l = perCodice[codice]; if (!l) continue;
        const w = g.measureText(l.nome).width, x = Math.min(l.x + 13, L - w - 10), y = l.y - 13;
        if (accese.size) { g.fillStyle = "#ffe14d"; g.fillRect(x - 5, y - 12, w + 10, 24); g.fillStyle = "#0d1338"; }
        else { g.lineWidth = 4; g.strokeStyle = "rgba(9,13,48,.75)"; g.strokeText(l.nome, x, y); g.fillStyle = "#fff"; }
        g.fillText(l.nome, x, y + 1);
      }
    }

    // ---------------------------------------------------------------- tempo
    const fermo = () => inPausa || ridotto.matches;
    function fotogramma(ora) {
      richiesta = 0;
      const dt = Math.min(.05, (ora - prima) / 1000 || 0); prima = ora;
      const meta = inquadratura(ridotto.matches ? Math.round(scorrimento) : scorrimento);
      let distanza = 0;
      if (!cam || ridotto.matches) cam = meta;
      else for (const k in meta) { const manca = meta[k] - cam[k], quota = Math.abs(manca) / (Math.abs(meta[k]) + 1);
        cam[k] = quota < .0002 ? meta[k] : cam[k] + manca * Math.min(1, dt * 9); distanza += quota; }
      disegna(fermo() ? 0 : dt);
      if (!document.hidden && !coperto && (!fermo() || distanza > .0005)) chiedi();
    }
    const chiedi = () => { richiesta ||= requestAnimationFrame(fotogramma); };
    function misura() {
      L = tela.clientWidth; H = innerHeight; scala = Math.min(devicePixelRatio || 1, 1.75);
      tela.width = fondale.width = L * scala; tela.height = fondale.height = H * scala; inquadrato = ""; cam = null; chiedi();
    }
    const leggi = () => { scorrimento = Math.min(1, Math.max(0, scrollY / (H * .85))); chiedi(); };
    addEventListener("resize", () => { if (tela.clientWidth !== L || Math.abs(innerHeight - H) > 120) misura(); leggi(); });
    addEventListener("scroll", leggi, { passive: true });
    document.addEventListener("visibilitychange", () => { prima = performance.now(); chiedi(); });
    ridotto.addEventListener("change", chiedi);

    // Le luci si possono indicare e scegliere col mouse; da tastiera c'è la classifica, che fa le stesse cose.
    function sotto(e) {
      if (e.target !== tela) return null;
      let migliore = null, d = 22;
      for (const l of luci) { const q = Math.hypot(l.x - e.clientX, l.y - e.clientY); if (l.c && q < d) { d = q; migliore = l.codice; } }
      return migliore;
    }
    addEventListener("pointermove", e => {
      if (e.pointerType !== "mouse" || (e.target !== tela && !tela.dataset.sopra)) return;
      const c = sotto(e); tela.style.cursor = c ? "pointer" : ""; tela.dataset.sopra = c ? "si" : "";
      alPassaggio(c);
    }, { passive: true });
    tela.addEventListener("click", e => { const c = sotto(e); if (c) allaScelta(c); });

    misura(); leggi();
    return {
      scie: scie.length,
      valori(v) { const m = Math.max(...Object.values(v)) || 1; for (const l of luci) l.meta = l.c ? v[l.codice] / m : 0; chiedi(); },
      evidenzia(codici) { scelte = codici; chiedi(); },
      indica(codice) { if (indicata !== codice) { indicata = codice; chiedi(); } },
      pausa(si) { inPausa = si; prima = performance.now(); chiedi(); },
      copri(si) { coperto = si; prima = performance.now(); if (!si) chiedi(); },
    };
  };
})();
