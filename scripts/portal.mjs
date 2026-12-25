// Run from the repository root with PORTAL_PASSWORD in the environment.
import {readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync} from "node:fs";
import {dirname} from "node:path";
import {unlock, unlockKey} from "../gate/lock.mjs";

const password = process.env.PORTAL_PASSWORD;
const bundle = "gate/portal.bin";
const read = path => readFileSync("site/" + path, "utf8");
const action = process.argv[2];
if (!password || password.length < 20) throw Error("Set a strong PORTAL_PASSWORD (20+ characters)");
if (action === "seal") {
  const paths = ["data/tenders.json"];
  if (existsSync("site/data/docs")) {
    for (const name of readdirSync("site/data/docs")) {
      if (/^[\w.-]+\.json$/.test(name)) paths.push("data/docs/" + name);
    }
  }
  const files = Object.fromEntries(paths.map(path => [path, JSON.parse(read(path))]));
  const html = read("index.html")
    .replace('<link rel="stylesheet" href="styles.css" />', () => "<style>" + read("styles.css") + "</style>")
    .replace('<script src="app.js"></script>', () => "<script>" + read("app.js") + "</script>");
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await unlockKey(password, salt);
  const plaintext = new TextEncoder().encode(JSON.stringify({files, html}));
  const ciphertext = await crypto.subtle.encrypt({name: "AES-GCM", iv}, key, plaintext);
  const bytes = Buffer.concat([salt, iv, new Uint8Array(ciphertext)]);
  await unlock(bytes, password);
  writeFileSync(bundle, bytes);
} else if (action === "restore") {
  const {files} = await unlock(readFileSync(bundle), password);
  for (const [path, data] of Object.entries(files)) {
    if (!/^data\/(tenders|docs\/[\w.-]+)\.json$/.test(path)) throw Error("Invalid index path");
    mkdirSync(dirname("site/" + path), {recursive: true});
    writeFileSync("site/" + path, JSON.stringify(data, null, 2) + "\n");
  }
} else {
  throw Error("Expected seal or restore");
}
