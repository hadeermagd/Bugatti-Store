// Plays an engine sound when the visitor clicks ENTER, then opens the shop.
// Browsers block autoplay until the user interacts, so the sound starts on this click.
// If static/sound/engine.mp3 exists it is played; otherwise a synthesized engine rev is used.
function synthEngine() {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  const ctx = new Ctx();
  const out = ctx.createGain();
  const filter = ctx.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.value = 900;
  out.gain.setValueAtTime(0.0001, ctx.currentTime);
  out.gain.exponentialRampToValueAtTime(0.5, ctx.currentTime + 0.3);
  out.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 3.2);
  filter.connect(out); out.connect(ctx.destination);
  [1, 2, 3, 4].forEach(function (mult, i) {           // layered saw waves = rough engine tone
    const o = ctx.createOscillator();
    o.type = i % 2 ? "square" : "sawtooth";
    o.frequency.setValueAtTime(28 * mult, ctx.currentTime);
    o.frequency.exponentialRampToValueAtTime(95 * mult, ctx.currentTime + 1.2);   // rev up
    o.frequency.exponentialRampToValueAtTime(60 * mult, ctx.currentTime + 3);     // settle
    o.connect(filter); o.start(); o.stop(ctx.currentTime + 3.3);
  });
}

function startEngine(soundUrl, nextUrl) {
  document.getElementById("enter").disabled = true;
  const go = function () { window.location.href = nextUrl; };
  fetch(soundUrl, { method: "HEAD" }).then(function (r) {
    if (r.ok) {
      const a = new Audio(soundUrl);
      a.play().catch(synthEngine);
    } else { synthEngine(); }
  }).catch(synthEngine);
  setTimeout(go, 3200);
}
