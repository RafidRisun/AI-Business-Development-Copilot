// Six seconds per verified view. Encode locally with Playwright's bundled FFmpeg.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFile, readdir } from "node:fs/promises";
import { homedir } from "node:os";
import { chromium } from "@playwright/test";
import { out } from "./review.mjs";

assert.equal(process.env.APP_ENV, "test");
const chapters = JSON.parse(await readFile(out + "/chapters.json", "utf8"));
assert.equal(chapters.length, 15);
const cache = homedir() + "/.cache/ms-playwright";
const binary = (await readdir(cache)).find(file => file.startsWith("ffmpeg-"));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
await page.setContent(`
<style>
*{box-sizing:border-box}body{margin:0;background:#0b2531;color:#f6fffe;font:26px Arial,sans-serif}
header,footer{display:flex;align-items:center;justify-content:space-between;margin:0 80px}
header{height:76px;font-size:20px;letter-spacing:2px;font-weight:bold}
span{color:#85e2cf}img{margin:0 80px;border-radius:12px;display:block}
footer{height:108px;gap:34px;justify-content:flex-start}
b{flex:none;color:#85e2cf}div{background:#53d4bc;height:6px}
</style>
<header><span>BD COPILOT　 /　 PORTFOLIO REVIEW</span>SYNTHETIC　 ·　 OFFLINE　 ·　 <strong></strong></header>
<img width="1440" height="810" alt="">
<footer><b></b><p></p></footer><div></div>`);

const encoder = spawn(cache + "/" + binary + "/ffmpeg-linux", [
  "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-r", "2",
  "-c:v", "mjpeg", "-i", "pipe:0", "-c:v", "libvpx-vp9", "-pix_fmt", "yuv420p",
  "-threads", "4", "-speed", "5", "-b:v", "0", "-crf", "22", out + "/day7.webm",
], { stdio: ["pipe", "ignore", "inherit"] });
const exit = once(encoder, "close");
try {
  for (const [index, chapter] of chapters.entries()) {
    const image = await readFile(out + "/" + index + ".png", "base64");
    await page.evaluate(async ({ image, index, chapter }) => {
      const img = document.querySelector("img");
      img.src = "data:image/png;base64," + image;
      await img.decode();
      document.querySelector("strong").textContent = String(index+1).padStart(2, "0") + " / 15";
      document.querySelector("b").textContent = chapter.title;
      document.querySelector("p").textContent = chapter.caption;
      document.querySelector("div").style.width = (100 * (index+1) / 15) + "%";
    }, { image, index, chapter });
    const frame = await page.screenshot({ type: "jpeg", quality: 96 });
    for (let n = 0; n < 12; n++)
      if (!encoder.stdin.write(frame)) await once(encoder.stdin, "drain");
  }
  encoder.stdin.end();
  assert.equal((await exit)[0], 0);
  const video = await readFile(out + "/day7.webm", "base64");
  const duration = await page.evaluate(async data => {
    const clip = document.createElement("video");
    clip.src = "data:video/webm;base64," + data;
    await new Promise((resolve, reject) => {
      clip.onloadeddata = resolve;
      clip.onerror = reject;
    });
    return clip.duration;
  }, video);
  assert.equal(duration, 90);
  console.log("Verified WebM duration", duration);
} finally {
  encoder.stdin.destroy();
  await browser.close();
}
