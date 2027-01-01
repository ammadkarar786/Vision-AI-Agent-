// Shot 6 (22.5-26.5s): Real-Time AI Governance Hub (CRIM Score, Risk Register, RACCI & Audit Seal)
register('s06', {
  draw: function (p, el, secs) {
    var g = getCanvasCtx(el);
    var ctx = g.ctx, w = g.w, h = g.h;

    drawBackdrop(ctx, w, h, 'tech');

    // Outer Omega Governance Hub dashboard panel (sits cleanly beneath top-left copy!)
    var dashX = 96, dashY = 278, dashW = 1728, dashH = 716;
    drawGlassCard(ctx, dashX, dashY, dashW, dashH, 24, 'rgba(207, 227, 245, 0.25)', 0.94);

    // Subtle internal header bar
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.font = '700 18px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.emerald;
    ctx.fillText('●  OMEGA GOVERNANCE HUB  ·  LIVE TELEMETRY', dashX + 36, dashY + 38);
    ctx.textAlign = 'right';
    ctx.fillStyle = PALETTE.muted;
    ctx.font = '600 16px ' + PALETTE.mono;
    ctx.fillText('SHED B  ·  OKARA ROTARY PARLOR  ·  A.R.I.S.E. FRAMEWORK', dashX + dashW - 36, dashY + 38);
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.14)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(dashX + 24, dashY + 68);
    ctx.lineTo(dashX + dashW - 24, dashY + 68);
    ctx.stroke();

    // LEFT WIDGET: CRIM Composite Risk Dial (21 GREEN -> 73 RED)
    var gx = dashX + 36, gy = dashY + 94, gw = 540, gh = 588;
    drawGlassCard(ctx, gx, gy, gw, gh, 20, 'rgba(240, 82, 82, 0.4)', 0.84);

    ctx.textAlign = 'left';
    ctx.font = '700 17px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.cyan;
    ctx.fillText('CRIM COMPOSITE RISK SCORE', gx + 30, gy + 38);

    var dialP = easeOutCubic(span(p, 0.10, 0.56));
    var crimVal = Math.round(lerp(21, 73, dialP));
    var dialCol = crimVal >= 65 ? PALETTE.coral : crimVal >= 40 ? PALETTE.amber : PALETTE.emerald;
    var posture = crimVal >= 65 ? 'RED · ACTION REQUIRED' : crimVal >= 40 ? 'AMBER · WATCH' : 'GREEN · OPTIMAL';

    var dcx = gx + gw / 2;
    var dcy = gy + 248;
    var dr = 152;
    // Background track arc
    ctx.lineCap = 'round';
    ctx.lineWidth = 28;
    ctx.strokeStyle = 'rgba(207, 227, 245, 0.10)';
    ctx.beginPath();
    ctx.arc(dcx, dcy, dr, Math.PI, Math.PI * 2);
    ctx.stroke();

    // Active value arc
    var endA = Math.PI + Math.PI * (crimVal / 100);
    ctx.strokeStyle = dialCol;
    ctx.beginPath();
    ctx.arc(dcx, dcy, dr, Math.PI, endA);
    ctx.stroke();

    // Hero CRIM number
    ctx.textAlign = 'center';
    ctx.font = '700 94px ' + PALETTE.sans;
    ctx.fillStyle = PALETTE.fg;
    ctx.fillText(String(crimVal), dcx, dcy - 22);
    ctx.font = '700 18px ' + PALETTE.mono;
    ctx.fillStyle = dialCol;
    ctx.fillText(posture, dcx, dcy + 36);

    // 5 A.R.I.S.E. Domain Mini Bars inside CRIM widget
    var domains = [
      { label: 'Algorithm',      from: 18, to: 78, col: PALETTE.coral },
      { label: 'Regulatory',     from: 15, to: 68, col: PALETTE.amber },
      { label: 'Infrastructure', from: 22, to: 44, col: PALETTE.cyan },
      { label: 'Security',       from: 14, to: 18, col: PALETTE.emerald },
      { label: 'Ethical',        from: 24, to: 52, col: PALETTE.amber },
    ];
    for (var di = 0; di < domains.length; di++) {
      var dm = domains[di];
      var val = lerp(dm.from, dm.to, dialP);
      var by = gy + 356 + di * 42;
      ctx.textAlign = 'left';
      ctx.font = '600 17px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.muted;
      ctx.fillText(dm.label, gx + 30, by);
      drawRoundRect(ctx, gx + 178, by - 7, 266, 14, 7);
      ctx.fillStyle = 'rgba(207, 227, 245, 0.12)';
      ctx.fill();
      drawRoundRect(ctx, gx + 178, by - 7, Math.max(10, 266 * (val / 100)), 14, 7);
      ctx.fillStyle = dm.col;
      ctx.fill();
      ctx.textAlign = 'right';
      ctx.font = '700 16px ' + PALETTE.mono;
      ctx.fillStyle = PALETTE.fg;
      ctx.fillText(Math.round(val), gx + gw - 30, by);
    }

    // TOP-RIGHT WIDGET: AI Risk Register (Auto-logged row slides in!)
    var rx = gx + gw + 32, ry = gy, rw = dashW - gw - 104, rh = 310;
    drawGlassCard(ctx, rx, ry, rw, rh, 20, 'rgba(207, 227, 245, 0.24)', 0.84);

    ctx.textAlign = 'left';
    ctx.font = '700 17px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.amber;
    ctx.fillText('AI RISK REGISTER · AUTO-REGISTERED INCIDENTS', rx + 30, ry + 38);

    // Table header
    ctx.font = '700 14px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.muted;
    ctx.fillText('ID', rx + 30, ry + 78);
    ctx.fillText('RISK EVENT / SCENARIO', rx + 195, ry + 78);
    ctx.fillText('DOMAIN', rx + 625, ry + 78);
    ctx.fillText('SCORE', rx + 820, ry + 78);
    ctx.fillText('SOURCE', rx + 945, ry + 78);

    // Baseline static rows
    function drawRiskRow(yPos, id, title, domain, score, source, accent, highlight) {
      drawRoundRect(ctx, rx + 22, yPos, rw - 44, 54, 12);
      ctx.fillStyle = highlight ? 'rgba(240, 82, 82, 0.16)' : 'rgba(207, 227, 245, 0.05)';
      ctx.fill();
      ctx.strokeStyle = highlight ? PALETTE.coral : 'rgba(207, 227, 245, 0.12)';
      ctx.lineWidth = highlight ? 2 : 1;
      ctx.stroke();

      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.font = '700 16px ' + PALETTE.mono;
      ctx.fillStyle = highlight ? '#FF8A8A' : PALETTE.cyan;
      ctx.fillText(id, rx + 38, yPos + 27);
      ctx.font = '600 17px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.fg;
      ctx.fillText(title, rx + 195, yPos + 27);
      ctx.font = '500 16px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.muted;
      ctx.fillText(domain, rx + 625, yPos + 27);
      ctx.font = '700 16px ' + PALETTE.mono;
      ctx.fillStyle = accent;
      ctx.fillText(score, rx + 820, yPos + 27);
      ctx.fillStyle = highlight ? PALETTE.amber : PALETTE.muted;
      ctx.fillText(source, rx + 945, yPos + 27);
    }

    // Animated auto-logged row OMG-RSK-06 snapping to top
    var newRowP = easeOutBack(span(p, 0.28, 0.56), 1.25);
    if (newRowP > 0.02) {
      ctx.save();
      ctx.globalAlpha = clamp(newRowP * 1.4);
      var slideX = lerp(48, 0, clamp(newRowP));
      ctx.translate(slideX, 0);
      drawRiskRow(ry + 102, 'OMG-RSK-06', 'LSD Outbreak · Cow #B-204 (Shed B)', 'Algorithm / Reg', '73 RED', 'AUTO-CRIM', '#FF8A8A', true);
      ctx.restore();
    }
    var shiftY = lerp(0, 66, clamp(newRowP));
    drawRiskRow(ry + 102 + shiftY, 'OMG-RSK-03', 'Mist-Fan Steam Lens Blur Drift', 'Infrastructure', '28 GRN', 'BASELINE', PALETTE.emerald, false);
    drawRiskRow(ry + 168 + shiftY * 0.92, 'OMG-RSK-02', 'EXIF / GPS Farm Location Leak', 'Regulatory', '19 GRN', 'BASELINE', PALETTE.emerald, false);

    // BOTTOM-RIGHT WIDGET: RACCI Accountability & Immutable Audit Trail
    var bx = rx, by = ry + rh + 28, bw = rw, bh = 250;
    drawGlassCard(ctx, bx, by, bw, bh, 20, 'rgba(24, 214, 143, 0.45)', 0.84);

    ctx.textAlign = 'left';
    ctx.font = '700 17px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.emerald;
    ctx.fillText('RACCI ACCOUNTABILITY MATRIX · INCIDENT #B-204', bx + 30, by + 38);

    var racci = [
      { role: 'Vet Lead',     badge: 'A', desc: 'Accountable · Sign-off', color: PALETTE.emerald, active: true,  t0: 0.42 },
      { role: 'FarmOps Lead', badge: 'R', desc: 'Responsible · Pen Move', color: PALETTE.amber,   active: true,  t0: 0.50 },
      { role: 'ML Engineer',  badge: 'C', desc: 'Consulted · Drift Check', color: PALETTE.cyan,   active: false, t0: 0.58 },
      { role: 'CISO',         badge: 'C', desc: 'Consulted · Audit Seal', color: PALETTE.cyan,    active: false, t0: 0.64 },
      { role: 'CAIO',         badge: 'I', desc: 'Informed · Risk Board',  color: PALETTE.muted,   active: false, t0: 0.70 },
    ];
    var cardGap = 16;
    var rcw = (bw - 60 - cardGap * 4) / 5;
    for (var ri = 0; ri < racci.length; ri++) {
      var rc = racci[ri];
      var rcx = bx + 30 + ri * (rcw + cardGap);
      var rcy = by + 70;
      var lit = easeOutCubic(span(p, rc.t0, rc.t0 + 0.14));
      drawGlassCard(ctx, rcx, rcy, rcw, 108, 14, lit > 0.4 && rc.active ? rc.color : PALETTE.cardEdge, 0.90);

      // Role letter pill
      ctx.save();
      drawRoundRect(ctx, rcx + 16, rcy + 16, 40, 40, 10);
      ctx.fillStyle = rc.active ? rc.color : 'rgba(207, 227, 245, 0.14)';
      ctx.globalAlpha = lerp(0.55, 1, lit);
      ctx.fill();
      ctx.restore();

      ctx.textAlign = 'center';
      ctx.font = '700 22px ' + PALETTE.mono;
      ctx.fillStyle = rc.active ? '#071312' : PALETTE.fg;
      ctx.fillText(rc.badge, rcx + 36, rcy + 37);

      ctx.textAlign = 'left';
      ctx.font = '700 17px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.fg;
      ctx.fillText(rc.role, rcx + 68, rcy + 36);
      ctx.font = '500 14px ' + PALETTE.sans;
      ctx.fillStyle = PALETTE.muted;
      ctx.fillText(rc.desc, rcx + 16, rcy + 80);
    }

    // Bottom immutable audit chain seal bar
    drawRoundRect(ctx, bx + 30, by + 194, bw - 60, 38, 10);
    ctx.fillStyle = 'rgba(24, 214, 143, 0.10)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(24, 214, 143, 0.45)';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.textAlign = 'left';
    ctx.font = '700 16px ' + PALETTE.mono;
    ctx.fillStyle = PALETTE.emerald;
    ctx.fillText('✓  AUDIT CHAIN SEALED  ·  SHA-256 #9F4A...E21C  ·  TIME-STAMPED FOR STATUTORY REVIEW', bx + 50, by + 214);

    drawPillBadge(ctx, 1824, 58, '06 / 07 · OMEGA GOVERNANCE', PALETTE.coral, 'rgba(11, 21, 32, 0.88)', true);
    drawCopyEntrance(el, p, 0.0, 0.16, 16);
  },
});
