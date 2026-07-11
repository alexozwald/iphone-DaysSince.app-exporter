#!/usr/bin/env node
/**
 * Read data.realm with realm@12 and output timestamped CSV + JSON.
 * Usage: node src/export.js <realm-path> [--output-dir <dir>]
 *
 * Writes to stderr: row counts for every schema class
 * Writes to stdout: JSON { csvPath, jsonPath, rows, counters }
 */
const Realm = require("realm");
const fs = require("fs");
const path = require("path");

async function main() {
  const args = process.argv.slice(2);
  const realmPath = args[0];
  const outDirIdx = args.indexOf("--output-dir");
  const outputDir = outDirIdx >= 0 ? args[outDirIdx + 1] : "./out";
  const formatIdx = args.indexOf("--format");
  const format = formatIdx >= 0 ? args[formatIdx + 1] : "all";
  const deviceNameIdx = args.indexOf("--device-name");
  const deviceSlug = deviceNameIdx >= 0 ? args[deviceNameIdx + 1].toLowerCase().replace(/\s+/g, "-") : null;
  const productTypeIdx = args.indexOf("--product-type");
  const productType = productTypeIdx >= 0 ? args[productTypeIdx + 1] : null;
  const deviceSuffix = deviceSlug && productType ? `.${deviceSlug}.${productType}` : "";
  const debugSchema = args.includes("--debug-schema");

  if (!realmPath) {
    process.stderr.write("Usage: node src/export.js <realm-path> [--output-dir <dir>]\n");
    process.exit(1);
  }

  // Synchronous constructor avoids async sync-server init.
  // disableFormatUpgrade prevents blocking on migration.
  const realm = new Realm({ path: realmPath, readOnly: true, disableFormatUpgrade: true });

  // Print row counts for all schema classes (data completeness check)
  for (const schema of realm.schema) {
    const count = realm.objects(schema.name).length;
    process.stderr.write(`  ${schema.name}: ${count} rows\n`);
  }

  if (debugSchema) {
    process.stderr.write("\n--- DEBUG: full schema ---\n");
    process.stderr.write(JSON.stringify(realm.schema, null, 2) + "\n");

    const sample = realm.objects("CounterSince")[0];
    if (sample) {
      process.stderr.write("\n--- DEBUG: sample CounterSince raw keys/values ---\n");
      const schemaDef = realm.schema.find((s) => s.name === "CounterSince");
      const propNames = Object.keys(schemaDef.properties);
      for (const p of propNames) {
        let val;
        try {
          val = sample[p];
          if (val && typeof val === "object" && "length" in val) {
            val = `<list length=${val.length}>` + (val.length ? " first=" + JSON.stringify(val[0]) : "");
          }
        } catch (e) {
          val = `<error: ${e}>`;
        }
        process.stderr.write(`  ${p}: ${JSON.stringify(val)}\n`);
      }
    }
    process.stderr.write("\n--- END DEBUG ---\n\n");
  }

  const countersResults = realm.objects("CounterSince");
  const n = countersResults.length;

  // Build flat row list for CSV — one row per reset, with counter fields
  const rows = [];
  const counterSnapshots = [];
  for (let i = 0; i < n; i++) {
    const c = countersResults[i];
    // App update renamed this property from "resets" to "realmResets".
    const resets = c.realmResets;
    const rLen = resets ? resets.length : 0;
    counterSnapshots.push({
      id: c.id ?? null, name: c.name ?? null, color: c.color ?? null,
      order: c.order ?? null, unit: c.unit ?? null,
      resets: [],
    });
    for (let j = 0; j < rLen; j++) {
      const r = resets[j];
      const date = r.date ? r.date.toISOString().slice(0, 10) : "";
      const note = String(r.note ?? "");
      rows.push({
        counterId:    String(c.id    ?? ""),
        counterName:  String(c.name  ?? ""),
        counterColor: String(c.color ?? ""),
        counterOrder: c.order != null ? c.order : "",
        counterUnit:  String(c.unit  ?? ""),
        resetDate:    date,
        resetNote:    note,
      });
      counterSnapshots[i].resets.push({ date: date || null, note: note || null });
    }
  }

  rows.sort((a, b) => {
    const oa = typeof a.counterOrder === "number" ? a.counterOrder : 999;
    const ob = typeof b.counterOrder === "number" ? b.counterOrder : 999;
    if (oa !== ob) return oa - ob;
    return a.resetDate.localeCompare(b.resetDate);
  });

  realm.close();

  // Build timestamp prefix: YYYYMMDD_HHMMSS
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  const stamp = [
    now.getFullYear(),
    pad(now.getMonth() + 1),
    pad(now.getDate()),
    "_",
    pad(now.getHours()),
    pad(now.getMinutes()),
    pad(now.getSeconds()),
  ].join("");

  fs.mkdirSync(outputDir, { recursive: true });

  let csvPath = null;
  let jsonPath = null;

  if (format === "csv" || format === "all") {
    csvPath = path.join(outputDir, `${stamp}.days-since${deviceSuffix}.csv`);
    const fields = ["counterId", "counterName", "counterColor", "counterOrder", "counterUnit", "resetDate", "resetNote"];
    const csvLines = [
      fields.join(","),
      ...rows.map((r) =>
        fields.map((f) => `"${String(r[f]).replace(/"/g, '""')}"`)
          .join(",")
      ),
    ];
    fs.writeFileSync(csvPath, csvLines.join("\n") + "\n");
  }

  if (format === "json" || format === "all") {
    jsonPath = path.join(outputDir, `${stamp}.days-since${deviceSuffix}.json`);
    fs.writeFileSync(jsonPath, JSON.stringify({ exportedAt: now.toISOString(), counters: counterSnapshots }, null, 2) + "\n");
  }

  process.stdout.write(
    JSON.stringify({ csvPath, jsonPath, rows: rows.length, counters: n }) + "\n"
  );
  process.exit(0);
}

main().catch((e) => {
  process.stderr.write(String(e) + "\n");
  process.exit(1);
});
