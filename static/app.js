const $ = (id) => document.getElementById(id);
const emojiFor = (name) => {
  const n = name.toLowerCase();
  if (n.includes("tomato")) return "🍅"; if (n.includes("milk")) return "🥛";
  if (n.includes("bread")) return "🍞"; if (n.includes("rice")) return "🍚";
  if (n.includes("apple")) return "🍎"; if (n.includes("banana")) return "🍌";
  if (n.includes("potato")) return "🥔"; if (n.includes("onion")) return "🧅";
  if (n.includes("spinach") || n.includes("leaf")) return "🥬";
  if (n.includes("egg")) return "🥚"; if (n.includes("carrot")) return "🥕";
  return "🥗";
};
function toast(message) {
  const el = $("toast"); el.textContent = message; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2600);
}
function openModal(id) { $(id).classList.remove("hidden"); }
function closeModal(id) { $(id).classList.add("hidden"); }
document.querySelectorAll("[data-close]").forEach(b => b.addEventListener("click", () => closeModal(b.dataset.close)));
$("openAdd").addEventListener("click", () => openModal("foodModal"));
$("openWaste").addEventListener("click", () => openModal("wasteModal"));
$("todayLabel").textContent = new Date().toLocaleDateString(undefined,{weekday:"short",month:"short",day:"numeric",year:"numeric"});
$("foodForm").elements.expiry_date.min = new Date().toISOString().slice(0,10);

