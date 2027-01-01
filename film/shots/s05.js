// Shot 5 (18.0-22.5s): AI Assists. The Vet Decides. (Exit Y-Junction & Cow Diversion Gate)
register('s05', {
  draw: function (p, el, secs) {
    var g = getCanvasCtx(el);
    var ctx = g.ctx, w = g.w, h = g.h;

    drawBackdrop(ctx, w, h, 'warm');

    // Architectural elevated Y-junction concrete floor paths
    // Main exit corridor from left archway (y centered around 485)
    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // Upper straight emerald lane -> Milking Parlor & 4°C Bulk Tank
    var upperPath = new Path2D();
    upperPath.moveTo(190, 485);
    upperPath.lineTo(760, 485);
    upperPath.bezierCurveTo(960, 485, 1020, 315, 1260, 315);
    upperPath.lineTo(1820, 315);

    ctx.strokeStyle = '#182A38';
    ctx.lineWidth = 152;
    ctx.stroke(upperPath);
    ctx.strokeStyle = 'rgba(24, 214, 143, 0.22)';
    ctx.lineWidth = 138;
    ctx.stroke(upperPath);
    ctx.strokeStyle = 'rgba(24, 214, 143, 0.65)';
    ctx.lineWidth = 5;
    ctx.setLineDash([18, 16]);
    ctx.lineDashOffset = -secs * 80;
    ctx.stroke(upperPath);
    ctx.setLineDash([]);

    // Lower angled amber lane -> Vet Inspection & Isolation Pen
    var lowerPath = new Path2D();
    lowerPath.moveTo(740, 485);
    lowerPath.bezierCurveTo(950, 485, 1030, 735, 1280, 735);
    lowerPath.lineTo(1820, 735);

    ctx.strokeStyle = '#1A2733';
    ctx.lineWidth = 152;
    ctx.stroke(lowerPath);
    ctx.strokeStyle = 'rgba(243, 201, 105, 0.20)';
    ctx.lineWidth = 138;
    ctx.stroke(lowerPath);
    ctx.strokeStyle = 'rgba(243, 201, 105, 0.72)';
    ctx.lineWidth = 5;
    ctx.setLineDash([18, 16]);
    ctx.lineDashOffset = -secs * 80;
    ctx.stroke(lowerPath);
    ctx.setLineDash([]);

    // Steel fencing rails along outer corridor edges
    ctx.strokeStyle = 'rgba(130, 158, 182, 0.58)';
    ctx.lineWidth = 9;
    ctx.beginPath();
    ctx.moveTo(96, 405); ctx.lineTo(740, 405);
    ctx.bezierCurveTo(920, 405, 1010, 238, 1260, 238);
    ctx.lineTo(1824, 238);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(96, 565); ctx.lineTo(720, 565);
    ctx.bezierCurveTo(910, 565, 1000, 812, 1280, 812);
    ctx.lineTo(1824, 812);
    ctx.stroke();

    // Central Y-island divider concrete curb
    ctx.fillStyle = '#0F1C27';
    ctx.beginPath();
    ctx.moveTo(950, 520);
    ctx.bezierCurveTo(1060, 470, 1140, 405, 1300, 405);
    ctx.lineTo(1824, 405);
    ctx.lineTo(1824, 645);
    ctx.lineTo(1300, 645);
    ctx.bezierCurveTo(1140, 645, 1060, 565, 950, 520);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = 'rgba(130, 158, 182, 0.45)';
    ctx.lineWidth = 5;
    ctx.stroke();
    ctx.restore();

    // Scanning Archway Exit portal on far left
    ctx.fillStyle = '#1E3446';
    drawRoundRect(ctx, 96, 368, 148, 234, 14);
    ctx.fill();
    ctx.strokeStyle = PALETTE.emerald;
    ctx.lineWidth = 2.5;
    ctx.stroke();
    ctx.save();
    ctx.translate(170, 485);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '700 17px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.emerald;
    ctx.fillText('LANE EXIT GATE', 0, 0);
    ctx.restore();

    // Destination Zone Badges on right
    // Milking Parlor & 4°C Bulk Tank (Protected) — moved up slightly to give generous clearance above Cow #B-198 ear tag
    drawGlassCard(ctx, 1350, 74, 474, 106, 16, 'rgba(24, 214, 143, 0.6)', 0.92);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.font = '700 22px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.emerald;
    ctx.fillText('MILKING PARLOR  →  4°C TANK', 1382, 113);
    ctx.font = '500 18px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('≥75% HEALTHY · MILK PROTECTED ✓', 1382, 149);

    // Vet Inspection & Isolation Pen label
    drawGlassCard(ctx, 1350, 824, 474, 114, 16, 'rgba(243, 201, 105, 0.65)', 0.92);
    ctx.font = '700 22px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.amber;
    ctx.fillText('VET INSPECTION & ISOLATION PEN', 1382, 866);
    ctx.font = '500 18px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('<75% / LSD · MILK KEPT SEPARATE', 1382, 904);

    // Cow 1: Healthy Holstein (#B-198) walks smoothly straight along UPPER emerald path
    var c1P = easeInOutCubic(span(p, 0.0, 0.56));
    var c1X = lerp(310, 1620, c1P);
    var c1Y = lerp(498, 342, easeInOutCubic(span(c1P, 0.25, 0.72)));
    drawRealisticCow(ctx, {
      x: c1X,
      y: c1Y + 42,
      scale: 0.62,
      breed: 'holstein',
      walkPhase: secs * 4.4,
      hasNodules: false,
      earTag: '#B-198 · 91% OK',
    });

    // Automated Diversion Gate Arm (pivots at x=775, y=408)
    // Stays open UP (pointing along divider/top) for Cow 1, then swings DOWN to block upper lane & route Cow 2!
    var gateSwing = easeInOutCubic(span(p, 0.34, 0.52));
    var armAngle = lerp(0.55, -0.05, gateSwing); // Wait: pivot at bottom-center (775, 560) swinging UP to close upper lane!
    ctx.save();
    ctx.translate(770, 560);
    // When gateSwing=0 (open to parlor): arm rests along lower side (+0.52 rad down-right)
    // When gateSwing=1 (divert to vet): arm swings across upper path (-0.42 rad up-right)
    var swingAngle = lerp(0.58, -0.40, gateSwing);
    ctx.rotate(swingAngle);
    ctx.fillStyle = gateSwing > 0.4 ? PALETTE.amber : PALETTE.emerald;
    drawRoundRect(ctx, 0, -10, 210, 20, 10);
    ctx.fill();
    // Reflective safety stripes
    ctx.fillStyle = 'rgba(11, 21, 32, 0.55)';
    for (var si = 34; si < 185; si += 42) {
      ctx.fillRect(si, -10, 14, 20);
    }
    ctx.restore();

    // Gate pivot hub
    ctx.fillStyle = '#243A4C';
    ctx.beginPath(); ctx.arc(770, 560, 20, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = gateSwing > 0.4 ? PALETTE.amber : PALETTE.emerald;
    ctx.lineWidth = 4;
    ctx.stroke();

    // Cow 2: Flagged Sahiwal (#B-204) diverts into LOWER amber Vet Inspection Pen
    var c2P = easeInOutCubic(span(p, 0.24, 0.90));
    var c2X = lerp(290, 1480, c2P);
    var c2Y = lerp(502, 745, easeInOutCubic(span(c2P, 0.30, 0.72)));
    drawRealisticCow(ctx, {
      x: c2X,
      y: c2Y + 46,
      scale: 0.66,
      breed: 'sahiwal',
      walkPhase: secs * 4.0 + 1.0,
      hasNodules: true,
      earTag: '#B-204 · 71% LSD',
    });

    // Gate status pill above Y-junction
    var gateMsg = gateSwing > 0.4 ? 'GATE: DIVERTING #B-204 → VET PEN' : 'GATE: HEALTHY PASS → PARLOR';
    var gateCol = gateSwing > 0.4 ? PALETTE.amber : PALETTE.emerald;
    drawPillBadge(ctx, 640, 290, gateMsg, gateCol, 'rgba(11, 21, 32, 0.92)');

    // Elevated Veterinarian Tablet Alert Card (central-right inside Y-island area, rises cleanly!)
    var tabIn = easeOutCubic(span(p, 0.40, 0.64));
    var tx = 1350;
    var ty = lerp(505, 434, tabIn);
    ctx.save();
    ctx.globalAlpha = lerp(0.15, 1.0, tabIn);
    drawGlassCard(ctx, tx, ty, 474, 198, 18, PALETTE.amber, 0.96);

    // Mini Grad-CAM thumbnail inside tablet
    ctx.save();
    drawRoundRect(ctx, tx + 20, ty + 22, 134, 114, 10);
    ctx.fillStyle = '#0D1A26';
    ctx.fill();
    ctx.clip();
    drawRealisticCow(ctx, { x: tx + 86, y: ty + 148, scale: 0.62, breed: 'sahiwal', walkPhase: 0, hasNodules: true });
    var mg = ctx.createRadialGradient(tx + 82, ty + 84, 3, tx + 82, ty + 84, 34);
    mg.addColorStop(0, 'rgba(255, 70, 50, 0.85)');
    mg.addColorStop(0.5, 'rgba(243, 201, 105, 0.45)');
    mg.addColorStop(1, 'rgba(11, 21, 32, 0)');
    ctx.fillStyle = mg;
    ctx.fillRect(tx + 20, ty + 22, 134, 114);
    ctx.restore();

    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.font = '700 15px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.amber;
    ctx.fillText('VET CONFIRM REQUIRED', tx + 174, ty + 38);
    ctx.font = '700 22px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('Cow #B-204 · LSD Suspect', tx + 174, ty + 72);
    ctx.font = '500 16px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.muted;
    ctx.fillText('71% Calibrated (<75% Gate)', tx + 174, ty + 104);

    // Action buttons inside tablet
    drawRoundRect(ctx, tx + 20, ty + 148, 260, 36, 9);
    ctx.fillStyle = PALETTE.emerald;
    ctx.fill();
    ctx.textAlign = 'center';
    ctx.font = '700 15px ' + PALETTE.mono;
    ctx.fillStyle = '#061510';
    ctx.fillText('✓ ISOLATE & DIVERT MILK', tx + 150, ty + 167);

    drawRoundRect(ctx, tx + 292, ty + 148, 162, 36, 9);
    ctx.fillStyle = 'rgba(207, 227, 245, 0.12)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.35)';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('OVERRIDE', tx + 373, ty + 167);
    ctx.restore();

    drawPillBadge(ctx, 96, 54, '05 / 07 · HUMAN-IN-THE-LOOP GATE', PALETTE.amber, 'rgba(11, 21, 32, 0.88)');
    drawCopyEntrance(el, p, 0.0, 0.16, 16);
  },
});
