// ThermoHome front end: clock, live readings over Socket.IO and schedule sliders.
(function () {
  "use strict";

  // ----- Clock -------------------------------------------------------------
  const clock = document.getElementById("clock");
  const clockFormat = new Intl.DateTimeFormat(navigator.language, {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });

  function tick() {
    clock.textContent = clockFormat.format(new Date());
  }
  tick();
  setInterval(tick, 1000);

  // ----- Live readings -----------------------------------------------------
  const socket = io();

  socket.on("state", (state) => {
    document.getElementById("simulated").hidden = !state.simulated;
    const temperature = document.getElementById("temperature");
    if (!temperature) {
      return; // not on the dashboard
    }
    temperature.textContent = state.temperature.toFixed(1);
    document.getElementById("humidity").textContent = Math.round(state.humidity);
    const flame = document.getElementById("flame");
    flame.classList.toggle("on", state.heating);
    document.getElementById("heating-label").textContent = state.heating ? "Boiler on" : "Boiler off";
  });

  // ----- Schedule sliders --------------------------------------------------
  // Times are hours as floats with half-hour steps (6.5 = 06:30).
  const hoursToLabel = (value) => {
    const hours = Math.floor(value);
    const minutes = Math.round((value - hours) * 60);
    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
  };

  document.querySelectorAll(".time-slider").forEach((slider) => {
    const input = document.getElementById(slider.dataset.input);
    noUiSlider.create(slider, {
      start: input.value.split(",").map(Number),
      // Highlight the three heating windows (between handle pairs).
      connect: [false, true, false, true, false, true, false],
      range: { min: 0, max: 24 },
      step: 0.5,
      orientation: "vertical",
      direction: "rtl",
      tooltips: { to: hoursToLabel },
    });
    slider.noUiSlider.on("update", (values) => {
      input.value = values.map((v) => Number(v).toFixed(1)).join(",");
    });
  });
})();
