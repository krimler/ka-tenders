import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import assert from "node:assert/strict";

const source = readFileSync("site/app.js", "utf8").replace(/init\(\);\s*$/, "");
const {assessEntry, compareEntry} = runInNewContext(source + "\n({assessEntry,compareEntry})");
function sample(emd, term, count=1, date="2027-01-02") {
  const row = {emd_inr:emd, eligibility:[term], criteria_at:"2026-12-25",
               checklist_count:count, bid_submission_end_date:date};
  return {...row, screening:assessEntry(row)};
}
const missing = sample(null, "Identity proof");
const complex = sample(500, "Prior experience, ISO 27001 and turnover");
const simple = sample(1000, "Identity proof");
const free = sample(0, "PAN");
assert.equal(sample(0, "", 0).screening.known, false);
assert.equal(complex.screening.flags.length, 3);
assert.deepEqual([missing,complex,simple,free].sort(compareEntry), [free,simple,complex,missing]);
assert.ok(compareEntry(sample(0,"PAN",1,"2027-01-01"),free)<0);
assert.equal(sample(0, "As Per Tender Notification").screening.known, false);
