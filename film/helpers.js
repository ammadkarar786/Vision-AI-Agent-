// Deterministic math, easing, RNG, and shared Canvas 2D architectural/anatomical helpers

const clamp = function (x, a, b) {
  if (a === undefined) a = 0;
  if (b === undefined) b = 1;
  return Math.min(b, Math.max(a, x));
};

const lerp = function (a, b, p) {
  return a + (b - a) * p;
};

const span = function (t, a, b) {
  return clamp((t - a) / (b - a));
};

const easeOutCubic = function (p) {
  p = clamp(p);
  return 1 - Math.pow(1 - p, 3);
};

const easeInCubic = function (p) {
  p = clamp(p);
  return p * p * p;
};

const easeInOutCubic = function (p) {
  p = clamp(p);
  return p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
};

const easeOutBack = function (p, s) {
  if (s === undefined) s = 1.65;
  p = clamp(p);
  return 1 + (s + 1) * Math.pow(p - 1, 3) + s * Math.pow(p - 1, 2);
};

const stepped = function (p, steps) {
  return Math.floor(clamp(p) * steps) / steps;
};

function rng(seed) {
  var s = seed | 0;
  return function () {
    s |= 0;
    s = (s + 0x6D2B79F5) | 0;
    var r = Math.imul(s ^ (s >>> 15), 1 | s);
    r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r;
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
  };
}

const PALETTE = {
  bgA: '#0B1520',
  bgB: '#132A2E',
  surface: '#132232',
  surfaceDeep: '#0E1A26',
  cardEdge: 'rgba(207, 227, 245, 0.22)',
  fg: '#F4F7FA',
  muted: '#A7BACB',
  emerald: '#18D68F',
  amber: '#F3C969',
  coral: '#F05252',
  cyan: '#5CD2F7',
  sans: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  mono: 'ui-monospace, "SF Mono", Menlo, Consolas, monospace',
};

function getCanvasCtx(el) {
  var canvas = el.querySelector('canvas.scene');
  var ctx = canvas.getContext('2d');
  return { canvas: canvas, ctx: ctx, w: canvas.width, h: canvas.height };
}

function drawRoundRect(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

function drawBackdrop(ctx, w, h, variant) {
  // Always opaque base gradient
  var bg = ctx.createLinearGradient(0, 0, w, h);
  if (variant === 'barn') {
    bg.addColorStop(0, '#09121B');
    bg.addColorStop(0.55, '#0F1F29');
    bg.addColorStop(1, '#12292B');
  } else if (variant === 'tech') {
    bg.addColorStop(0, '#0B1520');
    bg.addColorStop(0.5, '#0D1C29');
    bg.addColorStop(1, '#11262D');
  } else if (variant === 'warm') {
    bg.addColorStop(0, '#0B141E');
    bg.addColorStop(0.6, '#12212E');
    bg.addColorStop(1, '#1B272A');
  } else {
    bg.addColorStop(0, PALETTE.bgA);
    bg.addColorStop(1, PALETTE.bgB);
  }
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Subtle architectural lighting glow
  var glow = ctx.createRadialGradient(w * 0.52, h * 0.22, 40, w * 0.52, h * 0.22, w * 0.65);
  glow.addColorStop(0, variant === 'warm' ? 'rgba(243, 201, 105, 0.10)' : 'rgba(24, 214, 143, 0.09)');
  glow.addColorStop(0.5, 'rgba(92, 210, 247, 0.04)');
  glow.addColorStop(1, 'rgba(11, 21, 32, 0)');
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, w, h);

  // Subtle drafting grid
  ctx.save();
  ctx.strokeStyle = 'rgba(207, 227, 245, 0.045)';
  ctx.lineWidth = 1;
  var step = 96;
  ctx.beginPath();
  for (var x = step; x < w; x += step) {
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
  }
  for (var y = step; y < h; y += step) {
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
  }
  ctx.stroke();
  ctx.restore();
}

