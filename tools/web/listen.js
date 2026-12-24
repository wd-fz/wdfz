"use strict";
// Does a built site make a sound? Enters it like a player and measures what reaches the speakers.
// node tools/web/listen.js http://127.0.0.1:8080/
const {chromium} = require("playwright");

const SECONDS = 12, SILENT_DB = -60;

(async () => {
  const browser = await chromium.launch({args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]});
  const page = await browser.newPage({viewport: {width: 640, height: 360}});
  page.on("pageerror", error => console.log("page error:", String(error).slice(0, 300)));
  await page.addInitScript(() => {
    const real = Object.getOwnPropertyDescriptor(BaseAudioContext.prototype, "destination").get, taps = new WeakMap();
    Object.defineProperty(BaseAudioContext.prototype, "destination", {get() {
      if (!taps.has(this)) {
        globalThis.heard = new AnalyserNode(this, {fftSize: 32768});
        heard.connect(real.call(this));
        taps.set(this, heard);
      }
      return taps.get(this);
    }});
  });
  await page.goto(process.argv[2]);
  await page.waitForFunction(() => !document.getElementById("play").disabled);
  await page.click("#play");
  await page.waitForFunction(() => globalThis.heard?.context.state === "running", null, {timeout: 120000});
  const levels = [];
  for (let i = 0; i < SECONDS; i++) {
    await page.waitForTimeout(1000);
    levels.push(await page.evaluate(() => {
      const wave = new Float32Array(heard.fftSize);
      heard.getFloatTimeDomainData(wave);
      return Math.round(10 * Math.log10(wave.reduce((sum, v) => sum + v * v, 0) / wave.length + 1e-18));
    }));
  }
  const sound = await page.evaluate(() => globalThis.campusSound?.state());
  await browser.close();
  console.log(`dB each second: ${levels.join(" ")}`, sound ?? "(the page has no sound.js)");
  if (Math.max(...levels) < SILENT_DB) throw Error("The site is silent");
})().catch(error => { console.error(String(error)); process.exit(1); });
