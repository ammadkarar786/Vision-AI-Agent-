// Shot 3 (9.0-13.5s): Ed25519 Signed 4-CNN Ensemble
register('s03', {
  draw: function (p, el, secs) {
    var g = getCanvasCtx(el);
    var ctx = g.ctx, w = g.w, h = g.h;

    drawBackdrop(ctx, w, h, 'tech');

    var models = [
      { name: 'EfficientNetV2-S', role: 'Compound-Scaled CNN', score: 0.924, color: '#18D68F' },
      { name: 'ConvNeXt-Tiny',    role: 'Highest ROC-AUC',     score: 0.908, color: '#5CD2F7' },
      { name: 'DenseNet-121',     role: 'Dense Feature Reuse', score: 0.881, color: '#F3C969' },
      { name: 'ResNet-18',        role: 'Fast Residual Base',  score: 0.856, color: '#C59BFF' },
    ];
    var laneYs = [330, 495, 660, 825];

    // Left: Input Frame + Ed25519 Cryptographic Verification Shield
    var shieldX = 290;
    var shieldY = 578;
    var lockSnap = easeOutBack(span(p, 0.05, 0.28), 1.5);
    var verified = p >= 0.22;

    drawGlassCard(ctx, 96, 330, 388, 496, 20, verified ? 'rgba(24, 214, 143, 0.6)' : 'rgba(92, 210, 247, 0.45)', 0.92);

    // Cleared cow thumbnail inside left card
    ctx.save();
    drawRoundRect(ctx, 128, 366, 324, 206, 12);
    ctx.fillStyle = '#0D1E26';
    ctx.fill();
    ctx.clip();
    drawRealisticCow(ctx, { x: 288, y: 562, scale: 0.66, breed: 'sahiwal', walkPhase: 0.2, hasNodules: true });
    ctx.strokeStyle = PALETTE.emerald;
    ctx.lineWidth = 2;
    ctx.strokeRect(142, 380, 296, 178);
    ctx.restore();

    // Ed25519 Shield Badge
    ctx.save();
    ctx.translate(shieldX, 668);
    ctx.scale(lerp(0.86, 1.0, lockSnap), lerp(0.86, 1.0, lockSnap));
    ctx.beginPath();
    ctx.moveTo(0, -54);
    ctx.lineTo(50, -34);
    ctx.lineTo(46, 18);
    ctx.quadraticCurveTo(38, 48, 0, 62);
    ctx.quadraticCurveTo(-38, 48, -46, 18);
    ctx.lineTo(-50, -34);
    ctx.closePath();
    ctx.fillStyle = verified ? 'rgba(24, 214, 143, 0.16)' : 'rgba(92, 210, 247, 0.14)';
    ctx.fill();
    ctx.strokeStyle = verified ? PALETTE.emerald : PALETTE.cyan;
    ctx.lineWidth = 3;
    ctx.stroke();

    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '700 34px ' + PALETTE.sans;
    ctx.fillStyle = verified ? PALETTE.emerald : PALETTE.cyan;
    ctx.fillText(verified ? '✓' : '⚿', 0, 4);
    ctx.restore();

    ctx.textAlign = 'center';
    ctx.font = '700 20px ' + PALETTE.mono;
    ctx.fillStyle = verified ? PALETTE.emerald : PALETTE.cyan;
    ctx.fillText(verified ? 'ED25519 VERIFIED' : 'VERIFYING SIGNATURE...', shieldX, 760);
    ctx.font = '500 16px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.muted;
    ctx.fillText('CHECKPOINTS: TAMPER-FREE', shieldX, 792);

    // Bus connector lines (Left -> 4 CNN cards -> Right Ensemble card)
    var cardX = 630;
    var cardW = 560;
    var cardH = 122;
    var outX = 1340;
    var outY = 330;
    var outW = 484;
    var outH = 496;

    for (var i = 0; i < 4; i++) {
      var m = models[i];
      var ly = laneYs[i];
      var delay = i * 0.05;
      var inP = easeInOutCubic(span(p, 0.18 + delay, 0.48 + delay));
      var outP = easeInOutCubic(span(p, 0.48 + delay, 0.78 + delay));

      // Split curve left -> model card
      ctx.strokeStyle = 'rgba(207, 227, 245, 0.16)';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(484, shieldY);
      ctx.bezierCurveTo(558, shieldY, 558, ly, cardX, ly);
      ctx.stroke();

      // Travelling light pulse along incoming curve
      if (inP > 0 && inP < 1) {
        var bx = Math.pow(1 - inP, 3) * 484 + 3 * Math.pow(1 - inP, 2) * inP * 558 + 3 * (1 - inP) * inP * inP * 558 + Math.pow(inP, 3) * cardX;
        var by = Math.pow(1 - inP, 3) * shieldY + 3 * Math.pow(1 - inP, 2) * inP * shieldY + 3 * (1 - inP) * inP * inP * ly + Math.pow(inP, 3) * ly;
        ctx.fillStyle = m.color;
        ctx.beginPath();
        ctx.arc(bx, by, 7, 0, Math.PI * 2);
        ctx.fill();
      }
      if (inP > 0.01) {
        ctx.strokeStyle = m.color;
        ctx.lineWidth = 3;
        ctx.globalAlpha = 0.65;
        ctx.beginPath();
        ctx.moveTo(484, shieldY);
        ctx.bezierCurveTo(558, shieldY, 558, ly, cardX, ly);
        ctx.stroke();
        ctx.globalAlpha = 1;
      }

      // Merge curve model card -> Ensemble Output
      ctx.strokeStyle = 'rgba(207, 227, 245, 0.16)';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cardX + cardW, ly);
      ctx.bezierCurveTo(1265, ly, 1265, 578, outX, 578);
      ctx.stroke();

      if (outP > 0 && outP < 1) {
        var ox = Math.pow(1 - outP, 3) * (cardX + cardW) + 3 * Math.pow(1 - outP, 2) * outP * 1265 + 3 * (1 - outP) * outP * outP * 1265 + Math.pow(outP, 3) * outX;
        var oy = Math.pow(1 - outP, 3) * ly + 3 * Math.pow(1 - outP, 2) * outP * ly + 3 * (1 - outP) * outP * outP * 578 + Math.pow(outP, 3) * 578;
        ctx.fillStyle = m.color;
        ctx.beginPath();
        ctx.arc(ox, oy, 8, 0, Math.PI * 2);
        ctx.fill();
      }
      if (outP > 0.4) {
        ctx.strokeStyle = m.color;
        ctx.lineWidth = 3;
        ctx.globalAlpha = 0.72;
        ctx.beginPath();
        ctx.moveTo(cardX + cardW, ly);
        ctx.bezierCurveTo(1265, ly, 1265, 578, outX, 578);
        ctx.stroke();
        ctx.globalAlpha = 1;
      }

      // Model Card
      var active = inP >= 0.9;
      drawGlassCard(ctx, cardX, ly - cardH / 2, cardW, cardH, 16, active ? m.color : PALETTE.cardEdge, 0.92);

      // Left color stripe
      ctx.fillStyle = m.color;
      drawRoundRect(ctx, cardX + 18, ly - 38, 7, 76, 4);
      ctx.fill();

      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.font = '700 26px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.fg;
      ctx.fillText(m.name, cardX + 42, ly - 18);
      ctx.font = '500 18px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.muted;
      ctx.fillText(m.role, cardX + 42, ly + 18);

      // Mini vote meter bar on right of card
      var fillP = easeOutCubic(span(p, 0.36 + delay, 0.72 + delay));
      var barX = cardX + 340;
      var barW = 190;
      drawRoundRect(ctx, barX, ly + 8, barW, 14, 7);
      ctx.fillStyle = 'rgba(207, 227, 245, 0.14)';
      ctx.fill();
      drawRoundRect(ctx, barX, ly + 8, Math.max(12, barW * m.score * fillP), 14, 7);
      ctx.fillStyle = m.color;
      ctx.fill();

      ctx.textAlign = 'right';
      ctx.font = '700 20px ' + PALETTE.mono;
      ctx.fillStyle = active ? m.color : PALETTE.muted;
      ctx.fillText((fillP * m.score * 100).toFixed(1) + '%', barX + barW, ly - 14);
    }

    // Right: Combined Ensemble Vote Output Card
    var voteP = easeOutCubic(span(p, 0.56, 0.88));
    drawGlassCard(ctx, outX, outY, outW, outH, 20, voteP > 0.7 ? PALETTE.amber : PALETTE.cardEdge, 0.94);

    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.font = '700 17px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.cyan;
    ctx.fillText('WEIGHTED ENSEMBLE VOTE', outX + 32, outY + 46);

    ctx.font = '700 36px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText('Lumpy Skin', outX + 32, outY + 102);
    ctx.fillStyle = PALETTE.amber;
    ctx.font = '700 20px ' + PALETTE.mono;
    ctx.fillText('4 / 4 MODELS AGREE  ·  RAW SCORE', outX + 32, outY + 144);

    var classes = [
      { label: 'Lumpy Skin (LSD)', val: 0.94, color: PALETTE.amber },
      { label: 'Foot & Mouth',     val: 0.03, color: PALETTE.cyan },
      { label: 'Mastitis',         val: 0.02, color: '#C59BFF' },
      { label: 'Healthy',          val: 0.01, color: PALETTE.emerald },
    ];
    for (var ci = 0; ci < classes.length; ci++) {
      var c = classes[ci];
      var cy = outY + 210 + ci * 64;
      ctx.font = '600 19px ' + PALETTE.sans;
      ctx.fillStyle = ci === 0 ? PALETTE.fg : PALETTE.muted;
      ctx.textAlign = 'left';
      ctx.fillText(c.label, outX + 32, cy);
      ctx.font = '700 19px ' + PALETTE.mono;
      ctx.textAlign = 'right';
      ctx.fillStyle = ci === 0 ? c.color : PALETTE.muted;
      ctx.fillText((c.val * voteP * 100).toFixed(1) + '%', outX + outW - 32, cy);

      drawRoundRect(ctx, outX + 32, cy + 16, outW - 64, 16, 8);
      ctx.fillStyle = 'rgba(207, 227, 245, 0.12)';
      ctx.fill();
      var bw = Math.max(8, (outW - 64) * c.val * voteP);
      drawRoundRect(ctx, outX + 32, cy + 16, bw, 16, 8);
      ctx.fillStyle = c.color;
      ctx.fill();
    }

    drawPillBadge(ctx, 1824, 58, '03 / 07 · ENSEMBLE DIAGNOSIS', PALETTE.cyan, 'rgba(11, 21, 32, 0.88)', true);
    drawCopyEntrance(el, p, 0.0, 0.16, 16);
  },
});