function drawGlassCard(ctx, x, y, w, h, r, accentColor, fillAlpha) {
  if (r === undefined) r = 20;
  if (fillAlpha === undefined) fillAlpha = 0.88;
  ctx.save();
  ctx.shadowColor = 'rgba(0, 0, 0, 0.42)';
  ctx.shadowBlur = 32;
  ctx.shadowOffsetY = 14;
  drawRoundRect(ctx, x, y, w, h, r);
  var grad = ctx.createLinearGradient(x, y, x, y + h);
  grad.addColorStop(0, 'rgba(23, 40, 58, ' + fillAlpha + ')');
  grad.addColorStop(1, 'rgba(13, 24, 36, ' + Math.min(0.96, fillAlpha + 0.06) + ')');
  ctx.fillStyle = grad;
  ctx.fill();
  ctx.restore();

  ctx.save();
  drawRoundRect(ctx, x, y, w, h, r);
  ctx.lineWidth = 1.5;
  ctx.strokeStyle = accentColor ? accentColor : PALETTE.cardEdge;
  ctx.stroke();
  ctx.restore();

  // Crisp subtle top specular edge
  ctx.save();
  ctx.strokeStyle = 'rgba(244, 247, 250, 0.14)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x + r, y + 1.5);
  ctx.lineTo(x + w - r, y + 1.5);
  ctx.stroke();
  ctx.restore();
}

function drawPillBadge(ctx, x, y, text, color, bgColor, alignRight) {
  ctx.save();
  ctx.font = '700 17px ' + PALETTE.mono;
  var tw = ctx.measureText(text).width;
  var pw = tw + 30;
  var ph = 34;
  var bx = alignRight ? x - pw : x;
  drawRoundRect(ctx, bx, y, pw, ph, ph / 2);
  ctx.fillStyle = bgColor || 'rgba(11, 21, 32, 0.88)';
  ctx.fill();
  ctx.lineWidth = 1.5;
  ctx.strokeStyle = color;
  ctx.stroke();
  ctx.fillStyle = color;
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'left';
  ctx.fillText(text, bx + 15, y + ph / 2 + 1);
  ctx.restore();
  return pw;
}

