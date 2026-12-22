fetch("/prices.json").then((r) => r.json()).then((prices) => {
  document.querySelector("#prices").innerHTML = prices
    .map((p) => `<li>${p.name}: <strong>${p.price}</strong></li>`).join("");
});
