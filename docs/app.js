(() => {
  const STORAGE_KEY = "radar_mx_manual_deals_v1";
  const DEFAULT_BANK_CAP = 4000;

  const state = {
    data: null,
    line: "manuel", // manuel | jael | ambos
    cashbackPct: 0, // 0 | 10 | 15 | 20
    tab: "radar",
    bankFilter: "todos", // todos | banamex | bbva | cupones
    filters: {
      priced: true,
      mxOnly: true,
      bankOnly: false,
      includeNews: false,
    },
    manualDeals: loadManualDeals(),
  };

  function loadManualDeals() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveManualDeals() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.manualDeals));
    } catch {
      // ignore storage quota errors
    }
  }

  function fmtMXN(n) {
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
    return "$" + Math.round(Number(n)).toLocaleString("es-MX") + " MXN";
  }

  function fmtMXNShort(n) {
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
    return "$" + Math.round(Number(n)).toLocaleString("es-MX");
  }

  function activeBankName() {
    if (state.line === "manuel") return "Banamex";
    if (state.line === "jael") return "BBVA";
    return "Banamex/BBVA";
  }

  function applyBankDiscount(price, pct = state.cashbackPct, cap = DEFAULT_BANK_CAP) {
    if (!price || pct <= 0) return price;
    const bonus = Math.min(Math.round((price * pct) / 100), cap);
    return Math.max(0, price - bonus);
  }

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function warrantyBadge(w) {
    if (w === "oficial") return '<span class="badge badge-emerald">Garantía MX oficial</span>';
    if (w === "revisar") return '<span class="badge badge-amber">Revisar vendedor MX</span>';
    if (w === "reacondicionado") return '<span class="badge badge-rose">Reacondicionado</span>';
    return '<span class="badge badge-rose">Importado (sin garantía MX)</span>';
  }

  function weightDeltaLabel(weightG) {
    if (!weightG) return "";
    if (state.line === "manuel") {
      const diff = weightG - 172;
      if (diff <= 0) return `${Math.abs(diff)}g más ligero que tu iPhone 14`;
      return `+${diff}g vs tu iPhone 14`;
    }
    if (state.line === "jael") {
      const diff = weightG - 168;
      if (diff <= 0) return `${Math.abs(diff)}g más ligero que el S23`;
      return `+${diff}g vs el Galaxy S23`;
    }
    return `${weightG} g`;
  }

  function matchesLine(itemLines) {
    if (state.line === "ambos") return true;
    return Array.isArray(itemLines) && itemLines.includes(state.line);
  }

  function renderProfileBanner() {
    const el = document.getElementById("profile-banner");
    const bankLabel = document.getElementById("bank-bar-label");
    bankLabel.textContent = `${activeBankName()}:`;
    if (!state.data) return;
    const p = state.data.profiles;

    if (state.line === "manuel") {
      const m = p.manuel;
      el.innerHTML = `
        <div>
          <h2>Línea Manuel · Compacto + IA + Productividad</h2>
          <p>${esc(m.priority)}</p>
        </div>
        <div class="profile-meta">
          <span class="meta-tag">Actual: ${esc(m.current_phone)}</span>
          <span class="meta-tag">TDC: Banamex · Meta ${esc(m.target_range)}</span>
        </div>
      `;
    } else if (state.line === "jael") {
      const j = p.jael;
      el.innerHTML = `
        <div>
          <h2>Línea Jael · Compacto + Office/Drive + Durabilidad</h2>
          <p>${esc(j.priority)}</p>
        </div>
        <div class="profile-meta">
          <span class="meta-tag">Actual: ${esc(j.current_phone)}</span>
          <span class="meta-tag">TDC: BBVA (Bancomer) · Meta ${esc(j.target_range)}</span>
        </div>
      `;
    } else {
      el.innerHTML = `
        <div>
          <h2>Vista Familiar · Manuel (Banamex) &amp; Jael (BBVA)</h2>
          <p>Seguimiento diario de smartphones compactos (6.2"–6.3") con garantía nacional MX y cupones bancarios.</p>
        </div>
        <div class="profile-meta">
          <span class="meta-tag">Manuel: Pixel 11 Pro / S26 / Xiaomi 17</span>
          <span class="meta-tag">Jael: S26 / Xiaomi 17 / Pixel 11 Pro</span>
        </div>
      `;
    }
  }

  function getFilteredModels(status) {
    if (!state.data) return [];
    const list = state.data.models.filter((m) => m.status === status && matchesLine(m.lines));
    return list.sort((a, b) => {
      if (state.line === "ambos") {
        return Math.min(a.priority.manuel, a.priority.jael) - Math.min(b.priority.manuel, b.priority.jael);
      }
      return (a.priority[state.line] || 9) - (b.priority[state.line] || 9);
    });
  }

  function getBestModelPrice(model) {
    const candidates = [];
    if (model.best_mx_observed && model.best_mx_observed.price_mxn) {
      candidates.push(model.best_mx_observed);
    }
    state.manualDeals
      .filter((d) => d.model_id === model.id && d.price_mxn && d.warranty_mx !== "importado")
      .forEach((d) => candidates.push(d));

    if (!candidates.length) return null;
    return candidates.reduce((best, cur) => (cur.price_mxn < best.price_mxn ? cur : best), candidates[0]);
  }

  function renderKPIs(activeModels) {
    const el = document.getElementById("kpi-strip");
    let bestDeal = null;
    let inZoneCount = 0;

    activeModels.forEach((m) => {
      const obs = getBestModelPrice(m);
      if (obs && obs.price_mxn) {
        const net = applyBankDiscount(obs.price_mxn);
        if (net <= m.target_price_mxn) inZoneCount += 1;
        if (!bestDeal || net < bestDeal.net) {
          bestDeal = { model: m.name, raw: obs.price_mxn, net, store: obs.store };
        }
      }
    });

    const bankCodes = (state.data && state.data.bank_codes) || [];
    const couponCount = bankCodes.filter((b) => b.is_coupon).length;

    el.innerHTML = `
      <div class="kpi-card">
        <div class="kpi-label">Mejor precio verificado${state.cashbackPct ? ` (${state.cashbackPct}% ${activeBankName()})` : ""}</div>
        <div class="kpi-value" style="color:var(--emerald)">${bestDeal ? fmtMXNShort(bestDeal.net) : "En vigilancia"}</div>
        <div class="kpi-sub">${bestDeal ? `${esc(bestDeal.model)} · ${esc(bestDeal.store)}` : "Sin lectura verificada aún"}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">En zona objetivo ($12k–$15k)</div>
        <div class="kpi-value">${inZoneCount} / ${activeModels.length}</div>
        <div class="kpi-sub">${inZoneCount > 0 ? "Listos para revisar garantía MX" : "Prueba simular 15%–20% bancario"}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Códigos Banamex / BBVA hoy</div>
        <div class="kpi-value" style="color:var(--cobalt)">${couponCount}</div>
        <div class="kpi-sub">Cupones activos · Lectura 1× al día</div>
      </div>
    `;
  }

  function renderModelCard(m) {
    const obs = getBestModelPrice(m);
    const hasPrice = Boolean(obs && obs.price_mxn);
    const rawPrice = hasPrice ? obs.price_mxn : null;
    const netPrice = hasPrice ? applyBankDiscount(rawPrice) : null;
    const official = m.official_price_mxn;
    const target = m.target_price_mxn;

    let pctToTarget = 0;
    let progressClass = "";
    let statusBadge = '<span class="badge badge-neutral">Monitoreando</span>';

    if (m.status === "proximo") {
      statusBadge = '<span class="badge badge-cobalt">Lanzamiento 2027</span>';
    } else if (hasPrice) {
      const totalDropNeeded = Math.max(1, official - target);
      const currentDrop = Math.max(0, official - netPrice);
      pctToTarget = Math.min(100, Math.round((currentDrop / totalDropNeeded) * 100));

      if (netPrice <= target) {
        progressClass = "hit";
        statusBadge = '<span class="badge badge-emerald">¡En precio meta!</span>';
      } else if (netPrice <= target + 2500) {
        progressClass = "near";
        statusBadge = '<span class="badge badge-amber">Muy cerca</span>';
      } else {
        statusBadge = '<span class="badge badge-neutral">Esperar oferta</span>';
      }
    }

    const lineBadges = m.lines
      .map((l) => `<span class="badge badge-neutral">${l === "manuel" ? "Manuel" : "Jael"}</span>`)
      .join("");

    const linkLabels = {
      google_store: "Google Store MX",
      samsung_store: "Samsung MX",
      xiaomi_store: "Xiaomi MX",
      amazon_clean: "Amazon MX",
      keepa: "Keepa (histórico)",
      mercadolibre: "Mercado Libre",
      liverpool: "Liverpool",
      promodescuentos: "Promodescuentos",
    };

    const linksHtml = Object.entries(m.links || {})
      .filter(([k]) => linkLabels[k])
      .map(([k, url]) => `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${linkLabels[k]} ↗</a>`)
      .join("");

    const up = m.real_upgrade;
    const upgradeHtml = up
      ? `
        <div class="upgrade-box ${esc(up.tone || "")}">
          <div class="upgrade-head">
            <span class="upgrade-title">Mejora real (${esc(up.vs_model)})</span>
            <span class="upgrade-verdict">${esc(up.verdict)}</span>
          </div>
          <div>${esc(up.summary)}</div>
        </div>
      `
      : "";

    return `
      <article class="model-card">
        <div class="model-top">
          <div>
            <h4 class="model-title">${esc(m.name)}</h4>
            <div class="model-gen">${esc(m.generation)} · ${esc(m.storage_base)}</div>
          </div>
          <div class="badges">${statusBadge}</div>
        </div>

        <div class="badges">
          ${lineBadges}
          <span class="badge badge-neutral">${esc(m.screen.split(" ")[0])} · ${m.weight_g}g</span>
          ${obs ? warrantyBadge(obs.warranty_mx) : ""}
        </div>

        <div class="price-box">
          <div>
            <div class="price-col-label">${hasPrice ? (state.cashbackPct > 0 ? `Neto (${state.cashbackPct}% ${activeBankName()})` : "Mejor visto MX") : "Precio oficial ref."}</div>
            <div class="price-main ${netPrice && netPrice <= target ? "hit" : state.cashbackPct > 0 && hasPrice ? "net" : ""}">
              ${hasPrice ? fmtMXNShort(netPrice) : fmtMXNShort(official)}
            </div>
            <div class="price-note">
              ${
                hasPrice
                  ? state.cashbackPct > 0
                    ? `Etiqueta: ${fmtMXNShort(rawPrice)} · ${esc(obs.store)}`
                    : `${esc(obs.store)} (${esc(obs.date)})`
                  : "Aún sin oferta verificada"
              }
            </div>
          </div>
          <div style="text-align:right;">
            <div class="price-col-label">Meta compra</div>
            <div class="price-main" style="font-size:1.05rem;">${fmtMXNShort(target)}</div>
            <div class="price-strike">Oficial: ${fmtMXNShort(official)}</div>
          </div>
        </div>

        ${
          m.status === "activo"
            ? `<div class="progress-wrap">
                <div class="progress-head">
                  <span>Avance hacia tu meta</span>
                  <strong>${hasPrice ? `${pctToTarget}%` : "Sin lectura"}</strong>
                </div>
                <div class="progress-track">
                  <div class="progress-fill ${progressClass}" style="width:${pctToTarget}%"></div>
                </div>
              </div>`
            : ""
        }

        <div class="specs-mini">
          <div><strong>Chip:</strong> ${esc(m.chip)}</div>
          <div><strong>RAM:</strong> ${esc(m.ram)}</div>
          <div><strong>Batería:</strong> ${esc(m.battery)}</div>
          <div><strong>Ergonomía:</strong> ${esc(weightDeltaLabel(m.weight_g))}</div>
        </div>

        ${upgradeHtml}

        <div class="why-box">
          <strong>Por qué encaja:</strong> ${esc(m.why_fits)}<br/>
          <span style="color:var(--ink-muted)"><strong>Ojo garantía:</strong> ${esc(m.watch_out)}</span>
        </div>

        <div class="quick-links">${linksHtml}</div>
      </article>
    `;
  }

  function renderRadar() {
    const activeModels = getFilteredModels("activo");
    const upcomingModels = getFilteredModels("proximo");

    renderKPIs(activeModels);

    document.getElementById("models-count-label").textContent = `${activeModels.length} modelos compactos`;
    document.getElementById("models-grid").innerHTML =
      activeModels.map(renderModelCard).join("") || '<div class="empty-state">No hay modelos activos para esta selección.</div>';

    document.getElementById("upcoming-grid").innerHTML =
      upcomingModels.map(renderModelCard).join("") || '<div class="empty-state">No hay lanzamientos 2027 para esta línea.</div>';
  }

  function getCombinedDeals() {
    if (!state.data) return [];
    const live = (state.data.live_deals || []).map((d) => ({ ...d, isManual: false }));
    const hist = (state.data.recent_price_history || []).map((d) => ({ ...d, kind: "oferta", isManual: false }));
    const manual = state.manualDeals.map((d) => ({ ...d, kind: "oferta", isManual: true }));

    const seen = new Set();
    const merged = [];
    for (const item of [...manual, ...live, ...hist]) {
      const k = `${item.model_id}|${item.store}|${item.price_mxn || item.title}`;
      if (seen.has(k)) continue;
      seen.add(k);
      merged.push(item);
    }
    return merged;
  }

  function renderDeals() {
    const all = getCombinedDeals().filter((d) => {
      if (!matchesLine(d.lines)) return false;
      if (state.filters.priced && !d.price_mxn) return false;
      if (state.filters.mxOnly && (d.warranty_mx === "importado" || d.warranty_mx === "reacondicionado")) return false;
      if (state.filters.bankOnly && !d.banamex_mention && !d.bbva_mention && !d.bank_promo_mention) return false;
      if (!state.filters.includeNews && d.kind === "noticia") return false;
      return true;
    });

    document.getElementById("deals-count-label").textContent = `${all.length} registros`;

    const listEl = document.getElementById("deals-list");
    if (!all.length) {
      listEl.innerHTML = `
        <div class="empty-state">
          No hay ofertas con estos filtros en este momento.<br/>
          Recuerda que filtramos precios irreales y accesorios; puedes activar <strong>"Noticias 2027"</strong> o registrar una oferta manualmente arriba.
        </div>
      `;
    } else {
      listEl.innerHTML = all
        .map((d) => {
          const net = d.price_mxn ? applyBankDiscount(d.price_mxn) : null;
          const tagHtml = [
            `<span class="badge badge-neutral">${esc(d.model_name)}</span>`,
            warrantyBadge(d.warranty_mx),
            d.banamex_mention ? '<span class="badge badge-cobalt">Banamex</span>' : "",
            d.bbva_mention ? '<span class="badge badge-bbva">BBVA</span>' : "",
            d.isManual ? '<span class="badge badge-amber">Manual</span>' : "",
            d.temperature ? `<span class="badge badge-neutral">🔥 ${esc(d.temperature)}</span>` : "",
          ].join("");

          const href = d.url || "#";
          return `
            <a class="deal-card" href="${esc(href)}" target="_blank" rel="noopener noreferrer">
              <div class="deal-info">
                <div class="badges">${tagHtml}</div>
                <div class="deal-title">${esc(d.title)}</div>
                <div class="deal-meta">
                  <span><strong>${esc(d.store)}</strong></span>
                  <span>· ${esc(d.source || "Registro")}</span>
                  <span>· ${esc(d.date || "")}</span>
                </div>
              </div>
              <div class="deal-price-col">
                ${
                  d.price_mxn
                    ? `<div class="deal-price">${fmtMXNShort(d.price_mxn)}</div>
                       ${
                         state.cashbackPct > 0
                           ? `<div class="deal-price-net">~${fmtMXNShort(net)} c/ ${activeBankName()}</div>`
                           : '<div class="deal-price-net" style="color:var(--ink-muted)">MXN</div>'
                       }`
                    : '<span class="badge badge-neutral">Ver nota ↗</span>'
                }
              </div>
            </a>
          `;
        })
        .join("");
    }
  }

  function renderBankCodes() {
    const listEl = document.getElementById("bank-codes-list");
    const countEl = document.getElementById("bank-codes-count");
    const items = (state.data && state.data.bank_codes) || [];

    const filtered = items.filter((b) => {
      const banks = b.banks || [];
      if (state.bankFilter === "banamex") return banks.includes("banamex");
      if (state.bankFilter === "bbva") return banks.includes("bbva");
      if (state.bankFilter === "cupones") return Boolean(b.is_coupon);
      return true;
    });

    countEl.textContent = `${filtered.length} activos`;

    if (!filtered.length) {
      listEl.innerHTML = '<div class="empty-state">No se detectaron códigos bancarios con este filtro en la última lectura. Usa los accesos rápidos arriba para revisar en tiempo real.</div>';
      return;
    }

    listEl.innerHTML = filtered
      .slice(0, 14)
      .map((b) => {
        const banks = b.banks || [];
        const badges = [
          banks.includes("banamex") ? '<span class="badge badge-cobalt">Banamex (Manuel)</span>' : "",
          banks.includes("bbva") ? '<span class="badge badge-bbva">BBVA (Jael)</span>' : "",
          b.is_coupon ? '<span class="badge badge-emerald">Cupón / Código</span>' : '<span class="badge badge-neutral">Campaña</span>',
          b.code ? `<span class="code-chip">${esc(b.code)}</span>` : "",
          b.temperature ? `<span class="badge badge-neutral">🔥 ${esc(b.temperature)}</span>` : "",
        ].join("");

        return `
          <a class="deal-card" href="${esc(b.url)}" target="_blank" rel="noopener noreferrer">
            <div class="deal-info">
              <div class="badges">${badges}</div>
              <div class="deal-title">${esc(b.title)}</div>
              <div class="deal-meta">
                <span><strong>${esc(b.store)}</strong></span>
                <span>· ${esc(b.source)}</span>
                <span>· ${esc(b.pub_date || b.date || "")}</span>
              </div>
            </div>
            <div class="deal-price-col">
              ${b.discount ? `<div class="deal-price" style="color:var(--cobalt)">${esc(b.discount)}</div>` : '<span class="badge badge-neutral">Abrir ↗</span>'}
              <div class="deal-price-net" style="color:var(--ink-muted)">Ver cupón ↗</div>
            </div>
          </a>
        `;
      })
      .join("");
  }

  function populateModelSelects() {
    if (!state.data) return;
    const opts = state.data.models
      .map((m) => `<option value="${esc(m.id)}">${esc(m.name)} (Meta: ${fmtMXNShort(m.target_price_mxn)})</option>`)
      .join("");
    document.getElementById("m-model").innerHTML = opts;
    document.getElementById("c-model").innerHTML = opts;
  }

  function renderCalculator() {
    if (!state.data) return;
    const bank = document.getElementById("c-bank").value;
    const mid = document.getElementById("c-model").value;
    const model = state.data.models.find((m) => m.id === mid) || state.data.models[0];

    const price = Math.max(0, Number(document.getElementById("c-price").value) || 0);
    const couponPct = Math.max(0, Number(document.getElementById("c-coupon-pct").value) || 0);
    const couponMxn = Math.max(0, Number(document.getElementById("c-coupon-mxn").value) || 0);
    const bankPct = Math.max(0, Number(document.getElementById("c-bank-pct").value) || 0);
    const bankCap = Math.max(0, Number(document.getElementById("c-bank-cap").value) || 0);
    const tradeIn = Math.max(0, Number(document.getElementById("c-tradein").value) || 0);
    const msi = Math.max(1, Number(document.getElementById("c-msi").value) || 1);

    const afterPctCoupon = Math.round(price * (1 - couponPct / 100));
    const storePayable = Math.max(0, afterPctCoupon - couponMxn);
    const rawBonus = Math.round((storePayable * bankPct) / 100);
    const bankBonus = bankCap > 0 ? Math.min(rawBonus, bankCap) : rawBonus;
    const netBeforeTrade = Math.max(0, storePayable - bankBonus);
    const finalNet = Math.max(0, netBeforeTrade - tradeIn);
    const savingsVsOfficial = Math.max(0, model.official_price_mxn - netBeforeTrade);
    const savingsPct = Math.round((savingsVsOfficial / model.official_price_mxn) * 100);
    const monthlyPay = Math.round(storePayable / msi);

    let verdictClass = "verdict-wait";
    let verdictText = "Esperar mejor ventana o código bancario (Hot Sale / Prime Day / Buen Fin)";
    if (netBeforeTrade <= model.dream_price_mxn) {
      verdictClass = "verdict-buy";
      verdictText = "🔥 ¡PRECIO HISTÓRICO! Comprar ya (confirmando garantía oficial MX)";
    } else if (netBeforeTrade <= model.target_price_mxn) {
      verdictClass = "verdict-buy";
      verdictText = "✅ ¡EN TU META! Excelente momento para comprar";
    } else if (netBeforeTrade <= model.target_price_mxn + 2000) {
      verdictClass = "verdict-good";
      verdictText = "👍 Muy cerca — con un código bancario de $2,000–$3,000 queda en meta";
    } else if (netBeforeTrade >= model.official_price_mxn * 0.92) {
      verdictClass = "verdict-skip";
      verdictText = "⛔ Sobreprecio — casi a precio de lista, no compres todavía";
    }

    document.getElementById("calc-result").innerHTML = `
      <div class="res-label">Costo neto real (${esc(model.name)} · ${esc(bank)})</div>
      <div class="res-big">${fmtMXN(finalNet)}</div>
      <div class="calc-breakdown">
        <div class="calc-row"><span>Precio etiqueta</span><strong>${fmtMXN(price)}</strong></div>
        <div class="calc-row"><span>A pagar en tienda (tras cupón/código)</span><strong>${fmtMXN(storePayable)}</strong></div>
        <div class="calc-row"><span>Bonificación ${esc(bank)} (${bankPct}%${bankCap ? `, tope ${fmtMXNShort(bankCap)}` : ""})</span><strong style="color:#5eead4">− ${fmtMXN(bankBonus)}</strong></div>
        <div class="calc-row"><span>Neto antes de vender equipo actual</span><strong>${fmtMXN(netBeforeTrade)}</strong></div>
        ${tradeIn > 0 ? `<div class="calc-row"><span>Venta / canje equipo actual</span><strong style="color:#5eead4">− ${fmtMXN(tradeIn)}</strong></div>` : ""}
        <div class="calc-row"><span>Mensualidad estimada (${msi} ${msi === 1 ? "pago" : "MSI"})</span><strong>${fmtMXN(monthlyPay)}/mes</strong></div>
        <div class="calc-row"><span>Ahorro real vs oficial (${fmtMXNShort(model.official_price_mxn)})</span><strong style="color:#5eead4">${fmtMXN(savingsVsOfficial)} (${savingsPct}%)</strong></div>
      </div>
      <div class="verdict-pill ${verdictClass}">${verdictText}</div>
    `;
  }

  function renderCalendar() {
    if (!state.data) return;
    const list = (state.data.calendar_2027 || []).filter((c) => matchesLine(c.lines));
    document.getElementById("calendar-list").innerHTML = list
      .map(
        (c) => `
      <div class="timeline-item">
        <div class="timeline-month">${esc(c.month)}</div>
        <h4>${esc(c.event)}</h4>
        <p>${esc(c.impact)}</p>
      </div>
    `
      )
      .join("");
  }

  function updateChecklistVerdict() {
    const boxes = Array.from(document.querySelectorAll("#gen-checklist input[type='checkbox']"));
    const count = boxes.filter((b) => b.checked).length;
    const el = document.getElementById("checklist-verdict");
    if (count === 0) {
      el.style.color = "var(--ink-muted)";
      el.textContent = "Marca los puntos que cumpla el modelo nuevo cuando salga en 2027 para obtener un veredicto.";
    } else if (count === 1) {
      el.style.color = "var(--amber)";
      el.textContent = `Solo cumple ${count}/4: probable sobrepago. Conviene comprar la generación anterior en oferta ($12k–$15k).`;
    } else if (count === 2) {
      el.style.color = "var(--cobalt)";
      el.textContent = `Cumple ${count}/4: mejora moderada. Solo cómpralo si con Banamex/BBVA baja cerca de $15,000 MXN.`;
    } else {
      el.style.color = "var(--emerald)";
      el.textContent = `Cumple ${count}/4: ¡Salto generacional real! Sí justifica apuntar al modelo nuevo en Hot Sale o Buen Fin.`;
    }
  }

  function exportCSV() {
    const rows = getCombinedDeals().filter((d) => d.price_mxn);
    const header = ["Fecha", "Modelo", "Línea", "Tienda", "Precio MXN", "Garantía MX", "Banamex", "BBVA", "Fuente", "Título", "URL"];
    const lines = [
      header.join(","),
      ...rows.map((r) =>
        [
          r.date || "",
          r.model_name || "",
          (r.lines || []).join("/"),
          r.store || "",
          r.price_mxn || "",
          r.warranty_mx || "",
          r.banamex_mention ? "Sí" : "No",
          r.bbva_mention ? "Sí" : "No",
          r.source || "",
          `"${String(r.title || "").replace(/"/g, '""')}"`,
          r.url || "",
        ].join(",")
      ),
    ];
    const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `radar-smartphones-mx-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
  }

  function renderAll() {
    renderProfileBanner();
    renderRadar();
    renderDeals();
    renderBankCodes();
    renderCalculator();
    renderCalendar();
  }

  async function loadData(forceBust = false) {
    const label = document.getElementById("updated-label");
    try {
      const qs = forceBust ? `?t=${Date.now()}` : "";
      const res = await fetch(`data/radar.json${qs}`, { cache: "no-store" });
      if (!res.ok) throw new Error("HTTP " + res.status);
      state.data = await res.json();
      label.textContent = `Actualizado: ${state.data.updated_at_mx}`;
      populateModelSelects();
      renderAll();
    } catch (err) {
      label.textContent = "Sin conexión al feed — mostrando caché local";
      console.error(err);
    }
  }

  function bindEvents() {
    // Ocultar botón "Poner en inicio" si ya está abierto como app instalada
    const isStandalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
    const installBtn = document.getElementById("btn-install-help");
    const installBanner = document.getElementById("install-banner");
    if (isStandalone && installBtn) {
      installBtn.style.display = "none";
    } else if (installBtn) {
      installBtn.addEventListener("click", () => installBanner.classList.toggle("open"));
      document.getElementById("btn-close-install").addEventListener("click", () => installBanner.classList.remove("open"));
    }

    // Line selector (Manuel | Jael | Ambos)
    document.querySelectorAll(".segmented button").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".segmented button").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.line = btn.dataset.line;
        if (state.line === "manuel") document.getElementById("c-bank").value = "Banamex";
        if (state.line === "jael") document.getElementById("c-bank").value = "BBVA";
        renderAll();
      });
    });

    // Bank quick cashback bar
    document.querySelectorAll(".banamex-chips button").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".banamex-chips button").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.cashbackPct = Number(btn.dataset.cashback) || 0;
        renderRadar();
        renderDeals();
      });
    });

    // Bottom navigation tabs
    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.tab = btn.dataset.tab;
        document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
        document.getElementById(`view-${state.tab}`).classList.add("active");
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    });

    // Deal filter chips
    document.querySelectorAll("#deal-filters .chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const key = chip.dataset.filter;
        state.filters[key] = !state.filters[key];
        chip.classList.toggle("active", state.filters[key]);
        renderDeals();
      });
    });

    // Bank code filter chips
    document.querySelectorAll("#bank-filters .chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        document.querySelectorAll("#bank-filters .chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        state.bankFilter = chip.dataset.bfilter;
        renderBankCodes();
      });
    });

    // Manual offer drawer
    const drawer = document.getElementById("manual-form");
    document.getElementById("btn-toggle-manual").addEventListener("click", () => drawer.classList.toggle("open"));
    document.getElementById("btn-close-manual").addEventListener("click", () => drawer.classList.remove("open"));
    document.getElementById("btn-export-csv").addEventListener("click", exportCSV);
    document.getElementById("btn-refresh").addEventListener("click", () => loadData(true));

    drawer.addEventListener("submit", (e) => {
      e.preventDefault();
      if (!state.data) return;
      const modelId = document.getElementById("m-model").value;
      const model = state.data.models.find((m) => m.id === modelId);
      const price = Number(document.getElementById("m-price").value);
      const store = document.getElementById("m-store").value.trim();
      const warranty = document.getElementById("m-warranty").value;
      const note = document.getElementById("m-note").value.trim();
      const url = document.getElementById("m-url").value.trim();

      state.manualDeals.unshift({
        id: `manual-${Date.now()}`,
        date: new Date().toISOString().slice(0, 10),
        model_id: modelId,
        model_name: model ? model.name : modelId,
        title: note ? `${model.name} — ${note}` : `${model.name} en ${store}`,
        store,
        price_mxn: price,
        warranty_mx: warranty,
        banamex_mention: /banamex/i.test(note),
        bbva_mention: /bbva|bancomer/i.test(note),
        bank_promo_mention: /banamex|bbva|bancomer|msi|cup[oó]n|c[oó]digo|bonificaci[oó]n|paypal/i.test(note),
        source: "Registro manual",
        url: url || (model && model.links && model.links.promodescuentos) || "#",
        lines: model ? model.lines : ["manuel", "jael"],
        compact: true,
      });
      saveManualDeals();
      drawer.reset();
      drawer.classList.remove("open");
      renderRadar();
      renderDeals();
    });

    // Calculator inputs
    ["c-bank", "c-model", "c-price", "c-coupon-pct", "c-coupon-mxn", "c-bank-pct", "c-bank-cap", "c-tradein", "c-msi"].forEach((id) => {
      document.getElementById(id).addEventListener("input", renderCalculator);
      document.getElementById(id).addEventListener("change", renderCalculator);
    });

    // Calculator presets
    document.querySelectorAll("[data-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = btn.dataset.preset;
        if (p === "flash20") {
          document.getElementById("c-coupon-pct").value = 0;
          document.getElementById("c-coupon-mxn").value = 0;
          document.getElementById("c-bank-pct").value = 20;
          document.getElementById("c-bank-cap").value = 3000;
          document.getElementById("c-msi").value = "12";
        } else if (p === "code2500") {
          document.getElementById("c-coupon-mxn").value = 2500;
          document.getElementById("c-bank-pct").value = 0;
        } else if (p === "hotsale") {
          document.getElementById("c-bank").value = "Banamex";
          document.getElementById("c-coupon-mxn").value = 0;
          document.getElementById("c-bank-pct").value = 15;
          document.getElementById("c-bank-cap").value = 4000;
          document.getElementById("c-msi").value = "12";
        } else if (p === "bbva15") {
          document.getElementById("c-bank").value = "BBVA";
          document.getElementById("c-coupon-mxn").value = 2000;
          document.getElementById("c-bank-pct").value = 10;
          document.getElementById("c-bank-cap").value = 3000;
          document.getElementById("c-msi").value = "12";
        } else if (p === "iphone14") {
          document.getElementById("c-tradein").value = 6500;
        } else if (p === "s23") {
          document.getElementById("c-tradein").value = 5000;
        }
        renderCalculator();
      });
    });

    // Anti-overpayment checklist
    document.querySelectorAll("#gen-checklist input").forEach((cb) => {
      cb.addEventListener("change", updateChecklistVerdict);
    });
    updateChecklistVerdict();
  }

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("sw.js").catch(() => {});
    });
  }

  bindEvents();
  loadData();
})();
