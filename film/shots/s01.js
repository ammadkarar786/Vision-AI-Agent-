// Shot 1 (0.0-4.5s): Walk-Through Scanning Lane
// Perspective dairy shed corridor, farmer guiding Holstein + Sahiwal cows past fixed multi-angle cameras + GPS scrubbing
register('s01', {
  draw: function (p, el, secs) {
    var g = getCanvasCtx(el);
    var ctx = g.ctx, w = g.w, h = g.h;

    drawBackdrop(ctx, w, h, 'barn');

    // Subtle slow dolly-in around center of scanning archway
    var zoom = lerp(1.0, 1.045, easeInOutCubic(p));
    ctx.save();
    ctx.translate(w * 0.52, h * 0.52);
    ctx.scale(zoom, zoom);
    ctx.translate(-w * 0.52, -h * 0.52);

    // Architectural shed roof beams & corrugated awning
    var roofGrad = ctx.createLinearGradient(0, 0, 0, 220);
    roofGrad.addColorStop(0, '#091119');
    roofGrad.addColorStop(1, '#162834');
    ctx.fillStyle = roofGrad;
    ctx.fillRect(0, 0, w, 170);

    // Slanted steel truss rafters
    ctx.strokeStyle = 'rgba(130, 165, 190, 0.22)';
    ctx.lineWidth = 4;
    for (var rx = -60; rx <= w + 120; rx += 220) {
      ctx.beginPath();
      ctx.moveTo(rx, 0);
      ctx.lineTo(rx + 60, 170);
      ctx.stroke();
    }

    // Warm overhead barn light fixtures + soft light cones
    var lampXs = [320, 980, 1600];
    for (var li = 0; li < lampXs.length; li++) {
      var lx = lampXs[li];
      var cone = ctx.createLinearGradient(lx, 170, lx, 780);
      cone.addColorStop(0, 'rgba(243, 201, 105, 0.20)');
      cone.addColorStop(0.55, 'rgba(243, 201, 105, 0.05)');
      cone.addColorStop(1, 'rgba(243, 201, 105, 0)');
      ctx.fillStyle = cone;
      ctx.beginPath();
      ctx.moveTo(lx - 70, 170);
      ctx.lineTo(lx - 310, 780);
      ctx.lineTo(lx + 310, 780);
      ctx.lineTo(lx + 70, 170);
      ctx.closePath();
      ctx.fill();

      // Lamp housing bar
      ctx.fillStyle = '#2A3F50';
      drawRoundRect(ctx, lx - 66, 160, 132, 16, 6);
      ctx.fill();
      ctx.fillStyle = '#FDE5A8';
      drawRoundRect(ctx, lx - 54, 171, 108, 6, 3);
      ctx.fill();
    }

    // Back wall siding & shed windows
    ctx.fillStyle = '#0D1A25';
    ctx.fillRect(0, 170, w, 460);
    // Horizontal corrugated shed ribs
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.06)';
    ctx.lineWidth = 2;
    for (var wy = 210; wy < 620; wy += 36) {
      ctx.beginPath();
      ctx.moveTo(0, wy);
      ctx.lineTo(w, wy);
      ctx.stroke();
    }
    // High shed ventilation louvers glowing cool twilight teal
    for (var vx = 120; vx < 1760; vx += 340) {
      var vGrad = ctx.createLinearGradient(vx, 220, vx, 360);
      vGrad.addColorStop(0, 'rgba(92, 210, 247, 0.14)');
      vGrad.addColorStop(1, 'rgba(19, 42, 46, 0.04)');
      ctx.fillStyle = vGrad;
      drawRoundRect(ctx, vx, 220, 220, 128, 8);
      ctx.fill();
      ctx.strokeStyle = 'rgba(167, 186, 203, 0.14)';
      ctx.lineWidth = 2;
      ctx.stroke();
      for (var ly = 248; ly < 340; ly += 26) {
        ctx.beginPath();
        ctx.moveTo(vx + 8, ly);
        ctx.lineTo(vx + 212, ly);
        ctx.stroke();
      }
    }

    // Wet concrete shed walkway floor (perspective sheen)
    var floorY = 630;
    var floorGrad = ctx.createLinearGradient(0, floorY, 0, h);
    floorGrad.addColorStop(0, '#1B2B38');
    floorGrad.addColorStop(0.28, '#172531');
    floorGrad.addColorStop(1, '#0A1219');
    ctx.fillStyle = floorGrad;
    ctx.fillRect(0, floorY, w, h - floorY);

    // Concrete slab seams
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.07)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, floorY);
    ctx.lineTo(w, floorY);
    ctx.moveTo(0, 790);
    ctx.lineTo(w, 790);
    ctx.stroke();
    for (var sx = 180; sx < w; sx += 260) {
      ctx.beginPath();
      ctx.moveTo(sx, floorY);
      ctx.lineTo(sx - 90 + (sx - 960) * 0.14, h);
      ctx.stroke();
    }

    // Emerald lane direction arrows painted on concrete floor
    var laneY = 746;
    for (var ax = 190; ax < 1750; ax += 260) {
      var arrowGlow = 0.22 + 0.14 * Math.sin(secs * 3.0 - ax * 0.01);
      ctx.strokeStyle = 'rgba(24, 214, 143, ' + arrowGlow.toFixed(3) + ')';
      ctx.lineWidth = 6;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(ax, laneY - 12);
      ctx.lineTo(ax + 26, laneY);
      ctx.lineTo(ax, laneY + 12);
      ctx.stroke();
    }

    // BACK galvanized steel cattle-race railing (behind cows)
    var backPostYs = [465, 535, 610];
    ctx.strokeStyle = '#536A7E';
    ctx.lineWidth = 10;
    for (var bx = 90; bx <= 1830; bx += 220) {
      ctx.beginPath();
      ctx.moveTo(bx, 420);
      ctx.lineTo(bx, floorY + 28);
      ctx.stroke();
    }
    ctx.strokeStyle = '#6A8399';
    ctx.lineWidth = 7;
    for (var bi = 0; bi < backPostYs.length; bi++) {
      ctx.beginPath();
      ctx.moveTo(0, backPostYs[bi]);
      ctx.lineTo(w, backPostYs[bi]);
      ctx.stroke();
    }

    // Ambient evaporative mist cooling motes drifting across corridor
    drawMistMotes(ctx, 101, secs, 0, 180, w, 580, 42, '#DCEEF7', 0.20);

    // Back pillar of Smart Scanning Archway (behind cows)
    var archX = 990;
    var archW = 290;
    ctx.fillStyle = '#1E3142';
    drawRoundRect(ctx, archX + archW - 22, 238, 30, 455, 8);
    ctx.fill();
    ctx.strokeStyle = 'rgba(24, 214, 143, 0.35)';
    ctx.lineWidth = 2;
    ctx.stroke();

    // Soft glowing floor reflection directly beneath scanning archway
    var archGlow = ctx.createRadialGradient(archX + archW / 2, 742, 20, archX + archW / 2, 742, 240);
    archGlow.addColorStop(0, 'rgba(24, 214, 143, 0.28)');
    archGlow.addColorStop(1, 'rgba(24, 214, 143, 0)');
    ctx.fillStyle = archGlow;
    ctx.beginPath();
    ctx.ellipse(archX + archW / 2, 742, 240, 46, 0, 0, Math.PI * 2);
    ctx.fill();

    // Walking sequence: Farmer -> Sahiwal Cow #B-204 (inside archway) -> Holstein Cow #B-198 (ahead)
    var walkDist = lerp(-40, 210, easeInOutCubic(p));
    var phase = secs * 4.2;
    var scanSweep = lerp(-150, 150, (secs * 0.55) % 1);

    // Lead Holstein cow exiting archway
    drawRealisticCow(ctx, {
      x: 1470 + walkDist * 0.85,
      y: 744,
      scale: 1.05,
      breed: 'holstein',
      walkPhase: phase + 1.2,
      hasNodules: false,
      earTag: 'COW #B-198',
    });

    // Focus Sahiwal cow #B-204 passing squarely through the Smart Scanning Archway
    var cow2X = 950 + walkDist * 0.9;
    var inArch = cow2X > archX - 100 && cow2X < archX + archW + 100;
    drawRealisticCow(ctx, {
      x: cow2X,
      y: 748,
      scale: 1.12,
      breed: 'sahiwal',
      walkPhase: phase,
      hasNodules: true,
      earTag: '',
      scanX: inArch ? scanSweep : null,
    });

    // Farmer calmly walking behind/guiding the herd
    drawFarmer(ctx, 410 + walkDist * 0.82, 760, 1.12, phase + 0.6);

    // FRONT galvanized steel railing (partial depth rails, left and right of archway so arch view stays clear)
    var frontRails = [598, 668];
    ctx.strokeStyle = 'rgba(130, 158, 182, 0.55)';
    ctx.lineWidth = 7;
    for (var fi = 0; fi < frontRails.length; fi++) {
      ctx.beginPath();
      ctx.moveTo(0, frontRails[fi]);
      ctx.lineTo(archX - 120, frontRails[fi]);
      ctx.moveTo(archX + archW + 110, frontRails[fi]);
      ctx.lineTo(w, frontRails[fi]);
      ctx.stroke();
    }
    ctx.strokeStyle = 'rgba(98, 124, 148, 0.72)';
    ctx.lineWidth = 10;
    var frontPosts = [160, 480, 770, 1430, 1740];
    for (var fpi = 0; fpi < frontPosts.length; fpi++) {
      ctx.beginPath();
      ctx.moveTo(frontPosts[fpi], 566);
      ctx.lineTo(frontPosts[fpi], 810);
      ctx.stroke();
    }

    // FOREGROUND Smart Scanning Archway Frame (overhead gantry + front pillar)
    var archGrad = ctx.createLinearGradient(archX, 210, archX + archW, 210);
    archGrad.addColorStop(0, '#1B3042');
    archGrad.addColorStop(0.5, '#294458');
    archGrad.addColorStop(1, '#1B3042');
    ctx.fillStyle = archGrad;
    drawRoundRect(ctx, archX - 18, 224, archW + 52, 46, 12);
    ctx.fill();
    ctx.strokeStyle = PALETTE.emerald;
    ctx.lineWidth = 2.2;
    ctx.stroke();

    // Left front upright gantry column
    ctx.fillStyle = '#243C4F';
    drawRoundRect(ctx, archX - 18, 240, 32, 535, 8);
    ctx.fill();
    ctx.strokeStyle = 'rgba(24, 214, 143, 0.55)';
    ctx.lineWidth = 2;
    ctx.stroke();

    // Top gantry status label
    ctx.font = '700 18px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.emerald;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('SMART SCANNING ARCHWAY', archX + archW / 2 + 8, 247);

    // Sweeping vertical volumetric scan curtain inside archway
    var curtainX = archX + 40 + ((secs * 120) % (archW - 60));
    var curtGrad = ctx.createLinearGradient(curtainX - 42, 0, curtainX + 42, 0);
    curtGrad.addColorStop(0, 'rgba(24, 214, 143, 0)');
    curtGrad.addColorStop(0.5, 'rgba(24, 214, 143, 0.34)');
    curtGrad.addColorStop(1, 'rgba(24, 214, 143, 0)');
    ctx.fillStyle = curtGrad;
    ctx.fillRect(curtainX - 42, 270, 84, 490);
    ctx.strokeStyle = 'rgba(24, 214, 143, 0.85)';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(curtainX, 270);
    ctx.lineTo(curtainX, 760);
    ctx.stroke();

    // 3 fixed IP67 cameras: Overhead, Side Flank, Low-Angle Udder/Hoof
    drawCameraUnit(ctx, archX + archW * 0.5 + 8, 286, 90, PALETTE.emerald, true, 410, secs * 5);
    drawCameraUnit(ctx, archX + 12, 472, 12, PALETTE.emerald, true, 300, secs * 5 + 1.2);
    drawCameraUnit(ctx, archX + 12, 680, -8, PALETTE.cyan, true, 260, secs * 5 + 2.4);

    // Subtle RFID wave rings at arch pillar
    for (var ri = 0; ri < 3; ri++) {
      var rp = ((secs * 0.9 + ri * 0.33) % 1);
      ctx.strokeStyle = 'rgba(92, 210, 247, ' + ((1 - rp) * 0.65).toFixed(3) + ')';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(archX + 14, 385, 16 + rp * 64, -0.75, 0.75);
      ctx.stroke();
    }
    ctx.fillStyle = '#0D1C29';
    drawRoundRect(ctx, archX - 58, 355, 68, 56, 8);
    ctx.fill();
    ctx.strokeStyle = PALETTE.cyan;
    ctx.lineWidth = 1.8;
    ctx.stroke();
    ctx.fillStyle = PALETTE.cyan;
    ctx.font = '700 14px ' + PALETTE.mono;
    ctx.textAlign = 'center';
    ctx.fillText('RFID', archX - 24, 385);

    // Draw floating COW #B-204 tag above archway pillar so nothing occludes it
    drawPillBadge(ctx, cow2X - 88, 392, 'COW #B-204', PALETTE.amber, 'rgba(11, 21, 32, 0.94)');

    ctx.restore(); // end dolly-in transform

    // Top-right HUD Telemetry Card: EXIF / GPS Metadata Scrubbing
    var cardX = 1320;
    var cardY = 58;
    var cardW = 504;
    var cardH = 196;
    drawGlassCard(ctx, cardX, cardY, cardW, cardH, 18, 'rgba(92, 210, 247, 0.42)', 0.92);

    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.font = '700 17px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.cyan;
    ctx.fillText('EDGE CAPTURE · PRIVACY SCRUB', cardX + 26, cardY + 34);

    ctx.font = '600 22px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('RFID TAG: COW #B-204', cardX + 26, cardY + 76);

    // GPS scrub animation: visible first -> strikethrough -> wiped clean
    var scrubP = easeInOutCubic(span(p, 0.25, 0.62));
    ctx.font = '500 20px ' + PALETTE.mono;
    var gpsText = 'GPS: 30.81°N, 73.45°E';
    ctx.fillStyle = scrubP < 0.7 ? PALETTE.amber : 'rgba(167, 186, 203, 0.45)';
    ctx.fillText(gpsText, cardX + 26, cardY + 116);

    if (scrubP > 0.02) {
      var tw = ctx.measureText(gpsText).width;
      ctx.strokeStyle = PALETTE.coral;
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.moveTo(cardX + 24, cardY + 116);
      ctx.lineTo(cardX + 24 + tw * scrubP, cardY + 116);
      ctx.stroke();
    }

    var badgeText = scrubP >= 0.85 ? 'EXIF / GPS SCRUBBED ✓' : 'STRIPPING LOCATION...';
    var badgeColor = scrubP >= 0.85 ? PALETTE.emerald : PALETTE.amber;
    drawPillBadge(ctx, cardX + 26, cardY + 142, badgeText, badgeColor, 'rgba(7, 16, 24, 0.92)');

    // Top-left subtle scene index label
    drawPillBadge(ctx, 96, 58, '01 / 07 · FARM LANE CAPTURE', PALETTE.emerald, 'rgba(11, 21, 32, 0.88)');

    drawCopyEntrance(el, p, 0.0, 0.18, 18);
  },
});
