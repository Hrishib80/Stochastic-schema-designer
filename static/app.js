

(() => {
"use strict";

const $attrs       = document.getElementById("input-attributes");
const $scale       = document.getElementById("input-scale");
const $pfdTbody    = document.getElementById("pfd-tbody");
const $btnAdd      = document.getElementById("btn-add-pfd");
const $btnExample  = document.getElementById("btn-example");
const $btnBcnf     = document.getElementById("btn-bcnf");
const $btn3nf      = document.getElementById("btn-3nf");
const $btnBoth     = document.getElementById("btn-both");
const $loading     = document.getElementById("loading");
const $errorMsg    = document.getElementById("error-msg");
const $statAttrs   = document.getElementById("stat-attrs");
const $statScale   = document.getElementById("stat-scale");
const $statPfds    = document.getElementById("stat-pfds");
const $statKeys    = document.getElementById("stat-keys");
const $pageTitle   = document.getElementById("page-title");

// Results
const $noResults      = document.getElementById("no-results");
const $resultsContent = document.getElementById("results-content");
const $keysContent    = document.getElementById("candidate-keys-content");
const $tabs           = document.getElementById("result-tabs");
const $tabBcnf        = document.getElementById("tab-bcnf");
const $tab3nf         = document.getElementById("tab-3nf");

// Steps
const $noSteps         = document.getElementById("no-steps");
const $stepsContent    = document.getElementById("steps-content");
const $stepsBcnfSec    = document.getElementById("steps-bcnf-section");
const $steps3nfSec     = document.getElementById("steps-3nf-section");
const $stepsBcnfList   = document.getElementById("steps-bcnf-list");
const $steps3nfList    = document.getElementById("steps-3nf-list");


const $helpModal  = document.getElementById("help-modal");
const $btnHelp    = document.getElementById("btn-help");
const $modalClose = document.getElementById("modal-close");


let lastResults = null;


const SUB = "₀₁₂₃₄₅₆₇₈₉";
function subscript(n) {
    return String(n).split("").map(d => SUB[+d]).join("");
}

const navItems = document.querySelectorAll(".nav-item[data-page]");
const pages = document.querySelectorAll(".page");
const pageTitles = { input: "Configuration", results: "Decomposition Results", steps: "Decomposition Steps" };

function switchPage(pageId) {
    navItems.forEach(n => n.classList.toggle("active", n.dataset.page === pageId));
    pages.forEach(p => {
        p.classList.toggle("active", p.id === `page-${pageId}`);
    });
    $pageTitle.textContent = pageTitles[pageId] || pageId;
}

navItems.forEach(n => {
    n.addEventListener("click", e => {
        e.preventDefault();
        switchPage(n.dataset.page);
    });
});


$btnHelp.addEventListener("click", () => $helpModal.classList.remove("hidden"));
$modalClose.addEventListener("click", () => $helpModal.classList.add("hidden"));
$helpModal.addEventListener("click", e => {
    if (e.target === $helpModal) $helpModal.classList.add("hidden");
});


function getScale() {
    return $scale.value.split(",").map(s => s.trim()).filter(Boolean).map(Number).filter(n => !isNaN(n));
}

function buildOptions(selected) {
    const scale = getScale();
    let html = "";
    for (const v of scale) {
        const sel = v === selected ? " selected" : "";
        html += `<option value="${v}"${sel}>${v}</option>`;
    }
    return html;
}


function updateStats() {
    const attrs = $attrs.value.split(",").map(s => s.trim()).filter(Boolean);
    const scale = getScale();
    const pfdCount = $pfdTbody.querySelectorAll("tr").length;

    $statAttrs.textContent = attrs.length;
    $statScale.textContent = scale.length;
    $statPfds.textContent = pfdCount;
}

$attrs.addEventListener("input", updateStats);
$scale.addEventListener("input", () => { updateStats(); updateDegreeSelects(); });


function addPfdRow(lhs = "", rhs = "", degree = null) {
    const scale = getScale();
    const deg = degree !== null ? degree : (scale[0] ?? 1);
    const tr = document.createElement("tr");
    tr.innerHTML = `
        <td><input type="text" class="pfd-input pfd-lhs" placeholder="e.g. A, B" value="${lhs}" autocomplete="off" spellcheck="false"></td>
        <td class="pfd-arrow-cell">→</td>
        <td><input type="text" class="pfd-input pfd-rhs" placeholder="e.g. C, D" value="${rhs}" autocomplete="off" spellcheck="false"></td>
        <td><select class="pfd-select pfd-degree">${buildOptions(deg)}</select></td>
        <td>
            <div class="action-icons">
                <button type="button" class="icon-btn pfd-delete" title="Remove PFD">🗑</button>
            </div>
        </td>
    `;
    $pfdTbody.appendChild(tr);
    tr.querySelector(".pfd-delete").addEventListener("click", () => {
        tr.style.opacity = "0";
        tr.style.transform = "translateX(10px)";
        tr.style.transition = "all 0.25s ease";
        setTimeout(() => { tr.remove(); updateStats(); }, 250);
    });
    updateStats();
}

function updateDegreeSelects() {
    const rows = $pfdTbody.querySelectorAll("tr");
    for (const row of rows) {
        const sel = row.querySelector(".pfd-degree");
        const cur = Number(sel.value);
        sel.innerHTML = buildOptions(cur);
    }
}


function loadExample() {
    $attrs.value = "A, B, C, D, E";
    $scale.value = "1, 0.75, 0.5, 0.25";
    $pfdTbody.innerHTML = "";
    addPfdRow("A, B", "C", 1);
    addPfdRow("C", "D", 0.75);
    addPfdRow("D", "E", 0.5);
    addPfdRow("A, B", "E", 0.75);
    updateStats();
}


function parseInput() {
    const attrs = $attrs.value.split(",").map(s => s.trim()).filter(Boolean);
    const scale = getScale();

    if (!attrs.length) throw new Error("Please enter at least one schema attribute.");
    if (!scale.length) throw new Error("Please enter a certainty degree scale.");

    const pfds = [];
    const rows = $pfdTbody.querySelectorAll("tr");
    for (const row of rows) {
        const lhs = row.querySelector(".pfd-lhs").value.split(",").map(s => s.trim()).filter(Boolean);
        const rhs = row.querySelector(".pfd-rhs").value.split(",").map(s => s.trim()).filter(Boolean);
        const degree = Number(row.querySelector(".pfd-degree").value);
        if (!lhs.length || !rhs.length) throw new Error("Each PFD must have both LHS and RHS attributes.");
        pfds.push({ lhs, rhs, degree });
    }
    if (!pfds.length) throw new Error("Please add at least one functional dependency.");

    return { attributes: attrs, scale, pfds };
}


async function decompose(method) {
    $errorMsg.classList.add("hidden");

    let payload;
    try { payload = parseInput(); } catch (e) {
        showError(e.message);
        return;
    }
    payload.method = method;

    $loading.classList.remove("hidden");

    try {
        const res = await fetch("/api/decompose", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        if (!res.ok) {
            const txt = await res.text();
            throw new Error(txt || `Server error (${res.status})`);
        }
        const data = await res.json();
        lastResults = data;
        renderResults(data);
        renderSteps(data);

        // Update candidate keys stat
        if (data.candidate_keys) {
            $statKeys.textContent = data.candidate_keys.length;
        }

        switchPage("results");
    } catch (e) {
        showError(e.message);
    } finally {
        $loading.classList.add("hidden");
    }
}

function showError(msg) {
    $errorMsg.textContent = msg;
    $errorMsg.classList.remove("hidden");
}


function renderResults(data) {
    $noResults.classList.add("hidden");
    $resultsContent.classList.remove("hidden");

    
    $keysContent.innerHTML = "";
    for (const k of data.candidate_keys) {
        const pill = document.createElement("span");
        pill.className = "key-pill";
        pill.textContent = `{ ${k.join(", ")} }`;
        $keysContent.appendChild(pill);
    }

    
    $tabs.innerHTML = "";
    $tabBcnf.innerHTML = "";
    $tab3nf.innerHTML = "";
    $tabBcnf.classList.add("hidden");
    $tab3nf.classList.add("hidden");

    const tabs = [];
    if (data.bcnf)     tabs.push({ id: "bcnf", label: "BCNF", data: data.bcnf, pane: $tabBcnf });
    if (data.three_nf) tabs.push({ id: "3nf",  label: "3NF",  data: data.three_nf, pane: $tab3nf });

    for (const tab of tabs) {
        const btn = document.createElement("button");
        btn.className = "tab-btn";
        btn.textContent = tab.label;
        btn.dataset.tab = tab.id;
        btn.addEventListener("click", () => activateTab(tab.id, tabs));
        $tabs.appendChild(btn);
        buildPane(tab.pane, tab.data);
    }

    if (tabs.length) activateTab(tabs[0].id, tabs);
}

function activateTab(id, tabs) {
    for (const t of tabs) {
        const btn = $tabs.querySelector(`[data-tab="${t.id}"]`);
        if (t.id === id) {
            btn.classList.add("active");
            t.pane.classList.remove("hidden");
        } else {
            btn.classList.remove("active");
            t.pane.classList.add("hidden");
        }
    }
}

function buildPane(pane, data) {
    pane.innerHTML = "";

    // Property badges
    const props = document.createElement("div");
    props.className = "properties";
    props.innerHTML = `
        <span class="badge ${data.is_lossless ? "badge-green" : "badge-red"}">
            ${data.is_lossless ? "✓" : "✗"} Lossless Join
        </span>
        <span class="badge ${data.is_dependency_preserving ? "badge-green" : "badge-red"}">
            ${data.is_dependency_preserving ? "✓" : "✗"} Dependency Preserving
        </span>
    `;
    pane.appendChild(props);

    // Relation cards
    const grid = document.createElement("div");
    grid.className = "relation-grid";
    data.relations.forEach((rel, idx) => {
        const rc = document.createElement("div");
        rc.className = "relation-card";
        rc.style.animationDelay = `${idx * 0.07}s`;

        let pfdsHtml = "";
        if (rel.pfds.length) {
            pfdsHtml = `<ul class="rel-pfds">` +
                rel.pfds.map(p =>
                    `<li>{ ${p.lhs.join(", ")} } → { ${p.rhs.join(", ")} } <span class="deg">[α = ${p.degree}]</span></li>`
                ).join("") +
                `</ul>`;
        } else {
            pfdsHtml = `<p style="font-size:0.83rem;color:var(--text-dim);margin-top:0.15rem">No PFDs</p>`;
        }

        rc.innerHTML = `
            <div class="rel-name">R${subscript(idx + 1)}</div>
            <div class="rel-attrs">( ${rel.attributes.join(", ")} )</div>
            ${pfdsHtml}
        `;
        grid.appendChild(rc);
    });
    pane.appendChild(grid);
}


function renderSteps(data) {
    $noSteps.classList.add("hidden");
    $stepsContent.classList.remove("hidden");

    
    if (data.bcnf && data.bcnf.steps && data.bcnf.steps.length) {
        $stepsBcnfSec.classList.remove("hidden");
        $stepsBcnfList.innerHTML = "";
        data.bcnf.steps.forEach((s, i) => {
            const div = document.createElement("div");
            div.className = "step-item";
            div.innerHTML = `<span class="step-num">${i + 1}.</span> ${esc(s)}`;
            $stepsBcnfList.appendChild(div);
        });
    } else {
        $stepsBcnfSec.classList.add("hidden");
    }

    
    if (data.three_nf && data.three_nf.steps && data.three_nf.steps.length) {
        $steps3nfSec.classList.remove("hidden");
        $steps3nfList.innerHTML = "";
        data.three_nf.steps.forEach((s, i) => {
            const div = document.createElement("div");
            div.className = "step-item";
            div.innerHTML = `<span class="step-num">${i + 1}.</span> ${esc(s)}`;
            $steps3nfList.appendChild(div);
        });
    } else {
        $steps3nfSec.classList.add("hidden");
    }
}

function esc(str) {
    const d = document.createElement("div");
    d.textContent = str;
    return d.innerHTML;
}


$btnAdd.addEventListener("click", () => addPfdRow());
$btnExample.addEventListener("click", loadExample);
$btnBcnf.addEventListener("click", () => decompose("bcnf"));
$btn3nf.addEventListener("click",  () => decompose("3nf"));
$btnBoth.addEventListener("click", () => decompose("both"));

loadExample();

})();