async function loadAll() {
  const [foodsRes, statsRes, wasteRes, riskRes] = await Promise.all([fetch("/api/foods"),fetch("/api/stats"),fetch("/api/waste"),fetch("/api/predictions")]);
  const foods = await foodsRes.json(), stats = await statsRes.json(), waste = await wasteRes.json(), risks = await riskRes.json();
  $("totalItems").textContent = stats.total; $("expiringItems").textContent = stats.expiring;
  $("wasteEntries").textContent = stats.waste_count; $("wasteQuantity").textContent = `${stats.waste_qty} units recorded`;
  $("inventoryCount").textContent = `${foods.length} item${foods.length===1?"":"s"}`;
  const list = $("foodList");
  if (!foods.length) list.innerHTML = '<div class="empty-state">Your inventory is waiting.<br><span>Add your first food item to get started.</span></div>';
  else list.innerHTML = foods.map(f => {
    let label = f.days_left < 0 ? "Past date" : f.days_left===0 ? "Due today" : `${f.days_left} days left`;
    let cls = f.days_left < 0 ? "past" : f.days_left <= 3 ? "soon" : "";
    return `<div class="food-row"><div class="food-emoji">${emojiFor(f.name)}</div><div><div class="food-name">${escapeHtml(f.name)}</div><div class="food-meta">${f.quantity} ${escapeHtml(f.unit)} · ${escapeHtml(f.category)}</div></div><span class="expiry-tag ${cls}">${label}</span><button class="edit-btn" title="Edit item" onclick="editFood(${f.id})">Edit</button><button class="delete-btn" title="Remove item" onclick="removeFood(${f.id})">×</button></div>`;
  }).join("");
  $("wasteList").innerHTML = waste.length ? waste.map(w => `<div class="waste-entry"><b>${escapeHtml(w.food_name)} · ${w.quantity}</b><small>${escapeHtml(w.reason)} · ${new Date(w.logged_at).toLocaleDateString()}</small></div>`).join("") : '<div class="empty-state compact">No waste recorded yet. That\'s a good start.</div>';
  $("riskList").innerHTML = risks.items.length ? risks.items.map(x => `<div class="waste-entry"><b>${escapeHtml(x.name)} · ${x.quantity} ${escapeHtml(x.unit)}</b><small>${x.days_left < 0 ? "Listed date passed" : x.days_left === 0 ? "Listed date is today" : `${x.days_left} day(s) left`} · ${x.risk} priority</small></div>`).join("") : '<div class="empty-state compact">No near-date items found.</div>';
}
function escapeHtml(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
async function editFood(id) {
  const r = await fetch("/api/foods"); const foods = await r.json();
  const item = foods.find(f => f.id === id); if (!item) return;
  const form = $("foodForm");
  ["name", "quantity", "unit", "category", "expiry_date"].forEach(k => form.elements[k].value = item[k]);
  form.elements.food_id.value = item.id;
  $("foodModalTitle").textContent = "Edit food item"; openModal("foodModal");
}
async function removeFood(id) {
  if (!confirm("Remove this item from your inventory?")) return;
  const r = await fetch(`/api/foods/${id}`,{method:"DELETE"});
  if (r.ok) { toast("Item removed."); loadAll(); }
}
$("foodForm").addEventListener("submit", async e => {
  e.preventDefault(); const data = Object.fromEntries(new FormData(e.target).entries());
  const id = data.food_id; delete data.food_id;
  const r = await fetch(id ? `/api/foods/${id}` : "/api/foods",{method:id ? "PUT" : "POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const out = await r.json();
  if (!r.ok) return toast(out.error || "Could not save item.");
  const wasEdit = Boolean(id); e.target.reset(); $("foodModalTitle").textContent = "Add food item"; closeModal("foodModal"); toast(wasEdit ? "Food item updated." : "Food added to your inventory."); loadAll();
});
$("wasteForm").addEventListener("submit", async e => {
  e.preventDefault(); const data = Object.fromEntries(new FormData(e.target).entries());
  const r = await fetch("/api/waste",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const out = await r.json();
  if (!r.ok) return toast(out.error || "Could not save entry.");
  e.target.reset(); closeModal("wasteModal"); toast("Waste entry recorded."); loadAll();
});
$("analyzeBtn").addEventListener("click", async () => {
  const btn = $("analyzeBtn"); btn.disabled = true; btn.textContent = "✳ Analysing your inventory...";
  $("aiResults").classList.remove("hidden"); $("aiResults").innerHTML = "Reviewing your food inventory…";
  try {
    const r = await fetch("/api/ai",{method:"POST"}); const data = await r.json();
    let html = `<p>${escapeHtml(data.summary || "")}</p>`;
    if (data.priority?.length) html += `<h3>Use these items first</h3><ul>${data.priority.map(p=>`<li><b>${escapeHtml(p.name)}</b> (${p.quantity} ${escapeHtml(p.unit)}): ${escapeHtml(p.advice)}</li>`).join("")}</ul>`;
    if (data.ideas?.length) html += `<h3>Meal ideas</h3>${data.ideas.map(i=>`<p><b>${escapeHtml(i.name)}</b><br><span>${escapeHtml(i.uses)}.</span><br>${escapeHtml(i.steps)}</p>`).join("")}`;
    if (data.tips?.length) html += `<h3>Waste-reduction tips</h3><ul>${data.tips.map(t=>`<li>${escapeHtml(t)}</li>`).join("")}</ul>`;
    html += `<div class="mode-note">${escapeHtml(data.mode || "AI assistant")}${data.notice ? " · "+escapeHtml(data.notice) : ""}</div>`;
    $("aiResults").innerHTML = html;
  } catch(err) { $("aiResults").textContent = "Could not connect to the assistant. Please try again."; }
  finally { btn.disabled = false; btn.innerHTML = '✳ Analyse my inventory <span>→</span>'; }
});
loadAll().catch(() => toast("Could not load data. Is the server running?"));

$("shoppingForm").addEventListener("submit", async e => {
  e.preventDefault(); const name = new FormData(e.target).get("name");
  const target = $("shoppingResult"); target.textContent = "Checking your pantry…";
  try {
    const r = await fetch("/api/shopping-check", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({name})});
    const data = await r.json();
    if (!r.ok) { target.textContent = data.error || "Could not check item."; return; }
    target.innerHTML = `<b>${escapeHtml(data.headline)}</b><p>${escapeHtml(data.detail)}</p>`;
    target.className = `shopping-result ${data.status}`;
  } catch (_) { target.textContent = "Could not connect to the pantry checker."; }
});
