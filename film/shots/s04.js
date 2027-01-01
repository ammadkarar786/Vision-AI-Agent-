// Shot 4 (13.5-18.0s): Honest Confidence (LBFGS Calibration) + Visual Proof (Grad-CAM)
register('s04', {
  draw: function (p, el, secs) {
    var g = getCanvasCtx(el);
    var ctx = g.ctx, w = g.w, h = g.h;

    drawBackdrop(ctx, w, h, 'tech');

    // LEFT PANEL: LBFGS Temperature Calibration (leaves bottom-left clean for copy overlay!)
    var lx = 96, ly = 132, lw = 820, lh = 635;
    drawGlassCard(ctx, lx, ly, lw, lh, 22, 'rgba(243, 201, 105, 0.45)', 0.94);

    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.font = '700 18px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.amber;
    ctx.fillText('LBFGS TEMPERATURE CALIBRATION', lx + 42, ly + 46);

    // Formula pill top-right inside left card
    drawPillBadge(ctx, lx + lw - 42, ly + 28, 'p = Softmax(z / T)', PALETTE.cyan, 'rgba(7, 16, 24, 0.9)', true);

    // Calibration transition: 94.0% -> 71.0% crossing 75% safety threshold
    var calP = easeInOutCubic(span(p, 0.22, 0.68));
    var confPct = lerp(94.0, 71.0, calP);
    var belowGate = confPct < 75.0;

    // Big honest tabular readout
    ctx.font = '700 132px ' + PALETTE.sans;
    ctx.fillStyle = belowGate ? PALETTE.amber : PALETTE.coral;
    ctx.fillText(confPct.toFixed(0) + '%', lx + 42, ly + 178);

    ctx.font = '600 24px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText(belowGate ? 'Calibrated Confidence (Honest)' : 'Raw Softmax (Overconfident)', lx + 350, ly + 154);
    ctx.font = '500 19px ' + PALETTE.mono;
    ctx.fillStyle = belowGate ? PALETTE.amber : PALETTE.coral;
    ctx.fillText(belowGate ? 'BELOW 75% GATE  →  VET REVIEW' : 'UNSCALED LOGITS · HIGH ECE RISK', lx + 350, ly + 196);

    // Horizontal precision confidence meter with 75% dashed safety line
    var barX = lx + 42;
    var barY = ly + 310;
    var barW = lw - 84;
    var barH = 74;

    drawRoundRect(ctx, barX, barY, barW, barH, 16);
    ctx.fillStyle = 'rgba(7, 16, 24, 0.85)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.18)';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Ghost outline showing original raw 94%
    var rawW = barW * 0.94;
    ctx.save();
    drawRoundRect(ctx, barX + 4, barY + 4, rawW - 8, barH - 8, 12);
    ctx.strokeStyle = 'rgba(240, 82, 82, 0.45)';
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 6]);
    ctx.stroke();
    ctx.restore();

    // Active filled bar
    var activeW = Math.max(24, barW * (confPct / 100));
    var fillGrad = ctx.createLinearGradient(barX, 0, barX + activeW, 0);
    if (belowGate) {
      fillGrad.addColorStop(0, '#D98E2B');
      fillGrad.addColorStop(1, PALETTE.amber);
    } else {
      fillGrad.addColorStop(0, '#C83B3B');
      fillGrad.addColorStop(1, PALETTE.coral);
    }
    drawRoundRect(ctx, barX + 4, barY + 4, activeW - 8, barH - 8, 12);
    ctx.fillStyle = fillGrad;
    ctx.fill();

    // 75% Safety Gate vertical dashed marker
    var gateX = barX + barW * 0.75;
    ctx.save();
    ctx.strokeStyle = PALETTE.fg;
    ctx.lineWidth = 3.5;
    ctx.setLineDash([10, 8]);
    ctx.beginPath();
    ctx.moveTo(gateX, barY - 28);
    ctx.lineTo(gateX, barY + barH + 28);
    ctx.stroke();
    ctx.restore();

    ctx.textAlign = 'center';
    ctx.font = '700 18px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('75% SAFETY GATE', gateX, barY - 46);

    // Axis ticks
    ctx.font = '500 16px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.muted;
    var ticks = [0, 25, 50, 75, 100];
    for (var ti = 0; ti < ticks.length; ti++) {
      var tx = barX + barW * (ticks[ti] / 100);
      ctx.fillText(ticks[ti] + '%', tx, barY + barH + 46);
    }

    // Mini explainer cards inside left panel
    var infoY = ly + 470;
    drawGlassCard(ctx, lx + 42, infoY, 354, 120, 14, 'rgba(240, 82, 82, 0.35)', 0.75);
    ctx.textAlign = 'left';
    ctx.font = '700 16px ' + PALETTE.mono;
    ctx.fillStyle = '#FF8A8A';
    ctx.fillText('BEFORE CALIBRATION', lx + 64, infoY + 34);
    ctx.font = '600 22px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('94%  (False Certainty)', lx + 64, infoY + 72);
    ctx.font = '500 16px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.muted;
    ctx.fillText('Would skip vet check unfairly', lx + 64, infoY + 100);

    drawGlassCard(ctx, lx + 424, infoY, 354, 120, 14, 'rgba(24, 214, 143, 0.45)', 0.75);
    ctx.font = '700 16px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.emerald;
    ctx.fillText('AFTER LBFGS SCALING', lx + 446, infoY + 34);
    ctx.font = '600 22px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('71%  (Safe Escalation)', lx + 446, infoY + 72);
    ctx.font = '500 16px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.muted;
    ctx.fillText('Lower ECE & NLL on 4/4 CNNs', lx + 446, infoY + 100);

    // RIGHT PANEL: Grad-CAM Visual Proof (close-up cow flank inside scanning lane)
    var rx = 964, ry = 132, rw = 860, rh = 820;
    drawGlassCard(ctx, rx, ry, rw, rh, 22, 'rgba(24, 214, 143, 0.5)', 0.94);

    ctx.textAlign = 'left';
    ctx.font = '700 18px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.emerald;
    ctx.fillText('GRAD-CAM EXPLAINABILITY HEATMAP', rx + 40, ry + 46);
    drawPillBadge(ctx, rx + rw - 40, ry + 28, 'NO BACKGROUND SHORTCUT', PALETTE.emerald, 'rgba(7, 16, 24, 0.9)', true);

    // Viewport showing close-up shaded cow flank + barn rail background
    var vx = rx + 40, vy = ry + 92, vw = rw - 80, vh = 560;
    ctx.save();
    drawRoundRect(ctx, vx, vy, vw, vh, 16);
    var vBg = ctx.createLinearGradient(vx, vy, vx, vy + vh);
    vBg.addColorStop(0, '#0D1A26');
    vBg.addColorStop(1, '#12222E');
    ctx.fillStyle = vBg;
    ctx.fill();
    ctx.clip();

    // Barn rails visibly in background (should stay COOL/BLUE in Grad-CAM)
    ctx.strokeStyle = 'rgba(130, 158, 182, 0.35)';
    ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.moveTo(vx, vy + 108); ctx.lineTo(vx + vw, vy + 108);
    ctx.moveTo(vx, vy + 210); ctx.lineTo(vx + vw, vy + 210);
    ctx.moveTo(vx, vy + 468); ctx.lineTo(vx + vw, vy + 468);
    ctx.stroke();
    ctx.lineWidth = 18;
    ctx.beginPath();
    ctx.moveTo(vx + 130, vy); ctx.lineTo(vx + 130, vy + vh);
    ctx.moveTo(vx + 680, vy); ctx.lineTo(vx + 680, vy + vh);
    ctx.stroke();

    // Close-up Sahiwal cow flank silhouette filling viewport
    drawRealisticCow(ctx, {
      x: vx + vw * 0.48,
      y: vy + vh + 115,
      scale: 2.38,
      breed: 'sahiwal',
      walkPhase: 0.1,
      hasNodules: true,
    });

    // Blooming Grad-CAM thermal overlay squarely on skin nodules (NOT on rails!)
    var heatP = easeOutCubic(span(p, 0.12, 0.65));
    var hotspots = [
      { x: vx + 356, y: vy + 292, r: 108, power: 1.0 },
      { x: vx + 422, y: vy + 318, r: 92,  power: 0.92 },
      { x: vx + 392, y: vy + 258, r: 78,  power: 0.78 },
      { x: vx + 480, y: vy + 298, r: 70,  power: 0.65 },
    ];
    ctx.save();
    ctx.globalAlpha = heatP * 0.78;
    ctx.globalCompositeOperation = 'screen';
    for (var hi = 0; hi < hotspots.length; hi++) {
      var hs = hotspots[hi];
      var hr = hs.r * lerp(0.55, 1.0, heatP);
      var hg = ctx.createRadialGradient(hs.x, hs.y, 4, hs.x, hs.y, hr);
      hg.addColorStop(0, 'rgba(255, 65, 54, ' + hs.power.toFixed(2) + ')');
      hg.addColorStop(0.32, 'rgba(255, 185, 40, ' + (hs.power * 0.85).toFixed(2) + ')');
      hg.addColorStop(0.62, 'rgba(24, 214, 143, 0.42)');
      hg.addColorStop(0.84, 'rgba(40, 120, 220, 0.18)');
      hg.addColorStop(1, 'rgba(11, 21, 32, 0)');
      ctx.fillStyle = hg;
      ctx.beginPath();
      ctx.arc(hs.x, hs.y, hr, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    // Subtle targeting crosshair + leader callouts (crisp by midpoint, zero line-through-pill overlap)
    var callP = easeOutCubic(span(p, 0.24, 0.48));
    if (callP > 0.01) {
      ctx.save();
      ctx.globalAlpha = callP;

      // Barn rail leader (cool/ignored) -> stops cleanly at left edge of pill
      ctx.strokeStyle = PALETTE.cyan;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(vx + 130, vy + 108);
      ctx.lineTo(vx + 206, vy + 63);
      ctx.lineTo(vx + 235, vy + 63);
      ctx.stroke();
      ctx.fillStyle = PALETTE.cyan;
      ctx.beginPath(); ctx.arc(vx + 130, vy + 108, 6, 0, Math.PI * 2); ctx.fill();
      drawPillBadge(ctx, vx + 235, vy + 46, 'BARN RAIL: 0.04 (IGNORED)', PALETTE.cyan, 'rgba(11, 21, 32, 0.96)');

      // Skin nodules leader (focused) -> stops cleanly at top of pill
      ctx.strokeStyle = PALETTE.emerald;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(vx + 382, vy + 292);
      ctx.lineTo(vx + 510, vy + 462);
      ctx.stroke();
      ctx.fillStyle = '#FF6A4D';
      ctx.beginPath(); ctx.arc(vx + 382, vy + 292, 7, 0, Math.PI * 2); ctx.fill();
      drawPillBadge(ctx, vx + 402, vy + 462, 'SKIN NODULES: 0.91 (FOCUSED)', PALETTE.emerald, 'rgba(11, 21, 32, 0.96)');

      ctx.restore();
    }

    ctx.restore(); // end viewport clip

    // Color scale legend beneath viewport
    var legX = vx, legY = ry + 686, legW = 340, legH = 18;
    var scGrad = ctx.createLinearGradient(legX, 0, legX + legW, 0);
    scGrad.addColorStop(0, '#1B4B9E');
    scGrad.addColorStop(0.35, '#18D68F');
    scGrad.addColorStop(0.7, '#F3C969');
    scGrad.addColorStop(1, '#F05252');
    drawRoundRect(ctx, legX, legY, legW, legH, 9);
    ctx.fillStyle = scGrad;
    ctx.fill();
    ctx.font = '600 15px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.muted;
    ctx.textAlign = 'left';
    ctx.fillText('LOW ATTENTION (0.0)', legX, legY + 34);
    ctx.textAlign = 'right';
    ctx.fillText('HIGH (1.0)', legX + legW, legY + 34);

    // Final proof badge
    drawPillBadge(ctx, rx + rw - 40, ry + 688, 'LESION FOCUS CHECKED ✓', PALETTE.emerald, 'rgba(7, 16, 24, 0.92)', true);
    ctx.textAlign = 'left';
    ctx.font = '500 19px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('Proves the AI focused on disease signs, not shed walls or bedding.', rx + 40, ry + 772);

    drawPillBadge(ctx, 96, 54, '04 / 07 · HONESTY & VISUAL PROOF', PALETTE.emerald, 'rgba(11, 21, 32, 0.88)');
    drawCopyEntrance(el, p, 0.0, 0.16, 16);
  },
});
