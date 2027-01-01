// Shot 2 (4.5-9.0s): Two Front-Door Gates (Vision LLM + D1 Quality Filter)
register('s02', {
  draw: function (p, el, secs) {
    var g = getCanvasCtx(el);
    var ctx = g.ctx, w = g.w, h = g.h;

    drawBackdrop(ctx, w, h, 'tech');
    drawMistMotes(ctx, 202, secs, 0, 220, w, 780, 26, '#A7BACB', 0.12);

    // Conveyor guide track across lower-middle stage
    var trackY = 560;
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.14)';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(96, trackY);
    ctx.lineTo(1400, trackY);
    ctx.stroke();

    // Animated dashed telemetry track
    ctx.save();
    ctx.strokeStyle = 'rgba(92, 210, 247, 0.35)';
    ctx.lineWidth = 2;
    ctx.setLineDash([16, 18]);
    ctx.lineDashOffset = -secs * 120;
    ctx.beginPath();
    ctx.moveTo(96, trackY);
    ctx.lineTo(1400, trackY);
    ctx.stroke();
    ctx.restore();

    // Helper: draw realistic camera frame card
    function drawFrameCard(cx, cy, cw, ch, mode, statusText, statusColor, alpha) {
      ctx.save();
      ctx.globalAlpha = alpha;
      drawGlassCard(ctx, cx - cw / 2, cy - ch / 2, cw, ch, 16, statusColor || PALETTE.cardEdge, 0.94);

      // Inner viewport area
      var vx = cx - cw / 2 + 16;
      var vy = cy - ch / 2 + 16;
      var vw = cw - 32;
      var vh = ch - 78;
      ctx.save();
      drawRoundRect(ctx, vx, vy, vw, vh, 10);
      ctx.fillStyle = mode === 'empty' ? '#162430' : mode === 'blur' ? '#20303B' : '#11262D';
      ctx.fill();
      ctx.clip();

      // Subtle shed rail background inside frame
      ctx.strokeStyle = 'rgba(130, 158, 182, 0.35)';
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(vx, vy + vh * 0.45); ctx.lineTo(vx + vw, vy + vh * 0.45);
      ctx.moveTo(vx, vy + vh * 0.68); ctx.lineTo(vx + vw, vy + vh * 0.68);
      ctx.stroke();

      if (mode === 'empty') {
        // Worker walking across empty lane (no cow)
        drawFarmer(ctx, vx + vw * 0.52, vy + vh - 10, 0.62, secs * 3.5);
      } else if (mode === 'blur') {
        // Foggy / mist-blurred cow silhouette
        ctx.save();
        ctx.globalAlpha = 0.45;
        drawRealisticCow(ctx, { x: vx + vw * 0.46 - 8, y: vy + vh - 8, scale: 0.52, breed: 'sahiwal', walkPhase: 1.2 });
        ctx.restore();
        drawRealisticCow(ctx, { x: vx + vw * 0.46 + 8, y: vy + vh - 8, scale: 0.52, breed: 'sahiwal', walkPhase: 1.2, alpha: 0.55 });
        // Mist fog wash
        var fog = ctx.createLinearGradient(vx, vy, vx, vy + vh);
        fog.addColorStop(0, 'rgba(210, 228, 240, 0.42)');
        fog.addColorStop(1, 'rgba(210, 228, 240, 0.16)');
        ctx.fillStyle = fog;
        ctx.fillRect(vx, vy, vw, vh);
      } else {
        // Sharp clean frame of cow #B-204
        drawRealisticCow(ctx, {
          x: vx + vw * 0.48,
          y: vy + vh - 8,
          scale: 0.56,
          breed: 'sahiwal',
          walkPhase: 0.4,
          hasNodules: true,
        });
        // Bounding detection box
        ctx.strokeStyle = PALETTE.emerald;
        ctx.lineWidth = 2.5;
        ctx.strokeRect(vx + 22, vy + 26, vw - 44, vh - 38);
        ctx.fillStyle = PALETTE.emerald;
        ctx.font = '700 11px ' + PALETTE.mono;
        ctx.textAlign = 'left';
        ctx.fillText('COW #B-204 · FLANK + UDDER', vx + 24, vy + 16);
      }
      ctx.restore();

      // Frame bottom status label
      ctx.font = '700 16px ' + PALETTE.mono;
      ctx.fillStyle = statusColor || PALETTE.muted;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(statusText, cx, cy + ch / 2 - 28);
      ctx.restore();
    }

    // Two vertical Checkpoint Portals
    function drawGatePortal(gx, title, subtitle, color, activeGlow) {
      var gy = 290;
      var gh = 540;
      // Soft vertical glow band
      var band = ctx.createLinearGradient(gx - 70, 0, gx + 70, 0);
      var rgb = color === PALETTE.amber ? '243,201,105' :
                color === PALETTE.emerald ? '24,214,143' : '92,210,247';
      band.addColorStop(0, 'rgba(' + rgb + ',0)');
      band.addColorStop(0.5, 'rgba(' + rgb + ',' + (0.12 + activeGlow * 0.14).toFixed(3) + ')');
      band.addColorStop(1, 'rgba(' + rgb + ',0)');
      ctx.fillStyle = band;
      ctx.fillRect(gx - 70, gy + 66, 140, gh - 70);

      // Vertical laser beam
      ctx.strokeStyle = color;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(gx, gy + 72);
      ctx.lineTo(gx, gy + gh);
      ctx.stroke();

      // Portal header housing
      drawGlassCard(ctx, gx - 135, gy, 270, 76, 14, color, 0.94);
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = '700 19px ' + PALETTE.mono;
      ctx.fillStyle = color;
      ctx.fillText(title, gx, gy + 26);
      ctx.font = '500 16px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.muted;
      ctx.fillText(subtitle, gx, gy + 54);
    }

    // Gate 1: Vision LLM (x = 570), Gate 2: D1 Quality (x = 1040)
    var g1Pulse = p > 0.12 && p < 0.36 ? 1 : 0.2;
    var g2Pulse = p > 0.38 && p < 0.62 ? 1 : 0.2;

    // Draw Gate Portals BEHIND frame cards so laser beams never cut through card text!
    drawGatePortal(570, 'GATE 1 · VISION LLM', 'Cow & Body-Part Check', PALETTE.cyan, g1Pulse);
    drawGatePortal(1040, 'GATE 2 · D1 QUALITY', 'Blur, Mist & Lux Filter', PALETTE.amber, g2Pulse);

    // Frame 1: Empty / Worker -> hits Gate 1 -> drops down-left with red X
    var f1Move = easeOutCubic(span(p, 0.0, 0.26));
    var f1Drop = easeInCubic(span(p, 0.24, 0.44));
    var f1X = lerp(240, 520, f1Move) - f1Drop * 85;
    var f1Y = 560 + f1Drop * 265;
    var f1Alpha = lerp(1, 0.90, f1Drop);
    var f1Label = p >= 0.22 ? '✕  NO COW — IGNORED' : 'FRAME 01 · LANE CAM';
    var f1Col = p >= 0.22 ? PALETTE.coral : PALETTE.cyan;
    drawFrameCard(f1X, f1Y, 270, 224, 'empty', f1Label, f1Col, f1Alpha);

    // Frame 2: Mist-fogged blurry cow -> passes Gate 1 -> hits Gate 2 -> drops down with amber flag
    var f2Move = easeOutCubic(span(p, 0.10, 0.48));
    var f2Drop = easeInCubic(span(p, 0.48, 0.68));
    var f2X = lerp(210, 990, f2Move);
    var f2Y = 560 + f2Drop * 265;
    var f2Label = p >= 0.46 ? '⚠  D1 BLUR FILTERED' : 'FRAME 02 · MIST HAZE';
    var f2Col = p >= 0.46 ? PALETTE.amber : PALETTE.muted;
    drawFrameCard(f2X, f2Y, 270, 224, 'blur', f2Label, f2Col, 1);

    // Frame 3: Clean cow frame -> passes BOTH gates cleanly -> docks in right hero card
    var f3Move = easeInOutCubic(span(p, 0.34, 0.78));
    var f3X = lerp(220, 1595, f3Move);
    var f3Y = 560;
    var f3Cleared = p >= 0.74;
    var f3W = lerp(280, 410, easeOutCubic(span(p, 0.65, 0.82)));
    var f3H = lerp(230, 345, easeOutCubic(span(p, 0.65, 0.82)));
    drawFrameCard(
      f3X, f3Y, f3W, f3H, 'clean',
      f3Cleared ? '✓  CLEARED FOR 4-CNN AI' : 'FRAME 03 · COW #B-204',
      f3Cleared ? PALETTE.emerald : PALETTE.cyan,
      1
    );

    // Right-side verification readout badges below cleared card
    var badgeIn = easeOutCubic(span(p, 0.72, 0.88));
    if (badgeIn > 0.01) {
      ctx.save();
      ctx.globalAlpha = badgeIn;
      drawGlassCard(ctx, 1390, 770, 410, 140, 16, 'rgba(24, 214, 143, 0.5)', 0.92);
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.font = '700 18px ' + PALETTE.mono;
      ctx.fillStyle = PALETTE.emerald;
      ctx.fillText('✓  COW & PART CONFIRMED', 1422, 812);
      ctx.fillText('✓  SHARPNESS: HIGH (CLEAR)', 1422, 850);
      ctx.fillStyle = PALETTE.muted;
      ctx.font = '500 17px ' + PALETTE.sans;
      ctx.fillText('Only clean cow frames reach diagnosis.', 1422, 886);
      ctx.restore();
    }

    // Subtle rejection lane note bottom-center
    ctx.textAlign = 'center';
    ctx.font = '600 16px ' + PALETTE.mono;
    ctx.fillStyle = 'rgba(167, 186, 203, 0.72)';
    ctx.fillText('DROPPED FRAMES (ZERO FALSE ALARMS)', 740, 982);

    drawPillBadge(ctx, 1824, 58, '02 / 07 · SAFETY CHECKPOINTS', PALETTE.amber, 'rgba(11, 21, 32, 0.88)', true);
    drawCopyEntrance(el, p, 0.0, 0.16, 16);
  },
});
