// Shot 7 (26.5-30.0s): Six-Step Summary Flow + Closing Title Lockup
// STRICT STILL HOLD from secs >= 1.7 (t = 28.2s -> 30.0s, 1.8 seconds completely frozen)
register('s07', {
  draw: function (p, el, secs) {
    var g = getCanvasCtx(el);
    var ctx = g.ctx, w = g.w, h = g.h;

    // Clamp time strictly at 1.7s so final 1.8s hold is 100% pixel-identical
    var tHold = Math.min(secs, 1.7);

    drawBackdrop(ctx, w, h, 'barn');

    // Static soft radial accent behind title lockup (does not move during hold)
    var centerGlow = ctx.createRadialGradient(w * 0.5, 680, 40, w * 0.5, 680, 680);
    centerGlow.addColorStop(0, 'rgba(24, 214, 143, 0.10)');
    centerGlow.addColorStop(0.5, 'rgba(92, 210, 247, 0.04)');
    centerGlow.addColorStop(1, 'rgba(11, 21, 32, 0)');
    ctx.fillStyle = centerGlow;
    ctx.fillRect(0, 0, w, h);

    // Subtle frozen mist motes (driven strictly by tHold)
    drawMistMotes(ctx, 707, tHold, 96, 80, 1728, 920, 24, '#DCEEF7', 0.10);

    // Small top label pill centered accurately using measured text width
    ctx.save();
    ctx.font = '700 17px ' + PALETTE.mono;
    var pillTxt = 'END-TO-END SYSTEM ARCHITECTURE';
    var pillW = ctx.measureText(pillTxt).width + 30;
    ctx.restore();
    drawPillBadge(ctx, (w - pillW) / 2, 96, pillTxt, PALETTE.cyan, 'rgba(11, 21, 32, 0.88)');

    // 6-node horizontal pipeline illuminating left-to-right (0.0 -> 1.5s)
    var steps = [
      { num: '01', title: 'Walk-Through', sub: 'Scanning Lane',      color: PALETTE.emerald },
      { num: '02', title: 'LLM & D1',     sub: 'Safety Gates',       color: PALETTE.cyan },
      { num: '03', title: '4-CNN',        sub: 'Signed Ensemble',    color: '#C59BFF' },
      { num: '04', title: 'Calibration',  sub: '& Grad-CAM',         color: PALETTE.amber },
      { num: '05', title: 'Vet Gate',     sub: 'Cow Diversion',      color: PALETTE.emerald },
      { num: '06', title: 'Governance',   sub: 'CRIM & RACCI',       color: PALETTE.coral },
    ];

    var startX = 96;
    var totalW = 1728;
    var gap = 36;
    var cardW = (totalW - gap * 5) / 6;
    var cardH = 178;
    var cardY = 232;

    for (var i = 0; i < steps.length; i++) {
      var st = steps[i];
      var x = startX + i * (cardW + gap);
      var k = easeOutCubic(span(tHold, i * 0.18, i * 0.18 + 0.42));

      // Connector arrow to next node
      if (i < steps.length - 1) {
        var ax1 = x + cardW + 4;
        var ax2 = x + cardW + gap - 4;
        var ay = cardY + cardH / 2;
        ctx.strokeStyle = 'rgba(207, 227, 245, 0.22)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(ax1, ay);
        ctx.lineTo(ax2, ay);
        ctx.stroke();

        var ck = easeOutCubic(span(tHold, i * 0.18 + 0.20, i * 0.18 + 0.46));
        if (ck > 0.01) {
          ctx.strokeStyle = st.color;
          ctx.lineWidth = 3.5;
          ctx.beginPath();
          ctx.moveTo(ax1, ay);
          ctx.lineTo(lerp(ax1, ax2, ck), ay);
          ctx.stroke();

          if (ck > 0.8) {
            ctx.fillStyle = st.color;
            ctx.beginPath();
            ctx.moveTo(ax2, ay);
            ctx.lineTo(ax2 - 9, ay - 6);
            ctx.lineTo(ax2 - 9, ay + 6);
            ctx.closePath();
            ctx.fill();
          }
        }
      }

      // Node card
      ctx.save();
      ctx.translate(0, lerp(18, 0, k));
      ctx.globalAlpha = lerp(0.35, 1.0, k);
      drawGlassCard(ctx, x, cardY, cardW, cardH, 18, k > 0.5 ? st.color : PALETTE.cardEdge, 0.94);

      // Step number badge
      drawRoundRect(ctx, x + 22, cardY + 22, 48, 30, 8);
      ctx.fillStyle = 'rgba(207, 227, 245, 0.10)';
      ctx.fill();
      ctx.strokeStyle = st.color;
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = '700 15px ' + PALETTE.mono;
      ctx.fillStyle = st.color;
      ctx.fillText(st.num, x + 46, cardY + 38);

      // Title + subtitle
      ctx.textAlign = 'left';
      ctx.font = '700 25px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.fg;
      ctx.fillText(st.title, x + 22, cardY + 100);
      ctx.font = '500 19px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.muted;
      ctx.fillText(st.sub, x + 22, cardY + 138);

      // Bottom accent bar
      drawRoundRect(ctx, x + 22, cardY + cardH - 16, (cardW - 44) * k, 4, 2);
      ctx.fillStyle = st.color;
      ctx.fill();
      ctx.restore();
    }

    // Subtle horizontal rule separating pipeline from closing title lockup
    var ruleP = easeOutCubic(span(tHold, 0.85, 1.45));
    var ruleW = 1120 * ruleP;
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.16)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(w / 2 - ruleW / 2, 488);
    ctx.lineTo(w / 2 + ruleW / 2, 488);
    ctx.stroke();

    // Animate DOM title lockup strictly using tHold so secs >= 1.7 is 100% static
    var copy = el.querySelector('.copy-overlay');
    if (copy) {
      var tk = easeOutCubic(span(tHold, 0.55, 1.55));
      copy.style.opacity = lerp(0.18, 1.0, tk).toFixed(4);
      copy.style.transform = 'translateY(' + lerp(22, 0, tk).toFixed(2) + 'px)';
    }
  },
});