function drawMistMotes(ctx, seed, tSec, x0, y0, w, h, count, color, maxAlpha) {
  var r = rng(seed);
  if (maxAlpha === undefined) maxAlpha = 0.22;
  ctx.save();
  for (var i = 0; i < count; i++) {
    var baseX = r();
    var baseY = r();
    var radius = 1.5 + r() * 4.0;
    var speedX = 14 + r() * 28;
    var speedY = -6 + r() * 14;
    var alpha = (0.25 + r() * 0.75) * maxAlpha;
    var px = x0 + ((baseX * w + tSec * speedX) % w + w) % w;
    var py = y0 + ((baseY * h + tSec * speedY + Math.sin(tSec * 1.4 + i) * 8) % h + h) % h;
    ctx.globalAlpha = alpha;
    ctx.fillStyle = color || '#DCEEF7';
    ctx.beginPath();
    ctx.arc(px, py, radius, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

function drawCameraUnit(ctx, x, y, angleDeg, statusColor, showCone, coneLen, scanPulse) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate((angleDeg * Math.PI) / 180);

  if (showCone) {
    var len = coneLen || 340;
    var spread = len * 0.36;
    var cGrad = ctx.createLinearGradient(26, 0, len, 0);
    var rgb = statusColor === PALETTE.amber ? '243,201,105' :
              statusColor === PALETTE.coral ? '240,82,82' :
              statusColor === PALETTE.cyan  ? '92,210,247' : '24,214,143';
    var baseA = 0.20 + (scanPulse ? 0.08 * Math.sin(scanPulse) : 0);
    cGrad.addColorStop(0, 'rgba(' + rgb + ',' + (baseA + 0.12).toFixed(3) + ')');
    cGrad.addColorStop(0.55, 'rgba(' + rgb + ',' + (baseA * 0.55).toFixed(3) + ')');
    cGrad.addColorStop(1, 'rgba(' + rgb + ',0)');
    ctx.fillStyle = cGrad;
    ctx.beginPath();
    ctx.moveTo(24, -8);
    ctx.lineTo(len, -spread);
    ctx.lineTo(len, spread);
    ctx.lineTo(24, 8);
    ctx.closePath();
    ctx.fill();

    ctx.strokeStyle = 'rgba(' + rgb + ',0.32)';
    ctx.lineWidth = 1.25;
    ctx.setLineDash([7, 7]);
    ctx.beginPath();
    ctx.moveTo(24, -8);
    ctx.lineTo(len, -spread);
    ctx.moveTo(24, 8);
    ctx.lineTo(len, spread);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Bracket mount
  ctx.fillStyle = '#33485C';
  drawRoundRect(ctx, -34, -22, 16, 44, 4);
  ctx.fill();

  // Housing body
  var bodyGrad = ctx.createLinearGradient(-22, -16, -22, 16);
  bodyGrad.addColorStop(0, '#CFDCE8');
  bodyGrad.addColorStop(0.5, '#8A9FB2');
  bodyGrad.addColorStop(1, '#4E6375');
  ctx.fillStyle = bodyGrad;
  drawRoundRect(ctx, -22, -15, 48, 30, 6);
  ctx.fill();
  ctx.strokeStyle = '#1E2E3D';
  ctx.lineWidth = 1.5;
  ctx.stroke();

  // Top visor hood
  ctx.fillStyle = '#2B3E50';
  drawRoundRect(ctx, -18, -19, 50, 7, 3);
  ctx.fill();

  // Lens ring
  ctx.fillStyle = '#0D1924';
  drawRoundRect(ctx, 20, -10, 10, 20, 3);
  ctx.fill();
  ctx.fillStyle = statusColor || PALETTE.emerald;
  ctx.beginPath();
  ctx.arc(27, 0, 4.2, 0, Math.PI * 2);
  ctx.fill();

  // Status LED on side
  ctx.fillStyle = statusColor || PALETTE.emerald;
  ctx.beginPath();
  ctx.arc(4, -7, 3.2, 0, Math.PI * 2);
  ctx.fill();

  ctx.restore();
}

// Grounded, anatomically proportional dairy cow (facing RIGHT by default)
function drawRealisticCow(ctx, opts) {
  var x = opts.x || 0;
  var y = opts.y || 0; // ground baseline (hooves touch y)
  var scale = opts.scale || 1;
  var breed = opts.breed || 'holstein';
  var phase = opts.walkPhase || 0;
  var flip = opts.flip ? -1 : 1;
  var hasNodules = Boolean(opts.hasNodules);
  var earTag = opts.earTag || '';
  var scanX = opts.scanX; // optional local X scan glow on cow
  var alpha = opts.alpha !== undefined ? opts.alpha : 1;
  var headBob = Math.sin(phase * 2) * 3.5;

  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.translate(x, y);
  ctx.scale(scale * flip, scale);

  // Soft ground contact shadow
  var shadowGrad = ctx.createRadialGradient(5, 2, 18, 5, 2, 165);
  shadowGrad.addColorStop(0, 'rgba(3, 8, 12, 0.62)');
  shadowGrad.addColorStop(0.65, 'rgba(3, 8, 12, 0.28)');
  shadowGrad.addColorStop(1, 'rgba(3, 8, 12, 0)');
  ctx.fillStyle = shadowGrad;
  ctx.beginPath();
  ctx.ellipse(0, 2, 165, 20, 0, 0, Math.PI * 2);
  ctx.fill();

  var isHolstein = breed === 'holstein';
  var coatTop = isHolstein ? '#F0F3F6' : '#B86A3B';
  var coatMid = isHolstein ? '#DFE5EA' : '#964E27';
  var coatBot = isHolstein ? '#B8C3CD' : '#6A3317';
  var legBack = isHolstein ? '#97A5B3' : '#5E2D15';
  var legFront = isHolstein ? '#CFD7DF' : '#8A4824';
  var hoofColor = '#1E2226';

  function drawLeg(hipX, hipY, strideAngle, isFront, isBackLayer) {
    var upperLen = 58;
    var lowerLen = 56;
    var a1 = strideAngle * 0.28;
    var a2 = isFront ? -Math.max(0, -strideAngle) * 0.35 + a1 * 0.3 : Math.max(0, strideAngle) * 0.28 + a1 * 0.3;
    var kneeX = hipX + Math.sin(a1) * upperLen;
    var kneeY = hipY + Math.cos(a1) * upperLen;
    var footX = kneeX + Math.sin(a2) * lowerLen;
    var footY = Math.min(0, kneeY + Math.cos(a2) * lowerLen);

    ctx.save();
    ctx.strokeStyle = isBackLayer ? legBack : legFront;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // Upper thigh/shoulder
    ctx.lineWidth = isFront ? 22 : 26;
    ctx.beginPath();
    ctx.moveTo(hipX, hipY);
    ctx.lineTo(kneeX, kneeY);
    ctx.stroke();

    // Lower cannon bone
    ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.moveTo(kneeX, kneeY);
    ctx.lineTo(footX, footY - 8);
    ctx.stroke();

    // Dark hoof
    ctx.fillStyle = hoofColor;
    ctx.beginPath();
    ctx.moveTo(footX - 9, footY - 12);
    ctx.lineTo(footX + 9, footY - 12);
    ctx.lineTo(footX + 12, footY + 1);
    ctx.lineTo(footX - 8, footY + 1);
    ctx.closePath();
    ctx.fill();

    // Optional knee/fetlock dark Holstein spot on front legs
    if (isHolstein && !isBackLayer) {
      ctx.fillStyle = 'rgba(28, 36, 46, 0.35)';
      ctx.beginPath();
      ctx.ellipse(kneeX, kneeY, 9, 12, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // Far legs first
  drawLeg(-92, -104, Math.sin(phase + Math.PI), false, true);
  drawLeg(68, -102, Math.sin(phase), true, true);

  // Tail behind hindquarters
  ctx.save();
  var tailSwing = Math.sin(phase * 1.4) * 14;
  ctx.strokeStyle = isHolstein ? '#D5DCE2' : '#5B2B14';
  ctx.lineWidth = 7;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(-124, -182);
  ctx.quadraticCurveTo(-150 + tailSwing * 0.4, -142, -142 + tailSwing, -84);
  ctx.stroke();
  ctx.fillStyle = isHolstein ? '#222A33' : '#33190B';
  ctx.beginPath();
  ctx.ellipse(-142 + tailSwing, -72, 10, 20, -0.15, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Udder (visible beneath hind belly)
  ctx.save();
  var udGrad = ctx.createRadialGradient(-44, -92, 6, -44, -92, 34);
  udGrad.addColorStop(0, '#E8BCC0');
  udGrad.addColorStop(1, '#B88488');
  ctx.fillStyle = udGrad;
  ctx.beginPath();
  ctx.ellipse(-44, -98, 32, 22, 0.1, 0, Math.PI * 2);
  ctx.fill();
  // Teats
  ctx.strokeStyle = '#C99599';
  ctx.lineWidth = 4.5;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(-56, -82); ctx.lineTo(-56, -70);
  ctx.moveTo(-36, -80); ctx.lineTo(-36, -69);
  ctx.stroke();
  ctx.restore();

  // Main body path (reused for Holstein patch clipping)
  function traceBody() {
    ctx.beginPath();
    ctx.moveTo(-126, -158);
    // Rump to back
    ctx.bezierCurveTo(-132, -206, -98, -216, -42, -208);
    if (isHolstein) {
      ctx.bezierCurveTo(10, -204, 48, -210, 82, -212);
    } else {
      // Sahiwal zebu wither hump
      ctx.bezierCurveTo(6, -204, 42, -208, 62, -234);
      ctx.bezierCurveTo(78, -252, 98, -242, 106, -214);
    }
    // Neck top to poll
    ctx.bezierCurveTo(118, -212, 134, -206, 154, -202);
    // Under neck / brisket dewlap
    ctx.bezierCurveTo(148, -162, 132, -138, 104, -108);
    // Chest & belly back to flank
    ctx.bezierCurveTo(76, -88, 8, -86, -54, -96);
    ctx.bezierCurveTo(-98, -102, -124, -124, -126, -158);
    ctx.closePath();
  }

  ctx.save();
  traceBody();
  var bGrad = ctx.createLinearGradient(0, -242, 0, -86);
  bGrad.addColorStop(0, coatTop);
  bGrad.addColorStop(0.55, coatMid);
  bGrad.addColorStop(1, coatBot);
  ctx.fillStyle = bGrad;
  ctx.fill();

  // Clip interior details to body
  ctx.clip();

  if (isHolstein) {
    ctx.fillStyle = '#1B242D';
    // Organic dairy Holstein patches
    ctx.beginPath();
    ctx.ellipse(-68, -172, 46, 36, -0.25, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.ellipse(38, -164, 52, 42, 0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.ellipse(110, -180, 28, 38, -0.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.ellipse(-122, -142, 22, 34, 0.2, 0, Math.PI * 2);
    ctx.fill();
  } else {
    // Warm dorsal light & darker flank/dewlap shading for Sahiwal
    var sahBack = ctx.createLinearGradient(0, -245, 0, -160);
    sahBack.addColorStop(0, 'rgba(243, 198, 148, 0.32)');
    sahBack.addColorStop(1, 'rgba(243, 198, 148, 0)');
    ctx.fillStyle = sahBack;
    ctx.fillRect(-140, -260, 310, 120);

    var sahDark = ctx.createRadialGradient(85, -135, 10, 85, -135, 75);
    sahDark.addColorStop(0, 'rgba(58, 22, 8, 0.42)');
    sahDark.addColorStop(1, 'rgba(58, 22, 8, 0)');
    ctx.fillStyle = sahDark;
    ctx.fillRect(-10, -210, 180, 130);
  }

  // Subtle rim highlight along top back
  ctx.strokeStyle = 'rgba(255, 250, 240, 0.28)';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(-110, -206);
  ctx.quadraticCurveTo(0, -212, 95, -212);
  ctx.stroke();

  // Optional LSD dermal nodules on flank / shoulder
  if (hasNodules) {
    var noduleCoords = [
      [-12, -168, 7.5], [8, -158, 6.5], [-4, -144, 8.0],
      [22, -172, 6.0], [-28, -154, 6.2], [44, -156, 5.8],
      [-18, -182, 5.5], [14, -134, 5.2], [62, -176, 5.4],
    ];
    for (var ni = 0; ni < noduleCoords.length; ni++) {
      var nc = noduleCoords[ni];
      ctx.fillStyle = isHolstein ? '#8C433B' : '#5B2214';
      ctx.beginPath();
      ctx.ellipse(nc[0], nc[1], nc[2], nc[2] * 0.85, 0.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = 'rgba(240, 120, 100, 0.65)';
      ctx.beginPath();
      ctx.ellipse(nc[0] - 1.5, nc[1] - 1.5, nc[2] * 0.42, nc[2] * 0.36, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Optional sweeping scan glow across the cow silhouette
  if (scanX !== undefined && scanX !== null) {
    var sg = ctx.createLinearGradient(scanX - 38, 0, scanX + 38, 0);
    sg.addColorStop(0, 'rgba(24, 214, 143, 0)');
    sg.addColorStop(0.5, 'rgba(24, 214, 143, 0.55)');
    sg.addColorStop(1, 'rgba(24, 214, 143, 0)');
    ctx.fillStyle = sg;
    ctx.fillRect(scanX - 42, -260, 84, 260);
  }
  ctx.restore();

  // Subtle body contour stroke for clean readability on dark backgrounds
  traceBody();
  ctx.strokeStyle = isHolstein ? 'rgba(230, 240, 248, 0.32)' : 'rgba(243, 201, 155, 0.25)';
  ctx.lineWidth = 1.6;
  ctx.stroke();

  // Near legs (on top of belly edge)
  drawLeg(-84, -104, Math.sin(phase), false, false);
  drawLeg(78, -102, Math.sin(phase + Math.PI), true, false);

  // Head assembly
  ctx.save();
  ctx.translate(154, -196 + headBob);
  ctx.rotate(0.18);

  // Small horn
  ctx.strokeStyle = '#D9D0C1';
  ctx.lineWidth = 6;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(2, -18);
  ctx.quadraticCurveTo(10, -34, 2, -40);
  ctx.stroke();

  // Head shape
  var hGrad = ctx.createLinearGradient(-10, -24, 48, 28);
  if (isHolstein) {
    hGrad.addColorStop(0, '#222C36');
    hGrad.addColorStop(0.58, '#1D2731');
    hGrad.addColorStop(1, '#D9E0E6');
  } else {
    hGrad.addColorStop(0, '#9E5329');
    hGrad.addColorStop(1, '#783B1A');
  }
  ctx.fillStyle = hGrad;
  ctx.beginPath();
  ctx.moveTo(-16, -20);
  ctx.quadraticCurveTo(14, -28, 36, -6);
  ctx.lineTo(54, 16);
  ctx.quadraticCurveTo(56, 34, 38, 36);
  ctx.lineTo(6, 26);
  ctx.quadraticCurveTo(-18, 12, -16, -20);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,0.22)';
  ctx.lineWidth = 1.4;
  ctx.stroke();

  // Muzzle
  ctx.fillStyle = isHolstein ? '#D8AEB2' : '#4E291D';
  ctx.beginPath();
  ctx.ellipse(45, 24, 13, 12, 0.3, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#1B181A';
  ctx.beginPath();
  ctx.ellipse(49, 22, 3.2, 2.2, 0.4, 0, Math.PI * 2);
  ctx.fill();

  // Eye
  ctx.fillStyle = '#0D1318';
  ctx.beginPath();
  ctx.arc(14, -4, 4.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#F4F7FA';
  ctx.beginPath();
  ctx.arc(15.5, -5.5, 1.5, 0, Math.PI * 2);
  ctx.fill();

  // Ear
  ctx.fillStyle = isHolstein ? '#222C36' : '#803F1D';
  ctx.beginPath();
  ctx.ellipse(-6, -12, 16, 7.5, -0.55, 0, Math.PI * 2);
  ctx.fill();

  // Yellow RFID ear tag
  ctx.fillStyle = PALETTE.amber;
  drawRoundRect(ctx, -18, -2, 16, 13, 3);
  ctx.fill();
  ctx.strokeStyle = '#6A4E10';
  ctx.lineWidth = 1.2;
  ctx.stroke();

  ctx.restore();

  // Optional crisp floating ear tag ID label above cow
  if (earTag) {
    ctx.save();
    ctx.scale(flip, 1); // keep text un-flipped
    ctx.font = '700 18px ' + PALETTE.mono;
    var tw = ctx.measureText(earTag).width;
    var bx = -tw / 2 - 14;
    var by = -282;
    drawRoundRect(ctx, bx, by, tw + 28, 32, 16);
    ctx.fillStyle = 'rgba(11, 21, 32, 0.90)';
    ctx.fill();
    ctx.strokeStyle = hasNodules ? PALETTE.amber : PALETTE.emerald;
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.fillStyle = hasNodules ? PALETTE.amber : PALETTE.emerald;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(earTag, 0, by + 17);
    ctx.restore();
  }

  ctx.restore();
}

// Grounded dairy farm handler guiding cows along the walk-through lane
function drawFarmer(ctx, x, y, scale, walkPhase) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);

  // Contact shadow
  ctx.fillStyle = 'rgba(3, 8, 12, 0.5)';
  ctx.beginPath();
  ctx.ellipse(0, 2, 42, 10, 0, 0, Math.PI * 2);
  ctx.fill();

  var stride = Math.sin(walkPhase) * 18;
  var armSwing = Math.sin(walkPhase + 0.5) * 8;

  // Legs + boots
  ctx.lineCap = 'round';
  ctx.lineWidth = 22;
  ctx.strokeStyle = '#243445';
  ctx.beginPath();
  ctx.moveTo(-6, -112); ctx.lineTo(-10 - stride * 0.6, -16);
  ctx.stroke();
  ctx.strokeStyle = '#2E4357';
  ctx.beginPath();
  ctx.moveTo(6, -112); ctx.lineTo(12 + stride * 0.6, -16);
  ctx.stroke();

  // Boots
  ctx.fillStyle = '#181E24';
  drawRoundRect(ctx, -20 - stride * 0.6, -16, 30, 16, 6);
  ctx.fill();
  drawRoundRect(ctx, 2 + stride * 0.6, -16, 30, 16, 6);
  ctx.fill();

  // Torso tunic & farm safety vest
  var torsoGrad = ctx.createLinearGradient(-28, -210, 28, -104);
  torsoGrad.addColorStop(0, '#3D6E7D');
  torsoGrad.addColorStop(1, '#264854');
  ctx.fillStyle = torsoGrad;
  drawRoundRect(ctx, -28, -208, 56, 108, 18);
  ctx.fill();

  // Subtle high-vis shoulder/chest stripe
  ctx.fillStyle = 'rgba(243, 201, 105, 0.78)';
  ctx.fillRect(-26, -162, 52, 8);
  ctx.fillStyle = 'rgba(243, 201, 105, 0.48)';
  ctx.fillRect(-26, -144, 52, 5);

  // Guiding arm + gentle herding stick
  ctx.strokeStyle = '#335E6C';
  ctx.lineWidth = 14;
  ctx.beginPath();
  ctx.moveTo(14, -190);
  ctx.lineTo(44, -158 + armSwing * 0.4);
  ctx.lineTo(68, -168 + armSwing * 0.3);
  ctx.stroke();

  // Hand
  ctx.fillStyle = '#B88462';
  ctx.beginPath();
  ctx.arc(70, -168 + armSwing * 0.3, 7, 0, Math.PI * 2);
  ctx.fill();

  // Guiding staff pointing calmly ahead
  ctx.strokeStyle = '#B89566';
  ctx.lineWidth = 4.5;
  ctx.beginPath();
  ctx.moveTo(58, -152 + armSwing * 0.3);
  ctx.lineTo(148, -186 + armSwing * 0.2);
  ctx.stroke();

  // Head + cap
  ctx.fillStyle = '#B88462';
  ctx.beginPath();
  ctx.arc(2, -234, 21, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#1E3A34';
  ctx.beginPath();
  ctx.arc(0, -240, 22, Math.PI, Math.PI * 2);
  ctx.fill();
  // Cap brim facing right
  ctx.beginPath();
  ctx.moveTo(12, -240);
  ctx.lineTo(36, -236);
  ctx.lineTo(34, -231);
  ctx.lineTo(6, -233);
  ctx.closePath();
  ctx.fill();

  ctx.restore();
}

function drawCopyEntrance(el, localT, startFrac, endFrac, slidePx) {
  var copy = el.querySelector('.copy-overlay');
  if (!copy) return;
  if (startFrac === undefined) startFrac = 0.0;
  if (endFrac === undefined) endFrac = 0.2;
  if (slidePx === undefined) slidePx = 22;
  var k = easeOutCubic(span(localT, startFrac, endFrac));
  copy.style.opacity = lerp(0.92, 1.0, k).toFixed(4);
  copy.style.transform = 'translateY(' + lerp(slidePx, 0, k).toFixed(2) + 'px)';
}

function drawCopyEntranceFromZero(el, localT, startFrac, endFrac, slidePx) {
  var copy = el.querySelector('.copy-overlay');
  if (!copy) return;
  var k = easeOutCubic(span(localT, startFrac, endFrac));
  copy.style.opacity = k.toFixed(4);
  copy.style.transform = 'translateY(' + lerp(slidePx || 24, 0, k).toFixed(2) + 'px)';
}
