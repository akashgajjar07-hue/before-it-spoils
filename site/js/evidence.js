import { load, esc, badge, pendingPanel } from "./util.js";

const table = (head, rows) => `<div class="table-wrap"><table><thead><tr>${head.map(h => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;

export async function renderEvidence(view) {
  const e = await load("evidence.json");
  const R = e.registers;
  const gates = e.gates && e.gates.gates ? table(["Gate", "Criterion", "Result"], Object.entries(e.gates.gates).map(([k, v]) => [k, v.criterion, v.passed ? "PASS" : "FAIL"])) : pendingPanel("Dataset gates pending", e.gates?.reason || "Run ./bis inspect-data.");
  view.innerHTML = `<p class="eyebrow">Workspace 06</p><h2 id="h-evidence">Research &amp; Evidence</h2>
  <p class="lede">Every assumption, decision, gate and hash behind this site. AI-generated reviews are not professional validation; no practitioner endorsement is claimed.</p>
  <div class="panel"><h3>Equations (frozen)</h3><pre>Sellable  S_close = S_open + R_pass + REL − SOLD − W − H − A⁻
Hold      Q_close = Q_open + R_fail + H + A⁺ − REL − REJ − WH
Identity  opening(S+Q)@cost + receipts@cost + A⁺@cost = COGS + (W+WH)@cost + REJ@cost + A⁻@cost + closing(S+Q)@cost
Contribution = Revenue − COGS − write-off − REJ@cost − disposal − holding − logistics (± adjustments, DEC-002)
Order-up-to  S = μ·prot + z_α·√(prot·σ² + μ²·Var(L)),  prot per DEC-017
P2a  q = (S − IP + Ŵ)⁺      P2b  q_raw = min(q_P2a, cap) → R-CP (τ = 0.5 pack, cover floor 1 day)
M2-v2  D̂ = max(S, S / Σ_available w(h)) if share ≥ 0.35, else max(S, fallback)</pre></div>
  <div class="panel"><h3>Dataset acceptance gates ${e.gates?.revision ? `<code>${esc(e.gates.revision)}</code>` : ""}</h3>${gates}</div>
  <div class="panel"><h3>Implementation decisions</h3>${table(["ID", "Status", "Proposed", "Accepted", "Title"], e.decisions.map(d => [d.id, d.status, d.proposed, d.accepted || "—", d.title]))}</div>
  <div class="panel"><h3>Hypotheses register</h3>${table(["ID", "Type", "Statement", "Test"], R.hypotheses)}</div>
  <div class="panel"><h3>Assumptions register</h3>${table(["ID", "Assumption", "Value", "Risk", "Validation"], R.assumptions)}</div>
  <div class="panel"><h3>Decision register</h3>${table(["ID", "Decision", "Status"], R.decisions_bis)}</div>
  <div class="panel"><h3>Unresolved issues</h3>${table(["ID", "Issue", "Severity", "Next action"], R.unresolved)}</div>
  <div class="panel"><h3>Sources</h3>${table(["Source", "URL", "Note"], R.sources)}</div>
  <div class="panel"><h3>Hashes</h3><pre>${esc(JSON.stringify(e.frozen_config_sha256, null, 1))}\n${esc(e.evidence_sha256 || "EVIDENCE_SHA256.txt: pending")}</pre>
  ${e.run_manifest ? `<pre>${esc(JSON.stringify({ code: e.run_manifest.code_version, dataset_revision: e.run_manifest.dataset_revision, calibration: e.run_manifest.calibration_params_sha256, executed_at: e.run_manifest.executed_at }, null, 1))}</pre>` : ""}</div>
  <div class="panel"><h3>Deliverables</h3><p>Excel planning workbook, DuckDB SQL queries, Decision Gap findings and the run manifest are produced by <code>./bis export</code> in the repository (not bundled into this public site).</p>
  <p>${badge("info", "Limitations")} Fictional network · assumed parameters · FreshRetailNet is Chinese online grocery with normalised sales · DC not modelled · no food-safety determination.</p></div>`;
}
