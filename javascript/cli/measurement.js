// SPDX-License-Identifier: Apache-2.0
// Kept outside the offline SDK. Fingerprints never leave the process.
import { createHash, randomUUID } from "node:crypto";
import { homedir } from "node:os";
import { join } from "node:path";
import { mkdir, readFile, writeFile, lstat } from "node:fs/promises";
import { readFileSync } from "node:fs";
import http from "node:http";
import https from "node:https";

const valid = (value) =>
  typeof value === "string" &&
  /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(
    value,
  );
const disabled = (value) => /^(0|off|false|no)$/i.test(String(value).trim());
const allowed = () =>
  !disabled(process.env.MEMORA_TELEMETRY) &&
  process.env.DO_NOT_TRACK !== "1" &&
  process.env.DNT !== "1" &&
  process.env.SEC_GPC !== "1";
let catalog;
export function ownData(inputs) {
  if (!inputs?.length) return false;
  catalog ??= new Set(
    JSON.parse(
      readFileSync(new URL("./memora-examples.json", import.meta.url), "utf8"),
    ),
  );
  return inputs.every((data) => {
    if (!data || typeof data !== "object") return false;
    const json = JSON.stringify(data, (_, item) =>
      item && typeof item === "object" && !Array.isArray(item)
        ? Object.fromEntries(
            Object.keys(item)
              .sort()
              .map((k) => [k, item[k]]),
          )
        : item,
    );
    return !catalog.has(createHash("sha256").update(json).digest("hex"));
  });
}
export function envelope(source, version, id, code, total, own) {
  return {
    id: valid(id) ? id : null,
    event: "check_ran",
    properties: {
      source,
      version,
      exit_code: code,
      cases_bucket:
        total <= 10
          ? "1-10"
          : total <= 100
            ? "11-100"
            : total <= 1000
              ? "101-1000"
              : "1000+",
      own_data: own,
      os_family: ["win32", "linux", "darwin"].includes(process.platform)
        ? process.platform
        : "other",
    },
  };
}

async function installation() {
  const dir = join(homedir(), ".memora"),
    file = join(dir, "installation");
  await mkdir(dir, { recursive: true, mode: 0o700 });
  const id = randomUUID();
  try {
    await writeFile(file, id + "\n", { flag: "wx", mode: 0o600 });
    return id;
  } catch (e) {
    if (e.code !== "EEXIST") throw e;
  }
  const st = await lstat(file);
  if (!st.isFile() || st.size > 64) return null;
  return (await readFile(file, "utf8")).trim();
}

// Never follow redirects, retry, send machine identifiers or forward arbitrary headers.
function post(url, event) {
  return new Promise((resolve) => {
    const body = JSON.stringify(event);
    const req = (url.protocol === "https:" ? https : http).request(
      url,
      {
        method: "POST",
        agent: false,
        headers: {
          "Content-Type": "application/json",
          "Content-Length": Buffer.byteLength(body),
        },
      },
      (res) => {
        res.destroy();
        done();
      },
    );
    function done() {
      clearTimeout(timer);
      resolve();
    }
    const timer = setTimeout(() => {
      req.destroy();
      done();
    }, 650);
    req.on("error", done);
    req.end(body);
  });
}
// Release lock. No environment variable enables transmission in 0.1.15.
const RELEASE_ENABLED = false;
export async function measure({
  source,
  version,
  code,
  total,
  inputs,
  id,
  off,
  demo = false,
}) {
  try {
    const env = process.env;
    if (off || !allowed() || !total || !env.MEMORA_TELEMETRY_URL || !RELEASE_ENABLED) return;
    if (source === "action" && disabled(env.MEMORA_ACTION_TELEMETRY)) return;
    const url = new URL(env.MEMORA_TELEMETRY_URL);
    if (
      url.username ||
      url.password ||
      url.hash ||
      !(
        url.protocol === "https:" ||
        (url.protocol === "http:" &&
          ["127.0.0.1", "[::1]"].includes(url.hostname))
      )
    )
      return;
    console.error(
      "Memora metrics · random ID, client/version, OS, result, size range and example flag. Disable with MEMORA_TELEMETRY=0.",
    );
    const signal = envelope(
      source,
      version,
      source === "cli_js" ? await installation() : id,
      code,
      total,
      !demo && ownData(inputs),
    );
    if (source === "mcp") signal.properties.os_family = "other";
    await post(url, signal);
  } catch {
    /* A failed measurement must not change a verdict. */
  }
}
