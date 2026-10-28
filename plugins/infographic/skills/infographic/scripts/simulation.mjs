#!/usr/bin/env node
// Verify and export frame-by-frame simulations built from templates/simulation.html.
//
//   node simulation.mjs verify <page.html> [--rules rules.mjs] [--out dir] [--allow-placeholders] [--chrome path]
//       Checks the #simulation-data model (complete state in every frame, evidence labels, optional
//       author rules), then drives headless Chrome: every frame in both themes, controls, keyboard,
//       autoplay, links to a frame, theme toggle, print output, overflow at 600 and 420 pixels, and
//       JavaScript errors. Saves screenshots to --out (default: <page>-verification/ beside the page).
//
//   node simulation.mjs export <page.html> <outdir> [--theme light|dark] [--width 1200] [--gif] [--seconds 3] [--chrome path]
//       Saves one 2x PNG of the simulation per frame, all the same size, plus frames.md with alt text.
//       --gif also builds an animated GIF with FFmpeg when it is installed.
//
// Needs only Node.js 22+ (built-in WebSocket) and a local Chrome or Chromium. Uses a temporary browser
// profile and stops only the browser it started.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdir, mkdtemp, readFile, rm, stat, symlink, writeFile } from "node:fs/promises";
import { homedir, tmpdir } from "node:os";
import { basename, dirname, extname, join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { pathToFileURL } from "node:url";

const EVIDENCE = ["observed", "source-confirmed", "inference", "proposed", "open"];
const THEMES = ["light", "dark"];
const SLUG = /^[a-z0-9][a-z0-9-]*$/;
const REDUCED_MOTION = [{ name: "prefers-reduced-motion", value: "reduce" }];
const delay = (ms) => new Promise((done) => setTimeout(done, ms));

const { positionals, values: options } = parseArgs({
  allowPositionals: true,
  options: {
    rules: { type: "string" },
    out: { type: "string" },
    "allow-placeholders": { type: "boolean", default: false },
    chrome: { type: "string" },
    theme: { type: "string" },
    width: { type: "string", default: "1200" },
    gif: { type: "boolean", default: false },
    seconds: { type: "string", default: "3" },
  },
});
const [command, pageArg, outArg] = positionals;
if (!["verify", "export"].includes(command) || !pageArg || (command === "export" && !outArg)) {
  console.error("usage: simulation.mjs verify <page.html> [--rules rules.mjs] [--out dir] [--allow-placeholders]\n" +
    "       simulation.mjs export <page.html> <outdir> [--theme light|dark] [--width 1200] [--gif] [--seconds 3]");
  process.exit(2);
}
const page = resolve(pageArg);
const html = await readFile(page, "utf8");
const pageUrl = pathToFileURL(page).href;

// ---- Model checks (no browser) ----

function readModel() {
  const match = html.match(/<script\b([^>]*)\bid="simulation-data"([^>]*)>([\s\S]*?)<\/script>/);
  if (!match) throw new Error('no <script type="application/json" id="simulation-data"> block');
  const attributes = match[1] + match[2];
  try {
    return { data: JSON.parse(match[3]), example: /\bdata-example\b/.test(attributes) };
  } catch (error) {
    throw new Error(`#simulation-data is not valid JSON: ${error.message}`);
  }
}

function checkModel(data) {
  const problems = [];
  const need = (condition, message) => { if (!condition) problems.push(message); };
  const nonEmpty = (value) => typeof value === "string" && value.trim().length > 0;
  need(nonEmpty(data.question), "question: write the question the simulation answers");
  const versions = Array.isArray(data.versions) ? data.versions : [];
  const fields = Array.isArray(data.fields) ? data.fields : [];
  const frames = Array.isArray(data.frames) ? data.frames : [];
  need(versions.length >= 1, "versions: at least one");
  need(fields.length >= 1, "fields: at least one");
  need(frames.length >= 2, "frames: at least two");
  for (const [kind, list] of [["version", versions], ["field", fields], ["frame", frames]]) {
    const ids = list.map((item) => item?.id);
    for (const id of ids) need(typeof id === "string" && SLUG.test(id), `${kind} id ${JSON.stringify(id)}: use lowercase letters, digits, and hyphens`);
    need(new Set(ids).size === ids.length, `${kind} ids must be unique`);
  }
  for (const version of versions) need(nonEmpty(version.title), `version ${version.id}: title`);
  for (const field of fields) need(nonEmpty(field.label), `field ${field.id}: label`);
  const valueOk = (value) => {
    if (typeof value === "string") return true;
    if (!value || typeof value !== "object") return false;
    if (value.tone !== undefined && !["bad", "good", "focus"].includes(value.tone)) return false;
    if (Array.isArray(value.items)) return value.current === undefined || Number.isInteger(value.current);
    return typeof value.text === "string";
  };
  frames.forEach((frame, index) => {
    const where = `frame ${index + 1} (${frame?.id})`;
    for (const key of ["step", "action", "title", "description"]) need(nonEmpty(frame?.[key]), `${where}: ${key}`);
    need(EVIDENCE.includes(frame?.evidence), `${where}: evidence must be one of ${EVIDENCE.join(", ")}`);
    for (const version of versions) {
      const state = frame?.states?.[version.id];
      if (!state) { problems.push(`${where}: no state for version ${version.id}`); continue; }
      need(nonEmpty(state.reason), `${where}, ${version.id}: reason`);
      for (const field of fields) {
        need(field.id in state, `${where}, ${version.id}: missing ${field.id}; list every field in every frame`);
        if (field.id in state) need(valueOk(state[field.id]), `${where}, ${version.id}, ${field.id}: value must be text, {text, tone, note}, or {items, current}`);
      }
      for (const key of Object.keys(state)) need(key === "reason" || fields.some((f) => f.id === key), `${where}, ${version.id}: unknown field ${key}`);
    }
    for (const id of Object.keys(frame?.states ?? {})) need(versions.some((v) => v.id === id), `${where}: unknown version ${id}`);
  });
  return problems;
}

async function checkRules(data, rulesPath) {
  const rules = (await import(pathToFileURL(resolve(rulesPath)).href)).default;
  if (!Array.isArray(rules)) return [`${rulesPath}: export default an array of { name, test }`];
  const problems = [];
  for (const rule of rules) {
    data.frames.forEach((frame, index) => {
      for (const version of data.versions) {
        const result = rule.test({
          data, frame, index, version, states: frame.states,
          state: frame.states[version.id], previous: data.frames[index - 1]?.states[version.id],
        });
        if (result !== true) problems.push(`rule "${rule.name}" fails at frame ${index + 1} (${frame.id}), ${version.id}: ${result || "returned false"}`);
      }
    });
  }
  return problems;
}

// ---- Browser (raw Chrome DevTools Protocol) ----

function findChrome() {
  const candidates = [
    options.chrome, process.env.CHROME,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
  ].filter(Boolean);
  const found = candidates.find((path) => existsSync(path));
  if (!found) throw new Error("no Chrome or Chromium found; pass --chrome <path> or set CHROME");
  return found;
}

async function withBrowser(work) {
  const profile = await mkdtemp(join(tmpdir(), "infographic-simulation-"));
  const browser = spawn(findChrome(), [
    "--headless", "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
    "--disable-component-update", "--disable-sync", "--disable-extensions", "--hide-scrollbars",
    "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank",
  ], { stdio: ["ignore", "ignore", "pipe"] });
  let log = "";
  browser.stderr.on("data", (chunk) => { log = (log + chunk).slice(-4000); });
  const pending = new Map();
  const errors = [];
  let socket, sequence = 0;
  const watchdog = setTimeout(() => {
    console.error("Stopped: the browser session exceeded 5 minutes.");
    browser.kill("SIGTERM");
    process.exit(1);
  }, 300_000);
  try {
    let port;
    for (let attempt = 0; attempt < 150 && !port; attempt++) {
      try { port = (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0]; }
      catch (error) { if (error.code !== "ENOENT") throw error; }
      if (browser.exitCode !== null) throw new Error(`Chrome exited early: ${log}`);
      if (!port) await delay(100);
    }
    if (!port) throw new Error(`Chrome's debugging endpoint did not start: ${log}`);
    const target = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json();
    socket = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((open, fail) => { socket.addEventListener("open", open, { once: true }); socket.addEventListener("error", fail, { once: true }); });
    socket.addEventListener("message", (event) => {
      const message = JSON.parse(event.data);
      if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails.exception?.description ?? message.params.exceptionDetails.text);
      if (message.method === "Runtime.consoleAPICalled" && message.params.type === "error") errors.push(message.params.args.map((a) => a.value ?? a.description).join(" "));
      if (message.method === "Log.entryAdded" && message.params.entry.level === "error") errors.push(message.params.entry.text);
      const request = message.id && pending.get(message.id);
      if (!request) return;
      pending.delete(message.id);
      clearTimeout(request.timer);
      if (message.error) request.fail(new Error(`${request.method}: ${message.error.message}`)); else request.done(message.result);
    });
    const cdp = (method, params = {}) => new Promise((done, fail) => {
      const id = ++sequence;
      const timer = setTimeout(() => { pending.delete(id); fail(new Error(`timed out: ${method}`)); }, 15_000);
      pending.set(id, { done, fail, timer, method });
      socket.send(JSON.stringify({ id, method, params }));
    });
    const evaluate = async (expression) => {
      const result = await cdp("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
      if (result.exceptionDetails) throw new Error(`page script failed: ${result.exceptionDetails.exception?.description ?? result.exceptionDetails.text}`);
      return result.result.value;
    };
    const settle = () => evaluate("document.fonts.ready.then(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))");
    let viewport = { width: 1280, height: 1000, deviceScaleFactor: 1, mobile: false };
    async function open({ theme, width = 1280, scale = 1, hash = "" }) {
      viewport = { width, height: 1000, deviceScaleFactor: scale, mobile: false };
      await cdp("Emulation.setDeviceMetricsOverride", viewport);
      // Reduced motion turns off transitions, so a capture never lands mid-fade.
      await cdp("Emulation.setEmulatedMedia", { media: "", features: REDUCED_MOTION });
      // A fragment-only change does not reload the page, so the theme would not be re-read. Leave the page first.
      await cdp("Page.navigate", { url: "about:blank" });
      await cdp("Page.navigate", { url: `${pageUrl}#theme=${theme}${hash}` });
      for (let attempt = 0; ; attempt++) {
        if (await evaluate("document.readyState === 'complete' && document.getElementById('simulator')?.dataset.ready === 'true'")) break;
        if (attempt > 100) throw new Error("the simulation did not finish rendering (is #simulator[data-ready] set?)");
        await delay(50);
      }
      await settle();
      assert.equal(await evaluate("document.documentElement.dataset.theme"), theme, "theme from #theme= fragment");
      assert.equal(await evaluate("innerWidth"), width, "effective viewport width");
    }
    async function capture(path, selector) {
      let clip;
      if (selector) {
        clip = await evaluate(`(() => { const r = document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect(); return { x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height, scale: 1 }; })()`);
      } else {
        // Chrome paints only the emulated viewport height, so grow the viewport to the page before capturing.
        const { cssContentSize } = await cdp("Page.getLayoutMetrics");
        await cdp("Emulation.setDeviceMetricsOverride", { ...viewport, height: Math.ceil(cssContentSize.height) });
        await settle();
        clip = { x: 0, y: 0, width: viewport.width, height: Math.ceil(cssContentSize.height), scale: 1 };
      }
      const { data } = await cdp("Page.captureScreenshot", { format: "png", clip, captureBeyondViewport: true });
      if (!selector) { await cdp("Emulation.setDeviceMetricsOverride", viewport); await settle(); }
      await writeFile(path, Buffer.from(data, "base64"));
    }
    await cdp("Page.enable");
    await cdp("Runtime.enable");
    await cdp("Log.enable");
    return await work({ cdp, evaluate, settle, open, capture, errors });
  } finally {
    clearTimeout(watchdog);
    for (const request of pending.values()) clearTimeout(request.timer);
    socket?.close();
    if (browser.exitCode === null) {
      browser.kill("SIGTERM");
      await Promise.race([new Promise((r) => browser.once("exit", r)), delay(3000)]);
      if (browser.exitCode === null) { browser.kill("SIGKILL"); await new Promise((r) => browser.once("exit", r)); }
    }
    await rm(profile, { recursive: true, force: true });
  }
}

const valueText = (value) => (typeof value === "string" ? value : value.text ?? "");
const content = (value) => {
  const v = typeof value === "string" ? { text: value } : value;
  return JSON.stringify([v.text, v.items, v.current, v.note]);
};

async function verify() {
  const { data, example } = readModel();
  const problems = checkModel(data);
  if (!options["allow-placeholders"]) {
    const placeholders = [...new Set(html.match(/\{\{[A-Z0-9_]+\}\}/g) ?? [])];
    if (placeholders.length) problems.push(`placeholders remain: ${placeholders.join(", ")}`);
    if (example) problems.push("#simulation-data still has data-example: replace the template's example, then remove the attribute");
  }
  if (!/data-disclosure[^>]*>[^<]*\S/.test(html)) problems.push("no [data-disclosure] text saying this is an illustrated simulation, not a recording");
  if (options.rules && !problems.length) problems.push(...(await checkRules(data, options.rules)));
  if (problems.length) {
    for (const problem of problems) console.error(`✗ ${problem}`);
    console.error(`${problems.length} model problems; fix them before checking the page in a browser.`);
    process.exit(1);
  }
  const ruleCount = options.rules ? (await import(pathToFileURL(resolve(options.rules)).href)).default.length : 0;
  console.log(`✓ model: ${data.frames.length} frames × ${data.versions.length} versions × ${data.fields.length} fields complete${ruleCount ? `; ${ruleCount} rules hold in every frame` : ""}`);

  const out = resolve(options.out ?? join(dirname(page), `${basename(page, extname(page))}-verification`));
  await mkdir(out, { recursive: true });
  const n = data.frames.length;
  const showcase = Math.floor((n - 1) / 2);

  await withBrowser(async ({ evaluate, settle, open, capture, cdp, errors }) => {
    const click = async (selector) => { await evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`); await settle(); };
    const currentFrame = () => evaluate("Number(document.getElementById('progress').value)");
    const domState = () => evaluate(`(() => {
      const read = (field) => field.querySelector('ol')
        ? { items: [...field.querySelectorAll('[data-item]')].map((n) => n.textContent), current: [...field.querySelectorAll('li')].findIndex((li) => li.getAttribute('aria-current') === 'true') }
        : { text: field.querySelector('[data-text]')?.textContent ?? '' };
      const versions = {};
      for (const panel of document.querySelectorAll('[data-version]')) {
        const state = { reason: panel.querySelector('[data-reason]').textContent };
        for (const field of panel.querySelectorAll('[data-field]')) state[field.dataset.field] = { ...read(field), tone: field.dataset.tone ?? null, note: field.querySelector('.note')?.textContent ?? null, changed: field.closest('[data-row]').dataset.changed === 'true' };
        versions[panel.dataset.version] = state;
      }
      return {
        title: document.getElementById('frame-title').textContent,
        count: document.getElementById('frame-count').textContent,
        currentSteps: document.querySelectorAll('[data-frame][aria-current="step"]').length,
        previousDisabled: document.getElementById('previous').disabled,
        nextDisabled: document.getElementById('next').disabled,
        versions,
      };
    })()`);

    for (const theme of THEMES) {
      await open({ theme });
      for (let i = 0; i < n; i++) {
        await click(`[data-frame="${i}"]`);
        const frame = data.frames[i], seen = await domState(), where = `${theme}, frame ${i + 1} (${frame.id})`;
        assert.equal(seen.title, frame.title, `${where}: title`);
        assert.equal(seen.count, `Frame ${i + 1} of ${n}`, `${where}: frame counter`);
        assert.equal(seen.currentSteps, 1, `${where}: exactly one step marked current`);
        assert.equal(seen.previousDisabled, i === 0, `${where}: Back disabled only on the first frame`);
        assert.equal(seen.nextDisabled, i === n - 1, `${where}: Next disabled only on the last frame`);
        for (const version of data.versions) {
          const expected = frame.states[version.id], actual = seen.versions[version.id];
          assert.equal(actual.reason, expected.reason, `${where}, ${version.id}: reason`);
          for (const field of data.fields) {
            const want = expected[field.id], got = actual[field.id], label = `${where}, ${version.id}, ${field.id}`;
            if (typeof want === "object" && Array.isArray(want.items)) {
              assert.deepEqual(got.items, want.items, `${label}: list items`);
              assert.equal(got.current, want.current ?? -1, `${label}: current list item`);
            } else {
              assert.equal(got.text, valueText(want), `${label}: text`);
            }
            assert.equal(got.tone, (typeof want === "object" && want.tone) || null, `${label}: tone`);
            assert.equal(got.note, (typeof want === "object" && want.note) || null, `${label}: note`);
            const before = data.frames[i - 1]?.states[version.id][field.id];
            assert.equal(got.changed, before !== undefined && content(before) !== content(want), `${label}: Changed marker`);
          }
        }
      }
      await click(`[data-frame="${showcase}"]`);
      await capture(join(out, `${theme}-1280.png`));
      await capture(join(out, `${theme}-simulation.png`), "#simulator");
    }
    console.log(`✓ every frame renders its model in light and dark themes`);

    await open({ theme: "dark" });
    await click("#next");
    assert.equal(await currentFrame(), 1, "Next");
    await click("#previous");
    assert.equal(await currentFrame(), 0, "Back");
    await evaluate(`(() => { const s = document.getElementById('progress'); s.value = '${n - 1}'; s.dispatchEvent(new Event('input', { bubbles: true })); })()`);
    await settle();
    assert.equal(await currentFrame(), n - 1, "slider");
    await click("#restart");
    assert.equal(await currentFrame(), 0, "Restart");
    const key = (k) => evaluate(`document.getElementById('simulator').dispatchEvent(new KeyboardEvent('keydown', { key: ${JSON.stringify(k)}, bubbles: true }))`);
    await key("ArrowRight"); assert.equal(await currentFrame(), 1, "Right arrow");
    await key("ArrowLeft"); assert.equal(await currentFrame(), 0, "Left arrow");
    await key("End"); assert.equal(await currentFrame(), n - 1, "End");
    await key("Home"); assert.equal(await currentFrame(), 0, "Home");
    await evaluate("document.getElementById('simulator').dataset.interval = '150'");
    await click("#play");
    assert.equal(await evaluate("document.getElementById('play').getAttribute('aria-pressed')"), "true", "Play starts");
    await delay(150 * n + 600);
    assert.equal(await currentFrame(), n - 1, "Play reaches the last frame");
    assert.equal(await evaluate("document.getElementById('play').getAttribute('aria-pressed')"), "false", "Play stops at the end");
    await click("#play");
    assert.equal(await currentFrame(), 0, "Play from the end restarts");
    await click("#play");
    assert.equal(await evaluate("document.getElementById('play').getAttribute('aria-pressed')"), "false", "Pause");
    await key(" ");
    assert.equal(await evaluate("document.getElementById('play').getAttribute('aria-pressed')"), "true", "Space plays");
    await key(" ");
    await delay(400);
    assert.equal(await evaluate("document.getElementById('play').getAttribute('aria-pressed')"), "false", "Space pauses");
    await click("#theme-toggle");
    assert.equal(await evaluate("document.documentElement.dataset.theme"), "light", "theme toggle");
    await click("#theme-toggle");
    assert.equal(await evaluate("document.documentElement.dataset.theme"), "dark", "theme toggle back");
    await open({ theme: "dark", hash: `&frame=${n}` });
    assert.equal(await currentFrame(), n - 1, "#frame= link opens that frame");
    console.log("✓ Back, Next, Restart, slider, keyboard, Play and Pause, theme toggle, and #frame= links work");

    assert.equal(await evaluate("document.querySelectorAll('[data-transcript-frame]').length"), n, "text version lists every frame");
    await cdp("Emulation.setEmulatedMedia", { media: "print", features: REDUCED_MOTION });
    await settle();
    const print = await evaluate(`({
      simulatorHidden: getComputedStyle(document.getElementById('simulator')).display === 'none',
      transcriptVisible: document.getElementById('transcript-frames').getBoundingClientRect().height > 0,
    })`);
    await cdp("Emulation.setEmulatedMedia", { media: "", features: REDUCED_MOTION });
    assert.deepEqual(print, { simulatorHidden: true, transcriptVisible: true }, "print shows every frame as text instead of the controls");
    console.log("✓ the text version lists every frame, and printing shows it instead of the controls");

    for (const theme of THEMES) {
      for (const width of [600, 420]) {
        await open({ theme, width });
        for (let i = 0; i < n; i++) {
          await click(`[data-frame="${i}"]`);
          const overflow = await evaluate(`({
            page: document.documentElement.scrollWidth > innerWidth,
            elements: [...document.querySelectorAll('h1, h2, h3, p, button, .value, .label, li, .chip')]
              .filter((e) => e.offsetParent && e.scrollWidth > e.clientWidth + 2)
              .map((e) => e.id || e.dataset.field || e.className || e.tagName.toLowerCase()),
          })`);
          assert.equal(overflow.page, false, `${theme} at ${width}px, frame ${i + 1}: page scrolls sideways`);
          assert.deepEqual(overflow.elements, [], `${theme} at ${width}px, frame ${i + 1}: text overflows its box`);
        }
        await click(`[data-frame="${showcase}"]`);
        await capture(join(out, `${theme}-${width}.png`));
      }
    }
    console.log("✓ no sideways scrolling or overflowing text at 600 and 420 pixels in either theme");
    assert.deepEqual(errors, [], "JavaScript errors");
    console.log("✓ no JavaScript errors");
  });
  console.log(`Screenshots (frame ${showcase + 1}): ${out}\nInspect them; a passing check does not prove the page is clear.`);
}

// ---- Export ----

async function preferredTheme() {
  try {
    const { theme } = JSON.parse(await readFile(join(homedir(), ".config/infographic/preferences.json"), "utf8"));
    return THEMES.includes(theme) ? theme : "light";
  } catch { return "light"; }
}

const hasCommand = (name) => { try { execFileSync("which", [name], { stdio: "ignore" }); return true; } catch { return false; } };

async function exportFrames() {
  const { data } = readModel();
  const problems = checkModel(data);
  if (problems.length) { for (const p of problems) console.error(`✗ ${p}`); process.exit(1); }
  const theme = options.theme ?? (await preferredTheme());
  if (!THEMES.includes(theme)) throw new Error("--theme must be light or dark");
  const width = Number(options.width), seconds = Number(options.seconds);
  if (options.gif && !hasCommand("ffmpeg")) throw new Error("--gif needs ffmpeg on PATH; export PNG frames without --gif instead");
  const out = resolve(outArg);
  await mkdir(out, { recursive: true });
  const n = data.frames.length, files = [];
  await withBrowser(async ({ evaluate, settle, open, capture, errors }) => {
    await open({ theme, width, scale: 2 });
    await evaluate("document.documentElement.classList.add('exporting')");
    // Give every frame the tallest frame's height, so the images line up and the GIF does not jump.
    let tallest = 0;
    for (let i = 0; i < n; i++) {
      await evaluate(`document.querySelector('[data-frame="${i}"]').click()`);
      await settle();
      tallest = Math.max(tallest, await evaluate("document.getElementById('simulator').getBoundingClientRect().height"));
    }
    await evaluate(`document.getElementById('simulator').style.minHeight = '${Math.ceil(tallest)}px'`);
    for (let i = 0; i < n; i++) {
      await evaluate(`document.querySelector('[data-frame="${i}"]').click()`);
      await settle();
      const name = `${String(i + 1).padStart(2, "0")}-${data.frames[i].id}.png`;
      await capture(join(out, name), "#simulator");
      files.push(name);
    }
    assert.deepEqual(errors, [], "JavaScript errors");
  });
  const alt = (frame, i) => {
    const reasons = data.versions.map((v) => `${v.title}: ${frame.states[v.id].reason}`).join(" ");
    return `Frame ${i + 1} of ${n}, ${frame.action}. ${frame.title}. ${frame.description} ${reasons}`.replace(/[\[\]]/g, "");
  };
  const lines = [`<!-- Exported from ${basename(page)} (${theme} theme). Illustrated simulation, not a recording. -->`, ""];
  data.frames.forEach((frame, i) => lines.push(`**${i + 1}. ${frame.action}: ${frame.title}**`, "", `![${alt(frame, i)}](./${files[i]})`, ""));
  if (options.gif) {
    const gif = `${basename(page, extname(page))}-${theme}.gif`;
    const sequence = await mkdtemp(join(tmpdir(), "infographic-gif-"));
    try {
      // Hold the last frame twice as long, so the result is readable before the loop restarts.
      const order = [...files, files[n - 1]];
      for (const [i, file] of order.entries()) await symlink(join(out, file), join(sequence, `${String(i).padStart(3, "0")}.png`));
      execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-framerate", `1/${seconds}`, "-i", join(sequence, "%03d.png"),
        "-vf", `scale=${width}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=sierra2_4a`,
        "-loop", "0", join(out, gif)], { stdio: "inherit" });
    } finally { await rm(sequence, { recursive: true, force: true }); }
    const size = (await stat(join(out, gif))).size;
    lines.splice(2, 0, `![Animated version: ${data.question} Each frame shows for ${seconds} seconds; the frames below can be read at your own pace.](./${gif})`, "");
    console.log(`GIF: ${join(out, gif)} (${(size / 1048576).toFixed(1)} MB). Check the destination's current upload size limit.`);
  }
  await writeFile(join(out, "frames.md"), lines.join("\n"));
  console.log(`${n} frames (${theme}, ${width}px at 2x): ${out}\nMarkdown with alt text: ${join(out, "frames.md")}\nInspect the images before sharing.`);
}

try {
  if (command === "verify") await verify(); else await exportFrames();
} catch (error) {
  console.error(`✗ ${error.message}`);
  process.exitCode = 1;
}
