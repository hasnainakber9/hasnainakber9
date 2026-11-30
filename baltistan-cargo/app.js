(function () {
  const { rates, whatsappNumber, brand } = window.BC_CONFIG;
  const form = document.getElementById("booking");
  const $ = (id) => document.getElementById(id);

  $("pickupFee").textContent = BC.rs(rates.doorPickup);
  $("deliveryFee").textContent = BC.rs(rates.doorDelivery);
  $("codNote").textContent = `We collect the cash and send it to you. Fee: ${rates.codPct * 100}% of the amount, minimum ${BC.rs(rates.codMin)}.`;

  function read() {
    const d = new FormData(form);
    return {
      dir: d.get("dir"),
      kg: d.get("kg"),
      goods: String(d.get("goods") || "").trim(),
      pickup: d.has("pickup"),
      pickupAddress: String(d.get("pickupAddress") || "").trim(),
      delivery: d.has("delivery"),
      deliveryAddress: String(d.get("deliveryAddress") || "").trim(),
      cod: d.get("cod"),
      name: String(d.get("name") || "").trim(),
      phone: String(d.get("phone") || "").trim(),
    };
  }

  function render() {
    const input = read();
    $("pickupAddressField").hidden = !input.pickup;
    $("deliveryAddressField").hidden = !input.delivery;
    const q = BC.quote(input, rates);
    const dl = $("quote");
    dl.replaceChildren();
    const line = (label, value, cls) => {
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = label;
      dd.textContent = value;
      if (cls) dt.className = dd.className = cls;
      dl.append(dt, dd);
    };
    if (!q.kg) {
      line("Enter the weight to see your price", "");
      return q;
    }
    const atMin = q.freight === rates.minCharge && q.kg * rates.perKg[input.dir] < rates.minCharge;
    line(atMin ? "Freight (minimum charge)" : `Freight: ${q.kg} kg × ${BC.rs(rates.perKg[input.dir])}`, BC.rs(q.freight));
    if (q.pickup) line("Pickup from your address", BC.rs(q.pickup));
    if (q.delivery) line("Delivery to the door", BC.rs(q.delivery));
    if (q.codFee) line(`Cash collection fee on ${BC.rs(q.cod)}`, BC.rs(q.codFee));
    line("Total", BC.rs(q.total), "total");
    return q;
  }

  function validate(input, q) {
    if (!q.kg) return ["Enter the weight in kg.", "kg"];
    if (!input.goods) return ["Tell us what the goods are.", "goods"];
    if (input.pickup && !input.pickupAddress) return ["Enter the pickup address.", "pickupAddress"];
    if (input.delivery && !input.deliveryAddress) return ["Enter the delivery address.", "deliveryAddress"];
    if (!input.name) return ["Enter your name.", "name"];
    if (!BC.normalizePhone(input.phone)) return ["Enter a valid mobile number, like 0300 1234567.", "phone"];
    return null;
  }

  form.addEventListener("input", () => {
    $("error").hidden = true;
    render();
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const input = read();
    const q = render();
    const problem = validate(input, q);
    if (problem) {
      $("error").textContent = problem[0];
      $("error").hidden = false;
      $(problem[1]).focus();
      return;
    }
    const message = BC.buildMessage({ ...input, kg: q.kg, cod: q.cod, total: q.total, brand, ref: BC.makeRef(input.dir) });
    const url = `https://wa.me/${whatsappNumber || ""}?text=${encodeURIComponent(message)}`;
    window.open(url, "_blank", "noopener");
  });

  render();
})();
